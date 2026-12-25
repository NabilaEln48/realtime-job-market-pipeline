from tests.conftest import ingest

MATCHING = {
    "title": "Python Developer", "company": "Acme", "location": "Toronto, ON",
    "description": "FastAPI services, hybrid",
}
NON_MATCHING = {
    "title": "Java Developer", "company": "Globex", "location": "Ottawa, ON",
    "description": "Spring Boot services",
}


def create_alert(client, **overrides):
    payload = {"name": "Python in Toronto", "skills": ["python"],
               "location": "Toronto"}
    payload.update(overrides)
    response = client.post("/alerts", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_new_posting_matching_alert_is_recorded(client):
    alert = create_alert(client)
    ingest(client, [MATCHING, NON_MATCHING])
    matches = client.get(f"/alerts/{alert['id']}/matches").json()
    assert len(matches) == 1
    assert matches[0]["title"] == "Python Developer"
    assert matches[0]["matched_at"]


def test_alert_created_after_ingest_has_no_retroactive_matches(client):
    ingest(client, [MATCHING])
    alert = create_alert(client)
    assert client.get(f"/alerts/{alert['id']}/matches").json() == []


def test_keyword_and_remote_type_criteria(client):
    alert = create_alert(client, name="Remote FastAPI", skills=[],
                         location=None, keywords=["fastapi"],
                         remote_type="remote")
    ingest(client, [
        {**MATCHING, "location": "Remote - Canada",
         "description": "FastAPI services, fully remote"},
        {**MATCHING, "company": "Other Co"},  # hybrid, not remote
    ])
    matches = client.get(f"/alerts/{alert['id']}/matches").json()
    assert len(matches) == 1
    assert matches[0]["remote_type"] == "remote"


def test_duplicate_posting_does_not_rematch(client):
    alert = create_alert(client)
    ingest(client, [MATCHING], source="board-a")
    ingest(client, [MATCHING], source="board-b")
    assert len(client.get(f"/alerts/{alert['id']}/matches").json()) == 1


def test_alert_lifecycle_and_validation(client):
    alert = create_alert(client)
    assert [a["id"] for a in client.get("/alerts").json()] == [alert["id"]]
    assert client.delete(f"/alerts/{alert['id']}").status_code == 204
    assert client.get(f"/alerts/{alert['id']}/matches").status_code == 404
    assert client.delete(f"/alerts/{alert['id']}").status_code == 404
    bad = client.post("/alerts", json={"name": "x", "remote_type": "anywhere"})
    assert bad.status_code == 422
