"""Labour-market analytics over the deduplicated posting store.

Average salary uses the midpoint of each posting's range (or the single
bound when only one is known); postings without salary data are excluded
from salary averages but still count toward demand.
"""

import sqlite3

_MIDPOINT = "COALESCE((salary_min + salary_max) / 2.0, salary_max, salary_min)"


def _rows(conn: sqlite3.Connection, sql: str, params=()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def _round_salary(rows: list[dict], key: str = "avg_salary") -> list[dict]:
    for row in rows:
        if row.get(key) is not None:
            row[key] = round(row[key])
    return rows


def skills_demand(conn: sqlite3.Connection, limit: int = 25) -> list[dict]:
    """Most in-demand skills, with the average salary asking for them."""
    return _round_salary(_rows(conn, f"""
        SELECT ps.skill AS skill, COUNT(*) AS demand,
               AVG({_MIDPOINT.replace('salary', 'p.salary')}) AS avg_salary
        FROM posting_skills ps JOIN postings p ON p.id = ps.posting_id
        GROUP BY ps.skill ORDER BY demand DESC, ps.skill LIMIT ?
    """, (limit,)))


def locations(conn: sqlite3.Connection, limit: int = 25) -> list[dict]:
    return _round_salary(_rows(conn, f"""
        SELECT location, COUNT(*) AS postings, AVG({_MIDPOINT}) AS avg_salary
        FROM postings WHERE location != ''
        GROUP BY location ORDER BY postings DESC, location LIMIT ?
    """, (limit,)))


def top_companies(conn: sqlite3.Connection, limit: int = 25) -> list[dict]:
    return _round_salary(_rows(conn, f"""
        SELECT company, COUNT(*) AS postings, AVG({_MIDPOINT}) AS avg_salary
        FROM postings GROUP BY company
        ORDER BY postings DESC, company LIMIT ?
    """, (limit,)))


def trends(conn: sqlite3.Connection, days: int = 30) -> list[dict]:
    """New postings per day over the trailing window (by first seen)."""
    return _rows(conn, """
        SELECT date(first_seen) AS day, COUNT(*) AS postings
        FROM postings
        WHERE date(first_seen) >= date('now', ?)
        GROUP BY day ORDER BY day
    """, (f"-{days - 1} days",))


SALARY_BANDS = [
    ("under_60k", None, 60_000),
    ("60k_90k", 60_000, 90_000),
    ("90k_120k", 90_000, 120_000),
    ("120k_160k", 120_000, 160_000),
    ("160k_plus", 160_000, None),
]


def salary_bands(conn: sqlite3.Connection) -> list[dict]:
    bands = []
    for label, low, high in SALARY_BANDS:
        clauses, params = [f"{_MIDPOINT} IS NOT NULL"], []
        if low is not None:
            clauses.append(f"{_MIDPOINT} >= ?")
            params.append(low)
        if high is not None:
            clauses.append(f"{_MIDPOINT} < ?")
            params.append(high)
        count = conn.execute(
            f"SELECT COUNT(*) AS n FROM postings WHERE {' AND '.join(clauses)}",
            params,
        ).fetchone()["n"]
        bands.append({"band": label, "min": low, "max": high, "postings": count})
    return bands


def remote_share(conn: sqlite3.Connection) -> list[dict]:
    total = conn.execute("SELECT COUNT(*) AS n FROM postings").fetchone()["n"]
    rows = _rows(conn, """
        SELECT remote_type, COUNT(*) AS postings FROM postings
        GROUP BY remote_type ORDER BY postings DESC
    """)
    for row in rows:
        row["share_pct"] = round(100.0 * row["postings"] / total, 1) if total else 0.0
    return rows


def overview(conn: sqlite3.Connection) -> dict:
    row = conn.execute(f"""
        SELECT COUNT(*) AS total_postings,
               COUNT(DISTINCT company) AS companies,
               COUNT(DISTINCT location) AS locations,
               AVG({_MIDPOINT}) AS avg_salary,
               SUM(seen_count) AS total_sightings
        FROM postings
    """).fetchone()
    stats = dict(row)
    if stats["avg_salary"] is not None:
        stats["avg_salary"] = round(stats["avg_salary"])
    stats["total_sightings"] = stats["total_sightings"] or 0
    stats["pipeline_runs"] = conn.execute(
        "SELECT COUNT(*) AS n FROM pipeline_runs"
    ).fetchone()["n"]
    stats["alerts"] = conn.execute(
        "SELECT COUNT(*) AS n FROM alerts"
    ).fetchone()["n"]
    stats["skills_tracked"] = conn.execute(
        "SELECT COUNT(DISTINCT skill) AS n FROM posting_skills"
    ).fetchone()["n"]
    return stats
