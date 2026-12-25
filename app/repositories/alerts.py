"""Saved-search alerts and the matches recorded against them."""

from __future__ import annotations

import json
import sqlite3


def _row_to_alert(row: sqlite3.Row) -> dict:
    alert = dict(row)
    alert["keywords"] = json.loads(alert["keywords"])
    alert["skills"] = json.loads(alert["skills"])
    return alert


class AlertRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def create(self, *, name: str, keywords: list[str], skills: list[str],
               location: str | None, remote_type: str | None,
               created_at: str) -> dict:
        cursor = self.conn.execute(
            "INSERT INTO alerts (name, keywords, skills, location, remote_type,"
            " created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (name, json.dumps(keywords), json.dumps([s.lower() for s in skills]),
             location, remote_type, created_at),
        )
        return self.get(cursor.lastrowid)

    def get(self, alert_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM alerts WHERE id = ?", (alert_id,)
        ).fetchone()
        return _row_to_alert(row) if row else None

    def list(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM alerts ORDER BY id").fetchall()
        return [_row_to_alert(r) for r in rows]

    def delete(self, alert_id: int) -> bool:
        cursor = self.conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        return cursor.rowcount > 0

    def record_match(self, alert_id: int, posting_id: int, matched_at: str) -> bool:
        cursor = self.conn.execute(
            "INSERT OR IGNORE INTO alert_matches (alert_id, posting_id, matched_at)"
            " VALUES (?, ?, ?)",
            (alert_id, posting_id, matched_at),
        )
        return cursor.rowcount > 0

    def list_matches(self, alert_id: int) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT m.id AS match_id, m.matched_at, p.*
            FROM alert_matches m JOIN postings p ON p.id = m.posting_id
            WHERE m.alert_id = ? ORDER BY m.id DESC
            """,
            (alert_id,),
        ).fetchall()
        matches = []
        for row in rows:
            match = dict(row)
            match["sources"] = json.loads(match["sources"])
            match["skills"] = [
                r["skill"]
                for r in self.conn.execute(
                    "SELECT skill FROM posting_skills WHERE posting_id = ?"
                    " ORDER BY skill",
                    (match["id"],),
                )
            ]
            matches.append(match)
        return matches
