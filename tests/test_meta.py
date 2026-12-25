def test_health_and_root(client):
    health = client.get("/health").json()
    assert health == {"status": "ok", "postings": 0}
    root = client.get("/").json()
    assert root["name"] == "Realtime Job Market Pipeline"


def test_seed_loads_sample_postings(client):
    report = client.post("/seed").json()
    assert report["source"] == "sample-seed"
    assert report["inserted"] == 20
    assert report["rejected"] == 0
    assert client.get("/health").json()["postings"] == 20
    skills = client.get("/analytics/skills").json()
    assert skills and skills[0]["demand"] >= 2


def test_seed_is_idempotent_via_dedupe(client):
    client.post("/seed")
    second = client.post("/seed").json()
    assert second["inserted"] == 0
    assert second["duplicates"] == 20
    assert client.get("/postings").json()["total"] == 20
