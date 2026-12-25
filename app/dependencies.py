"""FastAPI dependencies shared by the route modules."""

import sqlite3
from collections.abc import Iterator

from fastapi import Request

from .db import connect


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    """One SQLite connection per request, closed when the request ends."""
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()
