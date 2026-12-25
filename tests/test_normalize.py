from app import normalize


def test_clean_company_strips_legal_suffixes():
    assert normalize.clean_company("Acme Inc.") == "Acme"
    assert normalize.clean_company("Globex Corporation") == "Globex"
    assert normalize.clean_company("  Initech   LLC ") == "Initech"


def test_clean_location_normalizes_city_and_region():
    assert normalize.clean_location("toronto, on") == "Toronto, ON"
    assert normalize.clean_location("  Montreal ,  QC ") == "Montreal, QC"
    assert normalize.clean_location(None) == ""


def test_clean_title_collapses_whitespace():
    assert normalize.clean_title("  Senior   Python  Developer ") == \
        "Senior Python Developer"


def test_parse_salary_k_style_single():
    result = normalize.parse_salary("$120k")
    assert (result.minimum, result.maximum, result.currency) == (120000, 120000, "USD")


def test_parse_salary_full_range():
    result = normalize.parse_salary("$120,000 - $150,000")
    assert (result.minimum, result.maximum) == (120000, 150000)


def test_parse_salary_range_with_currency_code():
    result = normalize.parse_salary("120k-150k CAD")
    assert (result.minimum, result.maximum, result.currency) == (120000, 150000, "CAD")


def test_parse_salary_hourly_is_annualized():
    result = normalize.parse_salary("$60/hour")
    assert result.minimum == 60 * 2080
    assert result.maximum == 60 * 2080


def test_parse_salary_monthly_is_annualized():
    assert normalize.parse_salary("$8,000/month").minimum == 96000


def test_parse_salary_euro():
    result = normalize.parse_salary("€90k")
    assert (result.minimum, result.currency) == (90000, "EUR")


def test_parse_salary_missing_or_vague():
    assert normalize.parse_salary(None).minimum is None
    assert normalize.parse_salary("Competitive salary").minimum is None
    assert normalize.parse_salary("").maximum is None


def test_detect_remote_type_variants():
    assert normalize.detect_remote_type("Remote - Canada") == "remote"
    assert normalize.detect_remote_type("Toronto, ON", "Hybrid: 2 days remote") == "hybrid"
    assert normalize.detect_remote_type("Ottawa, ON", "On-site role") == "onsite"
    assert normalize.detect_remote_type("Ottawa, ON") == "onsite"


def test_detect_remote_type_explicit_wins():
    assert normalize.detect_remote_type("Remote", explicit="hybrid") == "hybrid"
    assert normalize.detect_remote_type("Remote", explicit="bogus") == "remote"


def test_detect_seniority_levels():
    assert normalize.detect_seniority("Junior Java Developer") == "junior"
    assert normalize.detect_seniority("Entry Level Analyst") == "junior"
    assert normalize.detect_seniority("Data Engineer") == "mid"
    assert normalize.detect_seniority("Senior Data Engineer") == "senior"
    assert normalize.detect_seniority("Sr. Backend Developer") == "senior"
    assert normalize.detect_seniority("Staff Software Engineer") == "staff"
    assert normalize.detect_seniority("Principal Architect") == "staff"
    assert normalize.detect_seniority("Tech Lead, Platform") == "lead"


def test_extract_skills_from_title_and_description():
    skills = normalize.extract_skills(
        "Python Developer", "FastAPI on AWS with k8s and Postgres"
    )
    assert skills == ["aws", "fastapi", "kubernetes", "postgresql", "python"]


def test_extract_skills_javascript_is_not_java():
    skills = normalize.extract_skills("JavaScript Developer", "React and TypeScript")
    assert "javascript" in skills
    assert "java" not in skills


def test_fingerprint_ignores_case_and_suffixes():
    a = normalize.fingerprint("Acme Inc.", "Senior Developer", "Toronto, ON")
    b = normalize.fingerprint("ACME", "senior developer", "toronto, on")
    assert a == b


def test_fingerprint_differs_by_location():
    a = normalize.fingerprint("Acme", "Developer", "Toronto, ON")
    b = normalize.fingerprint("Acme", "Developer", "Ottawa, ON")
    assert a != b
