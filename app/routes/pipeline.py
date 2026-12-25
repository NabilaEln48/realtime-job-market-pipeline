"""Pipeline observability: run history and recent events."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query

from ..dependencies import get_conn
from ..repositories.pipeline_runs import PipelineRunRepository
from ..schemas import PipelineEventOut, PipelineRunOut

router = APIRouter(tags=["pipeline"])


@router.get("/pipeline/runs", response_model=list[PipelineRunOut])
def list_runs(limit: int = Query(20, ge=1, le=100),
              conn: sqlite3.Connection = Depends(get_conn)):
    return PipelineRunRepository(conn).list_runs(limit)


@router.get("/pipeline/runs/{run_id}", response_model=PipelineRunOut)
def get_run(run_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    run = PipelineRunRepository(conn).get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="pipeline run not found")
    return run


@router.get("/pipeline/events", response_model=list[PipelineEventOut])
def list_events(limit: int = Query(50, ge=1, le=200),
                conn: sqlite3.Connection = Depends(get_conn)):
    return PipelineRunRepository(conn).list_events(limit)
