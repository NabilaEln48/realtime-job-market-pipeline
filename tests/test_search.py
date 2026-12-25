import pytest

from tests.conftest import ingest

POSTINGS = [
    {"title": "Senior Python Developer", "company": "Acme",
     "location": "Toronto, ON", "salary": "$140k-$170k CAD",
     "description": "FastAPI, AWS, hybrid"},
    {"title": "Junior Java Developer", "company": "Globex",
     "location": "Ottawa, ON", "salary": "$65k-$80k CAD",
     "description": "Spring Boot, SQL"},
    {"title": "Data Engineer", "company": "Acme",
     "location": "Remote - Canada", "salary": "$120k-$145k CAD",
     "description": "Python, Airflow, dbt, Snowflake"},
    {"title": "React Developer", "company": "Studio Pixel",
     "location": "Montreal, QC", "salary": "$95k-$115k CAD",
     "description": "React, TypeScript, hybrid"},
]


@pytest.fixture()
def loaded(client):
    ingest(client, POSTINGS)
    return client


def titles(response):
    return [item["title"] for item in response.json()["items"]]


def test_search_free_text(loaded):
    assert titles(loaded.get("/postings", params={"q": "airflow"})) == ["Data Engineer"]
    assert loaded.get("/postings", params={"q": "acme"}).json()["total"] == 2


def test_search_by_skill(loaded):
    result = loaded.get("/postings", params={"skill": "python"}).json()
    assert result["total"] == 2
    assert {i["title"] for i in result["items"]} == {
        "Senior Python Developer", "Data Engineer"}


def test_search_by_location_and_remote_type(loaded):
    assert titles(loaded.get("/postings", params={"location": "Toronto"})) == \
        ["Senior Python Developer"]
    remote = loaded.get("/postings", params={"remote_type": "remote"}).json()
    assert [i["title"] for i in remote["items"]] == ["Data Engineer"]
    hybrid = loaded.get("/postings", params={"remote_type": "hybrid"}).json()
    assert hybrid["total"] == 2


def test_search_by_seniority(loaded):
    assert titles(loaded.get("/postings", params={"seniority": "junior"})) == \
        ["Junior Java Developer"]
    assert titles(loaded.get("/postings", params={"seniority": "senior"})) == \
        ["Senior Python Developer"]


def test_search_min_salary(loaded):
    result = loaded.get("/postings", params={"min_salary": 150000}).json()
    assert [i["title"] for i in result["items"]] == ["Senior Python Developer"]


def test_search_sort_by_salary_descending(loaded):
    result = loaded.get("/postings", params={"sort": "salary"}).json()
    maxima = [i["salary_max"] for i in result["items"]]
    assert maxima == sorted(maxima, reverse=True)
    assert result["items"][0]["title"] == "Senior Python Developer"


def test_search_pagination_reports_total(loaded):
    page1 = loaded.get("/postings", params={"limit": 2, "offset": 0}).json()
    page2 = loaded.get("/postings", params={"limit": 2, "offset": 2}).json()
    assert page1["total"] == page2["total"] == 4
    assert len(page1["items"]) == len(page2["items"]) == 2
    assert {i["id"] for i in page1["items"]} & {i["id"] for i in page2["items"]} == set()


def test_search_invalid_filter_value_is_422(loaded):
    assert loaded.get("/postings", params={"remote_type": "anywhere"}).status_code == 422
    assert loaded.get("/postings", params={"limit": 0}).status_code == 422
