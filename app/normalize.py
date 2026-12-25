"""Normalization stage: turn messy source records into clean postings.

Pure functions only — no I/O — so every rule is unit-testable in isolation.
"""

import hashlib
import re
from dataclasses import dataclass

from .taxonomy import SKILL_TAXONOMY

_WHITESPACE = re.compile(r"\s+")

_COMPANY_SUFFIXES = re.compile(
    r"[,\s]+(inc\.?|llc|ltd\.?|corp\.?|corporation|gmbh|co\.?|company|"
    r"technologies|labs?|group|holdings)$",
    re.IGNORECASE,
)


def clean_title(title: str) -> str:
    """Collapse whitespace and trim separators from a job title."""
    cleaned = _WHITESPACE.sub(" ", title or "").strip(" \t-–—|,")
    return cleaned


def clean_company(company: str) -> str:
    """Strip legal suffixes (Inc., LLC, ...) so the same employer dedupes."""
    cleaned = _WHITESPACE.sub(" ", company or "").strip(" \t,")
    previous = None
    while previous != cleaned:
        previous = cleaned
        cleaned = _COMPANY_SUFFIXES.sub("", cleaned).strip(" \t,")
    return cleaned


def clean_location(location: str | None) -> str:
    """Normalize 'toronto, on' -> 'Toronto, ON'; keep 'Remote' readable."""
    if not location:
        return ""
    cleaned = _WHITESPACE.sub(" ", location).strip(" \t,")
    if "," in cleaned:
        city, _, region = cleaned.partition(",")
        city = city.strip().title()
        region = region.strip()
        region = region.upper() if len(region) <= 3 else region.title()
        return f"{city}, {region}" if region else city
    return cleaned.title() if cleaned.islower() or cleaned.isupper() else cleaned


@dataclass(frozen=True)
class SalaryRange:
    minimum: int | None
    maximum: int | None
    currency: str | None


_CURRENCY_PATTERNS = [
    (re.compile(r"\b(cad|ca\$|c\$)\b", re.IGNORECASE), "CAD"),
    (re.compile(r"(€|\beur\b)", re.IGNORECASE), "EUR"),
    (re.compile(r"(£|\bgbp\b)", re.IGNORECASE), "GBP"),
    (re.compile(r"(\$|\busd\b)", re.IGNORECASE), "USD"),
]

_NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(k)?", re.IGNORECASE)
_HOURLY = re.compile(r"(/hr|/hour|per hour|hourly)", re.IGNORECASE)
_MONTHLY = re.compile(r"(/mo|/month|per month|monthly)", re.IGNORECASE)
HOURS_PER_YEAR = 2080  # 40h * 52 weeks, standard annualization


def parse_salary(text: str | None) -> SalaryRange:
    """Parse free-text salary into an annualized range.

    Handles '$120k', '$120,000 - $150,000', '120k-150k CAD', '$60/hour'
    (annualized at 2080 h/year) and '$8,000/month'. Returns all-None when
    no usable figure is present.
    """
    if not text:
        return SalaryRange(None, None, None)
    currency = next((code for pat, code in _CURRENCY_PATTERNS if pat.search(text)), None)
    hourly = bool(_HOURLY.search(text))
    monthly = bool(_MONTHLY.search(text))

    values: list[float] = []
    for raw, k_suffix in _NUMBER.findall(text):
        value = float(raw.replace(",", ""))
        if k_suffix:
            value *= 1_000
        # Ignore stray small numbers (e.g. '401k' plans, years) unless the
        # rate is explicitly hourly/monthly.
        if not hourly and not monthly and value < 10_000:
            continue
        values.append(value)

    if not values:
        return SalaryRange(None, None, currency)

    factor = HOURS_PER_YEAR if hourly else 12 if monthly else 1
    annualized = sorted(int(round(v * factor)) for v in values[:2])
    if len(annualized) == 1:
        return SalaryRange(annualized[0], annualized[0], currency)
    return SalaryRange(annualized[0], annualized[1], currency)


REMOTE_TYPES = ("remote", "hybrid", "onsite")

_HYBRID = re.compile(r"\bhybrid\b", re.IGNORECASE)
_REMOTE = re.compile(r"\b(remote|work from home|wfh|fully distributed)\b", re.IGNORECASE)
_ONSITE = re.compile(r"\b(on-?site|in-?office|in person)\b", re.IGNORECASE)


def detect_remote_type(*texts: str | None, explicit: str | None = None) -> str:
    """Detect remote/hybrid/onsite; an explicit valid value wins.

    Hybrid is checked before remote because hybrid postings often say
    'remote 2 days a week'. Defaults to onsite when nothing is stated.
    """
    if explicit and explicit.strip().lower() in REMOTE_TYPES:
        return explicit.strip().lower()
    blob = " ".join(t for t in texts if t)
    if _HYBRID.search(blob):
        return "hybrid"
    if _REMOTE.search(blob):
        return "remote"
    if _ONSITE.search(blob):
        return "onsite"
    return "onsite"


SENIORITIES = ("junior", "mid", "senior", "staff", "lead")

_SENIORITY_PATTERNS = [
    ("staff", re.compile(r"\b(staff|principal|distinguished)\b", re.IGNORECASE)),
    ("lead", re.compile(r"\b(lead|tech lead|team lead|manager|head of)\b", re.IGNORECASE)),
    ("senior", re.compile(r"\b(senior|sr\.?|snr\.?)\b", re.IGNORECASE)),
    ("junior", re.compile(r"\b(junior|jr\.?|entry[- ]level|associate|intern|graduate)\b", re.IGNORECASE)),
]


def detect_seniority(title: str) -> str:
    """Infer seniority from the title; unmarked titles are mid-level."""
    for level, pattern in _SENIORITY_PATTERNS:
        if pattern.search(title or ""):
            return level
    return "mid"


def _alias_pattern(alias: str) -> re.Pattern:
    # Lookarounds instead of \b so aliases like 'c++' and 'node.js' match.
    return re.compile(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", re.IGNORECASE)


_SKILL_PATTERNS = {
    canonical: [_alias_pattern(alias) for alias in aliases]
    for canonical, aliases in SKILL_TAXONOMY.items()
}


def extract_skills(*texts: str | None) -> list[str]:
    """Canonical skills mentioned in title+description, sorted."""
    blob = " ".join(t for t in texts if t)
    if not blob:
        return []
    return sorted(
        canonical
        for canonical, patterns in _SKILL_PATTERNS.items()
        if any(p.search(blob) for p in patterns)
    )


def fingerprint(company: str, title: str, location: str) -> str:
    """Dedupe key: same employer + role + place = same posting.

    Built from cleaned, lowercased fields so 'Acme Inc.' / 'ACME' and
    'Toronto, ON' / 'toronto, on' collide as they should.
    """
    key = "|".join(
        [
            clean_company(company).lower(),
            clean_title(title).lower(),
            clean_location(location).lower(),
        ]
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
