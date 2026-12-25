"""Saved-search alert endpoints."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_conn
from ..pipeline import utc_now
from ..repositories.alerts import AlertRepository
from ..schemas import AlertIn, AlertMatchOut, AlertOut

router = APIRouter(tags=["alerts"])


@router.post("/alerts", response_model=AlertOut, status_code=201)
def create_alert(alert: AlertIn, conn: sqlite3.Connection = Depends(get_conn)):
    created = AlertRepository(conn).create(
        name=alert.name, keywords=alert.keywords, skills=alert.skills,
        location=alert.location, remote_type=alert.remote_type,
        created_at=utc_now(),
    )
    conn.commit()
    return created


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(conn: sqlite3.Connection = Depends(get_conn)):
    return AlertRepository(conn).list()


@router.get("/alerts/{alert_id}/matches", response_model=list[AlertMatchOut])
def alert_matches(alert_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    repo = AlertRepository(conn)
    if repo.get(alert_id) is None:
        raise HTTPException(status_code=404, detail="alert not found")
    return repo.list_matches(alert_id)


@router.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    if not AlertRepository(conn).delete(alert_id):
        raise HTTPException(status_code=404, detail="alert not found")
    conn.commit()
