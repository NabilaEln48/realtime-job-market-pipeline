from tests.conftest import ingest

POSTING = {
    "title": "Senior Python Developer",
    "company": "Acme Inc.",
    "location": "toronto, on",
    "salary": "$130k-$160k CAD",
    "description": "FastAPI and PostgreSQL on AWS. Hybrid team.",
}


def test_single_ingest_normalizes_and_enriches(client):
    response = client.post("/postings?source=board-a", json=POSTING)
    assert response.status_code == 201
    report = response.json()
    assert report["inserted"] == 1
    assert report["duplicates"] == 0
    assert report["rejected"] == 0

    posting = client.get(f"/postings/{report['posting_ids'][0]}").json()
    assert posting["company"] == "Acme"
    assert posting["location"] == "Toronto, ON"
    assert posting["seniority"] == "senior"
    assert posting["remote_type"] == "hybrid"
    assert posting["salary_min"] == 130000
    assert posting["salary_max"] == 160000
    assert posting["salary_currency"] == "CAD"
    assert posting["skills"] == ["aws", "fastapi", "postgresql", "python"]
    assert posting["sources"] == ["board-a"]
    assert posting["seen_count"] == 1


def test_duplicate_from_another_source_merges(client):
    ingest(client, [POSTING], source="board-a")
    report = ingest(client, [{**POSTING, "company": "ACME"}], source="board-b")
    assert report["inserted"] == 0
    assert report["duplicates"] == 1

    search = client.get("/postings").json()
    assert search["total"] == 1
    merged = search["items"][0]
    assert merged["sources"] == ["board-a", "board-b"]
    assert merged["seen_count"] == 2


def test_batch_partial_failure_reports_bad_record(client):
    report = ingest(client, [
        POSTING,
        {"title": "Missing Company Role"},
        {"title": "Java Developer", "company": "Globex", "location": "Ottawa, ON"},
    ])
    assert report["received"] == 3
    assert report["inserted"] == 2
    assert report["rejected"] == 1
    assert report["errors"][0]["index"] == 1
    assert "company" in report["errors"][0]["error"]
    assert client.get("/postings").json()["total"] == 2


def test_single_ingest_invalid_record_is_422(client):
    response = client.post("/postings", json={"title": "No company"})
    assert response.status_code == 422


def test_structured_salary_fields_win_over_text(client):
    report = ingest(client, [{
        **POSTING, "salary_min": 100000, "salary_max": 90000,
    }])
    posting = client.get(f"/postings/{report['posting_ids'][0]}").json()
    # Structured values are used, and an inverted range is swapped straight.
    assert posting["salary_min"] == 90000
    assert posting["salary_max"] == 100000


def test_pipeline_run_counts_are_recorded(client):
    ingest(client, [POSTING, {"title": "broken"}], source="feed-x")
    runs = client.get("/pipeline/runs").json()
    assert len(runs) == 1
    run = runs[0]
    assert run["source"] == "feed-x"
    assert (run["received"], run["inserted"], run["rejected"]) == (2, 1, 1)
    assert run["finished_at"] is not None

    fetched = client.get(f"/pipeline/runs/{run['id']}").json()
    assert fetched["id"] == run["id"]


def test_pipeline_events_capture_rejections_and_finish(client):
    ingest(client, [{"title": "broken"}])
    events = client.get("/pipeline/events").json()
    types = [e["event_type"] for e in events]
    assert "record_rejected" in types
    assert "run_finished" in types
    assert "run_started" in types


def test_missing_posting_and_run_are_404(client):
    assert client.get("/postings/9999").status_code == 404
    assert client.get("/pipeline/runs/9999").status_code == 404
