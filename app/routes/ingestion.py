"""Ingestion endpoints: single posting and multi-source batches."""

import sqlite3

from fastapi import APIRouter, Depends, Query

from ..dependencies import get_conn
from ..pipeline import PipelineService
from ..schemas import BatchIn, IngestReport, PostingIn

router = APIRouter(tags=["ingestion"])


@router.post("/postings", response_model=IngestReport, status_code=201)
def ingest_single(
    posting: PostingIn,
    source: str = Query("api", min_length=1, description="Named source feed."),
    conn: sqlite3.Connection = Depends(get_conn),
):
    """Ingest one posting (422 on an invalid record)."""
    return PipelineService(conn).ingest(source, [posting.model_dump()])


@router.post("/postings/batch", response_model=IngestReport, status_code=201)
def ingest_batch(batch: BatchIn, conn: sqlite3.Connection = Depends(get_conn)):
    """Ingest a batch; bad records land in the report, not a failed request."""
    return PipelineService(conn).ingest(batch.source, batch.postings)
