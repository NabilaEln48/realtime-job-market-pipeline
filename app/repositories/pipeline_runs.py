"""Pipeline run records and the event log behind them."""

import sqlite3


class PipelineRunRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def start_run(self, source: str, started_at: str) -> int:
        cursor = self.conn.execute(
            "INSERT INTO pipeline_runs (source, started_at) VALUES (?, ?)",
            (source, started_at),
        )
        return cursor.lastrowid

    def finish_run(self, run_id: int, finished_at: str, *, received: int,
                   inserted: int, duplicates: int, rejected: int) -> None:
        self.conn.execute(
            """
            UPDATE pipeline_runs
            SET finished_at = ?, received = ?, inserted = ?,
                duplicates = ?, rejected = ?
            WHERE id = ?
            """,
            (finished_at, received, inserted, duplicates, rejected, run_id),
        )

    def add_event(self, run_id: int | None, event_type: str, message: str,
                  created_at: str) -> None:
        self.conn.execute(
            "INSERT INTO pipeline_events (run_id, event_type, message, created_at)"
            " VALUES (?, ?, ?, ?)",
            (run_id, event_type, message, created_at),
        )

    def list_runs(self, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM pipeline_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_run(self, run_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM pipeline_runs WHERE id = ?", (run_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_events(self, limit: int = 50) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM pipeline_events ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
