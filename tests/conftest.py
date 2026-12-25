import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    """A TestClient backed by a throwaway SQLite database."""
    app = create_app(db_path=str(tmp_path / "test.db"))
    with TestClient(app) as test_client:
        yield test_client


def ingest(client, postings, source="test-feed"):
    response = client.post(
        "/postings/batch", json={"source": source, "postings": postings}
    )
    assert response.status_code == 201, response.text
    return response.json()
