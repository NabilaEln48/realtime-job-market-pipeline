"""Maintained skill taxonomy used by the enrichment stage.

Keys are canonical skill names (what analytics group by); values are the
aliases that may appear in a posting's title or description. Matching is
case-insensitive and word-boundary aware (see normalize.extract_skills).
"""

SKILL_TAXONOMY: dict[str, list[str]] = {
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js"],
    "typescript": ["typescript"],
    "go": ["golang"],
    "rust": ["rust"],
    "c++": ["c++"],
    "c#": ["c#", "csharp"],
    "sql": ["sql"],
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo"],
    "redis": ["redis"],
    "elasticsearch": ["elasticsearch", "elastic search"],
    "kafka": ["kafka"],
    "spark": ["apache spark", "spark"],
    "airflow": ["airflow"],
    "dbt": ["dbt"],
    "snowflake": ["snowflake"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure"],
    "gcp": ["gcp", "google cloud"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"],
    "react": ["react", "react.js", "reactjs"],
    "angular": ["angular"],
    "vue": ["vue", "vue.js", "vuejs"],
    "node.js": ["node.js", "nodejs", "node"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "flask": ["flask"],
    "spring": ["spring boot", "spring"],
    "machine learning": ["machine learning"],
    "data engineering": ["data engineering", "data engineer"],
    "rest api": ["rest api", "restful", "rest"],
    "graphql": ["graphql"],
    "ci/cd": ["ci/cd", "continuous integration", "continuous delivery"],
    "linux": ["linux"],
    "git": ["git"],
}


def canonical_skills() -> list[str]:
    """All canonical skill names, sorted."""
    return sorted(SKILL_TAXONOMY)
