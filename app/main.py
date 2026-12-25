"""FastAPI application factory.

Run locally:  uvicorn app.main:app --reload
Database path comes from JOB_MARKET_DB (default data/job_market.db) and
the schema is created on startup.
"""

import sqlite3

from fastapi import Depends, FastAPI

from . import __version__, seed
from .config import get_settings
from .db import connect, init_schema
from .dependencies import get_conn
from .routes import alerts, analytics, ingestion, pipeline, search
from .schemas import IngestReport


def create_app(db_path: str | None = None) -> FastAPI:
    settings = get_settings()
    resolved_path = db_path or settings.db_path

    conn = connect(resolved_path)
    try:
        init_schema(conn)
    finally:
        conn.close()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Ingest job postings from multiple sources, normalize and "
            "deduplicate them, and query labour-market analytics."
        ),
    )
    app.state.db_path = resolved_path

    app.include_router(ingestion.router)
    app.include_router(search.router)
    app.include_router(analytics.router)
    app.include_router(alerts.router)
    app.include_router(pipeline.router)

    @app.get("/", tags=["meta"])
    def root():
        return {
            "name": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    @app.get("/health", tags=["meta"])
    def health(conn: sqlite3.Connection = Depends(get_conn)):
        conn.execute("SELECT 1").fetchone()
        postings = conn.execute(
            "SELECT COUNT(*) AS n FROM postings"
        ).fetchone()["n"]
        return {"status": "ok", "postings": postings}

    @app.post("/seed", response_model=IngestReport, status_code=201, tags=["meta"])
    def seed_sample_data(conn: sqlite3.Connection = Depends(get_conn)):
        """Load clearly-labelled sample postings (idempotent via dedupe)."""
        return seed.seed(conn)

    return app


app = create_app()
