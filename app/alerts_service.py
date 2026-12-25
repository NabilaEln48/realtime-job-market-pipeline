"""Saved-search alert matching, run against each newly inserted posting."""

import sqlite3

from .repositories.alerts import AlertRepository


def alert_matches(alert: dict, posting: dict) -> bool:
    """All set criteria must match; within keywords/skills, any one hits."""
    if alert["keywords"]:
        blob = f"{posting['title']} {posting['description']}".lower()
        if not any(k.lower() in blob for k in alert["keywords"]):
            return False
    if alert["skills"]:
        if not set(alert["skills"]) & set(posting["skills"]):
            return False
    if alert["location"]:
        if alert["location"].lower() not in posting["location"].lower():
            return False
    if alert["remote_type"]:
        if alert["remote_type"] != posting["remote_type"]:
            return False
    return True


def match_new_posting(conn: sqlite3.Connection, posting: dict, matched_at: str) -> int:
    """Record matches for a freshly inserted posting; returns match count."""
    repo = AlertRepository(conn)
    recorded = 0
    for alert in repo.list():
        if alert_matches(alert, posting):
            if repo.record_match(alert["id"], posting["id"], matched_at):
                recorded += 1
    return recorded
