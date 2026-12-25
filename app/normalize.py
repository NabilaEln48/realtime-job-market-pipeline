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
