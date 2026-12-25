"""Posting search and detail endpoints."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from ..dependencies import get_conn
from ..repositories.postings import PostingRepository
from ..schemas import PostingOut, SearchResponse

router = APIRouter(tags=["search"])


@router.get("/postings", response_model=SearchResponse)
def search_postings(
    q: str | None = Query(None, description="Free text over title/company/description."),
    skill: str | None = Query(None, description="Canonical skill, e.g. python."),
    location: str | None = None,
    remote_type: Literal["remote", "hybrid", "onsite"] | None = None,
    seniority: Literal["junior", "mid", "senior", "staff", "lead"] | None = None,
    min_salary: int | None = Query(None, ge=0),
    sort: Literal["newest", "salary"] = "newest",
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    conn: sqlite3.Connection = Depends(get_conn),
):
    items, total = PostingRepository(conn).search(
        q=q, skill=skill, location=location, remote_type=remote_type,
        seniority=seniority, min_salary=min_salary, sort=sort,
        limit=limit, offset=offset,
    )
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/postings/{posting_id}", response_model=PostingOut)
def get_posting(posting_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    posting = PostingRepository(conn).get(posting_id)
    if posting is None:
        raise HTTPException(status_code=404, detail="posting not found")
    return posting
