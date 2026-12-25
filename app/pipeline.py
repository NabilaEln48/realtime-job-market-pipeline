"""The ingestion pipeline: normalize -> dedupe -> enrich, per record.

Every ingest (single or batch) is a pipeline run with counts and events.
A malformed record is rejected and reported; it never fails the batch.
"""

import sqlite3
from datetime import datetime, timezone

from pydantic import ValidationError

from . import normalize
from .alerts_service import match_new_posting
from .repositories.pipeline_runs import PipelineRunRepository
from .repositories.postings import PostingRepository
from .schemas import PostingIn


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalize_record(record: PostingIn) -> dict:
    """Normalize + enrich one validated record into a storable posting."""
    title = normalize.clean_title(record.title)
    company = normalize.clean_company(record.company)
    location = normalize.clean_location(record.location)

    parsed = normalize.parse_salary(record.salary)
    salary_min = record.salary_min if record.salary_min is not None else parsed.minimum
    salary_max = record.salary_max if record.salary_max is not None else parsed.maximum
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        salary_min, salary_max = salary_max, salary_min

    return {
        "fingerprint": normalize.fingerprint(company, title, location),
        "title": title,
        "company": company,
        "location": location,
        "remote_type": normalize.detect_remote_type(
            record.location, title, record.description,
            explicit=record.remote_type,
        ),
        "seniority": normalize.detect_seniority(title),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_currency": record.salary_currency or parsed.currency,
        "description": record.description.strip(),
        "url": record.url,
        "skills": normalize.extract_skills(title, record.description),
    }


class PipelineService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.postings = PostingRepository(conn)
        self.runs = PipelineRunRepository(conn)

    def ingest(self, source: str, records: list[dict]) -> dict:
        started_at = utc_now()
        run_id = self.runs.start_run(source, started_at)
        self.runs.add_event(run_id, "run_started",
                            f"Ingesting {len(records)} record(s) from {source}",
                            started_at)

        inserted = duplicates = rejected = 0
        errors: list[dict] = []
        posting_ids: list[int] = []

        for index, raw in enumerate(records):
            try:
                record = PostingIn.model_validate(raw)
            except ValidationError as exc:
                rejected += 1
                message = "; ".join(
                    f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}"
                    for e in exc.errors()
                )
                errors.append({"index": index, "error": message})
                self.runs.add_event(run_id, "record_rejected",
                                    f"Record {index} rejected: {message}",
                                    utc_now())
                continue

            posting = _normalize_record(record)
            seen_at = record.posted_at or utc_now()
            existing = self.postings.get_by_fingerprint(posting["fingerprint"])
            if existing:
                merged = self.postings.merge_duplicate(
                    existing, source, seen_at, posting["skills"]
                )
                duplicates += 1
                posting_ids.append(merged["id"])
                self.runs.add_event(
                    run_id, "duplicate_merged",
                    f"'{posting['title']}' at {posting['company']} already known"
                    f" (posting {merged['id']}); merged source {source}",
                    utc_now(),
                )
            else:
                stored = self.postings.insert({
                    **posting,
                    "sources": [source],
                    "first_seen": seen_at,
                    "last_seen": seen_at,
                })
                inserted += 1
                posting_ids.append(stored["id"])
                match_new_posting(self.conn, stored, utc_now())

        finished_at = utc_now()
        self.runs.finish_run(run_id, finished_at, received=len(records),
                             inserted=inserted, duplicates=duplicates,
                             rejected=rejected)
        self.runs.add_event(
            run_id, "run_finished",
            f"received={len(records)} inserted={inserted}"
            f" duplicates={duplicates} rejected={rejected}",
            finished_at,
        )
        self.conn.commit()

        return {
            "run_id": run_id,
            "source": source,
            "received": len(records),
            "inserted": inserted,
            "duplicates": duplicates,
            "rejected": rejected,
            "errors": errors,
            "posting_ids": posting_ids,
        }
