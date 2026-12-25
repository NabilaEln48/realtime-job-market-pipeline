"""SQLite storage layer (stdlib sqlite3, no ORM dependency)."""

import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS postings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fingerprint     TEXT NOT NULL UNIQUE,
    title           TEXT NOT NULL,
    company         TEXT NOT NULL,
    location        TEXT NOT NULL DEFAULT '',
    remote_type     TEXT NOT NULL DEFAULT 'onsite',
    seniority       TEXT NOT NULL DEFAULT 'mid',
    salary_min      INTEGER,
    salary_max      INTEGER,
    salary_currency TEXT,
    description     TEXT NOT NULL DEFAULT '',
    url             TEXT,
    sources         TEXT NOT NULL DEFAULT '[]',
    seen_count      INTEGER NOT NULL DEFAULT 1,
    first_seen      TEXT NOT NULL,
    last_seen       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_postings_company ON postings(company);
CREATE INDEX IF NOT EXISTS idx_postings_location ON postings(location);
CREATE INDEX IF NOT EXISTS idx_postings_first_seen ON postings(first_seen);

CREATE TABLE IF NOT EXISTS posting_skills (
    posting_id INTEGER NOT NULL REFERENCES postings(id) ON DELETE CASCADE,
    skill      TEXT NOT NULL,
    PRIMARY KEY (posting_id, skill)
);
CREATE INDEX IF NOT EXISTS idx_posting_skills_skill ON posting_skills(skill);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source      TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    received    INTEGER NOT NULL DEFAULT 0,
    inserted    INTEGER NOT NULL DEFAULT 0,
    duplicates  INTEGER NOT NULL DEFAULT 0,
    rejected    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pipeline_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id     INTEGER REFERENCES pipeline_runs(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    message    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    keywords    TEXT NOT NULL DEFAULT '[]',
    skills      TEXT NOT NULL DEFAULT '[]',
    location    TEXT,
    remote_type TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alert_matches (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id   INTEGER NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    posting_id INTEGER NOT NULL REFERENCES postings(id) ON DELETE CASCADE,
    matched_at TEXT NOT NULL,
    UNIQUE (alert_id, posting_id)
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    """Open a connection, creating the parent directory if needed."""
    parent = os.path.dirname(os.path.abspath(db_path))
    os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()
