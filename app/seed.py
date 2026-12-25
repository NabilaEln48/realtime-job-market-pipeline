"""Clearly-labelled sample postings so analytics are explorable at once.

These are fictional sample records (source 'sample-seed'), generated with
posted dates spread over the last two weeks so trend charts have shape.
Seeding is idempotent: the dedupe stage merges repeats instead of
inserting them twice.
"""

import sqlite3
from datetime import datetime, timedelta, timezone

from .pipeline import PipelineService

# (days_ago, title, company, location, salary, description)
_SAMPLE = [
    (0, "Senior Python Developer", "Northwind", "Toronto, ON", "$130k-$160k CAD",
     "Build FastAPI services on AWS with PostgreSQL, Docker and Kubernetes."),
    (0, "Data Engineer", "Maple Analytics", "Remote - Canada", "$120,000 - $145,000 CAD",
     "Own Airflow and dbt pipelines into Snowflake; strong SQL and Python."),
    (1, "Junior Java Developer", "Harbour Financial", "Toronto, ON", "$70k-$85k CAD",
     "Spring Boot microservices, REST API design, Git and CI/CD."),
    (1, "Staff Software Engineer", "Northwind", "Toronto, ON", "$180k-$220k CAD",
     "Lead architecture across Java and Kafka event platforms on AWS."),
    (2, "Frontend Developer (React)", "Studio Pixel", "Montreal, QC", "$95k-$115k CAD",
     "React and TypeScript product work, GraphQL APIs, hybrid schedule."),
    (2, "Machine Learning Engineer", "Vector Health", "Waterloo, ON", "$140k-$175k CAD",
     "Python machine learning services, Docker, AWS, PostgreSQL."),
    (3, "DevOps Engineer", "Cloudhaven", "Remote - Canada", "$125k-$155k CAD",
     "Kubernetes, Terraform, AWS, Linux and CI/CD automation."),
    (3, "Backend Developer", "Harbour Financial", "Toronto, ON", "$105k-$130k CAD",
     "Node.js and PostgreSQL APIs, Redis caching, Docker."),
    (4, "Senior Data Engineer", "Maple Analytics", "Ottawa, ON", "$135k-$165k CAD",
     "Spark and Kafka streaming, Airflow orchestration, Snowflake, dbt."),
    (5, "Full Stack Developer", "Studio Pixel", "Montreal, QC", "$90k-$110k CAD",
     "Vue and Django applications with PostgreSQL; hybrid, 2 days in office."),
    (5, "Java Developer", "Transit Systems", "Ottawa, ON", "$100k-$125k CAD",
     "Spring Boot services, SQL, REST API integrations, Git."),
    (6, "Site Reliability Engineer", "Cloudhaven", "Toronto, ON", "$140k-$170k CAD",
     "Kubernetes on AWS, Terraform, Linux, observability with Elasticsearch."),
    (7, "Junior Data Analyst", "Maple Analytics", "Ottawa, ON", "$55k-$68k CAD",
     "SQL and Python analysis, dbt models, dashboards for stakeholders."),
    (8, "Lead Backend Engineer", "Vector Health", "Toronto, ON", "$160k-$190k CAD",
     "Lead a Python/FastAPI platform team; Kafka, Redis, PostgreSQL."),
    (9, "Angular Developer", "Harbour Financial", "Toronto, ON", "$98k-$118k CAD",
     "Angular and TypeScript banking portals, REST API consumption."),
    (10, "Cloud Engineer", "Northwind", "Vancouver, BC", "$120k-$150k CAD",
     "AWS and Azure migrations, Terraform, Docker, Kubernetes."),
    (11, "Python Developer (Contract)", "Dataworks", "Remote - Canada", "$70/hour CAD",
     "FastAPI and PostgreSQL contract, fully remote, 6 months."),
    (12, "Senior Java Engineer", "Transit Systems", "Ottawa, ON", "$135k-$160k CAD",
     "Senior Spring Boot engineer; Kafka, Oracle SQL, on-site team."),
    (13, "Data Platform Engineer", "Dataworks", "Toronto, ON", "$128k-$152k CAD",
     "Airflow, Spark, dbt and Snowflake platform on AWS."),
    (13, "Entry Level Software Developer", "Studio Pixel", "Montreal, QC",
     "$60k-$72k CAD", "JavaScript and React mentorship program, Git, REST API."),
]


def sample_postings() -> list[dict]:
    now = datetime.now(timezone.utc)
    postings = []
    for days_ago, title, company, location, salary, description in _SAMPLE:
        posted = (now - timedelta(days=days_ago)).date().isoformat()
        postings.append({
            "title": title,
            "company": company,
            "location": location,
            "salary": salary,
            "description": f"[sample posting] {description}",
            "posted_at": posted,
        })
    return postings


def seed(conn: sqlite3.Connection) -> dict:
    """Ingest the sample set through the real pipeline."""
    return PipelineService(conn).ingest("sample-seed", sample_postings())
