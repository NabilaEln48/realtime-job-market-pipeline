"""Posting persistence: insert, duplicate-merge and filtered search."""

import json
import sqlite3


def _row_to_posting(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    posting = dict(row)
    posting["sources"] = json.loads(posting["sources"])
    posting["skills"] = [
        r["skill"]
        for r in conn.execute(
            "SELECT skill FROM posting_skills WHERE posting_id = ? ORDER BY skill",
            (posting["id"],),
        )
    ]
    return posting


class PostingRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_by_fingerprint(self, fingerprint: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM postings WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        return _row_to_posting(self.conn, row) if row else None

    def get(self, posting_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM postings WHERE id = ?", (posting_id,)
        ).fetchone()
        return _row_to_posting(self.conn, row) if row else None

    def insert(self, posting: dict) -> dict:
        cursor = self.conn.execute(
            """
            INSERT INTO postings (fingerprint, title, company, location,
                remote_type, seniority, salary_min, salary_max,
                salary_currency, description, url, sources, seen_count,
                first_seen, last_seen)
            VALUES (:fingerprint, :title, :company, :location, :remote_type,
                :seniority, :salary_min, :salary_max, :salary_currency,
                :description, :url, :sources, 1, :first_seen, :last_seen)
            """,
            {**posting, "sources": json.dumps(posting["sources"])},
        )
        posting_id = cursor.lastrowid
        self.conn.executemany(
            "INSERT OR IGNORE INTO posting_skills (posting_id, skill) VALUES (?, ?)",
            [(posting_id, skill) for skill in posting["skills"]],
        )
        return self.get(posting_id)

    def merge_duplicate(self, existing: dict, source: str, seen_at: str,
                        skills: list[str]) -> dict:
        """A re-posting from another source: grow sources, bump counters."""
        sources = list(existing["sources"])
        if source not in sources:
            sources.append(source)
        self.conn.execute(
            """
            UPDATE postings
            SET sources = ?, seen_count = seen_count + 1, last_seen = ?
            WHERE id = ?
            """,
            (json.dumps(sources), seen_at, existing["id"]),
        )
        # A duplicate may mention skills the first copy did not.
        self.conn.executemany(
            "INSERT OR IGNORE INTO posting_skills (posting_id, skill) VALUES (?, ?)",
            [(existing["id"], skill) for skill in skills],
        )
        return self.get(existing["id"])

    def search(self, *, q=None, skill=None, location=None, remote_type=None,
               seniority=None, min_salary=None, sort="newest",
               limit=20, offset=0) -> tuple[list[dict], int]:
        clauses, params = [], []
        if q:
            clauses.append("(title LIKE ? OR company LIKE ? OR description LIKE ?)")
            params += [f"%{q}%"] * 3
        if skill:
            clauses.append(
                "id IN (SELECT posting_id FROM posting_skills WHERE skill = ?)"
            )
            params.append(skill.lower())
        if location:
            clauses.append("location LIKE ?")
            params.append(f"%{location}%")
        if remote_type:
            clauses.append("remote_type = ?")
            params.append(remote_type)
        if seniority:
            clauses.append("seniority = ?")
            params.append(seniority)
        if min_salary is not None:
            clauses.append("COALESCE(salary_max, salary_min) >= ?")
            params.append(min_salary)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        total = self.conn.execute(
            f"SELECT COUNT(*) AS n FROM postings {where}", params
        ).fetchone()["n"]

        order = (
            "COALESCE(salary_max, salary_min) IS NULL, "
            "COALESCE(salary_max, salary_min) DESC, first_seen DESC"
            if sort == "salary"
            else "first_seen DESC, id DESC"
        )
        rows = self.conn.execute(
            f"SELECT * FROM postings {where} ORDER BY {order} LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
        return [_row_to_posting(self.conn, r) for r in rows], total

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) AS n FROM postings").fetchone()["n"]
