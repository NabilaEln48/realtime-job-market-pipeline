"""Analytics endpoints over the deduplicated posting store."""

import sqlite3

from fastapi import APIRouter, Depends, Query

from .. import analytics
from ..dependencies import get_conn

router = APIRouter(tags=["analytics"])


@router.get("/stats")
def stats(conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.overview(conn)


@router.get("/analytics/skills")
def skills(limit: int = Query(25, ge=1, le=100),
           conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.skills_demand(conn, limit)


@router.get("/analytics/locations")
def locations(limit: int = Query(25, ge=1, le=100),
              conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.locations(conn, limit)


@router.get("/analytics/companies")
def companies(limit: int = Query(25, ge=1, le=100),
              conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.top_companies(conn, limit)


@router.get("/analytics/trends")
def trends(days: int = Query(30, ge=1, le=365),
           conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.trends(conn, days)


@router.get("/analytics/salary-bands")
def salary_bands(conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.salary_bands(conn)


@router.get("/analytics/remote-share")
def remote_share(conn: sqlite3.Connection = Depends(get_conn)):
    return analytics.remote_share(conn)
