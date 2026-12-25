import pytest

from tests.conftest import ingest
from tests.test_search import POSTINGS


@pytest.fixture()
def loaded(client):
    ingest(client, POSTINGS)
    return client


def test_skills_demand_and_average_salary(loaded):
    skills = {row["skill"]: row for row in loaded.get("/analytics/skills").json()}
    assert skills["python"]["demand"] == 2
    # Midpoints 155k (140-170) and 132.5k (120-145) average to 143750.
    assert skills["python"]["avg_salary"] == 143750
    assert skills["java"]["demand"] == 1


def test_locations_analytics(loaded):
    locations = {row["location"]: row
                 for row in loaded.get("/analytics/locations").json()}
    assert locations["Toronto, ON"]["postings"] == 1
    assert locations["Remote - Canada"]["avg_salary"] == 132500


def test_top_companies(loaded):
    companies = loaded.get("/analytics/companies").json()
    assert companies[0]["company"] == "Acme"
    assert companies[0]["postings"] == 2


def test_trends_counts_today(loaded):
    trends = loaded.get("/analytics/trends", params={"days": 7}).json()
    assert sum(row["postings"] for row in trends) == 4
    assert trends[-1]["postings"] == 4  # everything ingested today


def test_salary_bands_cover_all_postings(loaded):
    bands = {row["band"]: row["postings"]
             for row in loaded.get("/analytics/salary-bands").json()}
    assert bands["under_60k"] == 0
    assert bands["60k_90k"] == 1      # midpoint 72.5k
    assert bands["90k_120k"] == 1     # midpoint 105k
    assert bands["120k_160k"] == 2    # midpoints 155k and 132.5k
    assert bands["160k_plus"] == 0
    assert sum(bands.values()) == 4


def test_remote_share_percentages(loaded):
    share = {row["remote_type"]: row
             for row in loaded.get("/analytics/remote-share").json()}
    assert share["remote"]["postings"] == 1
    assert share["remote"]["share_pct"] == 25.0
    assert share["hybrid"]["share_pct"] == 50.0
    assert share["onsite"]["share_pct"] == 25.0


def test_stats_overview(loaded):
    stats = loaded.get("/stats").json()
    assert stats["total_postings"] == 4
    assert stats["companies"] == 3
    assert stats["pipeline_runs"] == 1
    assert stats["total_sightings"] == 4
    assert stats["skills_tracked"] > 0
    assert stats["avg_salary"] is not None


def test_analytics_on_empty_database(client):
    assert client.get("/analytics/skills").json() == []
    assert client.get("/analytics/remote-share").json() == []
    stats = client.get("/stats").json()
    assert stats["total_postings"] == 0
    assert stats["avg_salary"] is None
