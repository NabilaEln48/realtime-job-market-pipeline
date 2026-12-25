# Realtime Job Market Pipeline

A real-time job-market data pipeline built with **Python 3.12 + FastAPI**.
Postings arrive from multiple named sources, flow through
normalize → dedupe → enrich stages, land in SQLite, and come back out as
filtered search plus labour-market analytics: skill demand, salary bands,
remote share, hiring companies, posting trends. Saved-search alerts record
a match whenever a newly ingested posting fits.

This is market analytics over job postings — no candidates, no resumes,
no ranking.

## Architecture

```
 sources (boards, feeds, scrapers, API clients)
        |
        v
 POST /postings            POST /postings/batch
        |                          |
        +------------+-------------+
                     v
          +---------------------+
          |  PipelineService    |   one pipeline run per ingest,
          |                     |   counts + events recorded
          |  1. validate        |   bad records rejected, batch survives
          |  2. normalize       |   title/company/location cleanup,
          |                     |   salary parsing + annualization
          |  3. dedupe          |   fingerprint(company+title+location);
          |                     |   duplicates merge, never double-insert
          |  4. enrich          |   skills (taxonomy), seniority,
          |                     |   remote type
          +----------+----------+
                     v
          +---------------------+        +------------------+
          |  SQLite (stdlib)    |<------>|  alert matching  |
          |  postings, skills,  |        |  on new postings |
          |  runs, events,      |        +------------------+
          |  alerts, matches    |
          +----------+----------+
                     v
   GET /postings (search)   GET /analytics/*   GET /stats
   GET /pipeline/runs       GET /alerts/{id}/matches
```

Layers: `app/normalize.py` (pure rules) → `app/pipeline.py` (stage
orchestration) → `app/repositories/` (all SQL) → `app/routes/` (HTTP).
Analytics live in `app/analytics.py`; the skill taxonomy in
`app/taxonomy.py`.

## Normalization & dedupe rules

- **Company**: legal suffixes stripped (`Acme Inc.` → `Acme`), so the same
  employer from different boards collides.
- **Location**: `toronto, on` → `Toronto, ON`.
- **Salary**: free text parsed to an annualized range — `$120k`,
  `$120,000 - $150,000`, `120k-150k CAD`, `€90k`, `$60/hour`
  (× 2080 h/year), `$8,000/month` (× 12). Structured
  `salary_min`/`salary_max` fields win over text when provided.
- **Remote type**: explicit value wins; otherwise detected from
  location/title/description (`hybrid` checked before `remote`, since
  hybrid postings mention remote days). Defaults to `onsite`.
- **Seniority**: from the title — junior / mid / senior / staff / lead
  (`principal` → staff, `entry level`/`intern` → junior, unmarked → mid).
- **Skills**: matched against a maintained taxonomy with aliases
  (`k8s` → kubernetes, `postgres` → postgresql), word-boundary aware so
  JavaScript never counts as Java.
- **Deduplication**: fingerprint = SHA-256 of cleaned
  `company|title|location`. A repeat posting merges instead of inserting:
  its source is appended to `sources`, `seen_count` increments,
  `last_seen` updates, and any newly mentioned skills are added.
- **Partial failure**: in a batch, each record is validated independently.
  Rejected records appear in the ingest report's `errors` (with index)
  and in the pipeline event log; the rest of the batch still lands.

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# API docs at http://localhost:8000/docs
```

The database path comes from `JOB_MARKET_DB` (default
`data/job_market.db`); the schema is created on startup.

With Docker:

```bash
docker compose up --build
# sqlite file persists in the job-market-data volume
```

Load clearly-labelled sample postings so analytics are explorable
immediately (idempotent — reseeding merges as duplicates):

```bash
curl -X POST http://localhost:8000/seed
curl http://localhost:8000/analytics/skills
```

## API reference

### Ingestion

```bash
# Single posting
curl -X POST "http://localhost:8000/postings?source=board-a" \
  -H "Content-Type: application/json" \
  -d '{"title":"Senior Python Developer","company":"Acme Inc.",
       "location":"toronto, on","salary":"$130k-$160k CAD",
       "description":"FastAPI and PostgreSQL on AWS. Hybrid team."}'

# Batch from a named source (per-record errors reported, batch survives)
curl -X POST http://localhost:8000/postings/batch \
  -H "Content-Type: application/json" \
  -d '{"source":"board-b","postings":[
        {"title":"Data Engineer","company":"Maple Analytics",
         "location":"Remote - Canada","salary":"$120k-$145k CAD",
         "description":"Airflow, dbt, Snowflake, Python, SQL"},
        {"title":"Broken record, no company"}]}'
```

Both return an ingest report: `run_id`, `received`, `inserted`,
`duplicates`, `rejected`, `errors[]`, `posting_ids[]`.

### Search

```bash
curl "http://localhost:8000/postings?skill=python&remote_type=hybrid&min_salary=120000&sort=salary&limit=10&offset=0"
curl "http://localhost:8000/postings?q=airflow&location=Toronto&seniority=senior"
curl  http://localhost:8000/postings/1
```

Filters: `q` (title/company/description), `skill`, `location`,
`remote_type`, `seniority`, `min_salary`; `sort=newest|salary`;
`limit`/`offset` pagination with `total` in the response.

### Analytics

```bash
curl http://localhost:8000/stats                      # overview totals
curl http://localhost:8000/analytics/skills           # demand + avg salary per skill
curl http://localhost:8000/analytics/locations        # postings + avg salary per location
curl http://localhost:8000/analytics/companies        # top hiring companies
curl "http://localhost:8000/analytics/trends?days=14" # new postings per day
curl http://localhost:8000/analytics/salary-bands     # distribution by band
curl http://localhost:8000/analytics/remote-share     # remote/hybrid/onsite split
```

Average salary uses each posting's range midpoint; postings without
salary data count toward demand but not toward averages.

### Alerts (saved searches)

```bash
curl -X POST http://localhost:8000/alerts \
  -H "Content-Type: application/json" \
  -d '{"name":"Python in Toronto","skills":["python"],"location":"Toronto"}'
curl http://localhost:8000/alerts
curl http://localhost:8000/alerts/1/matches
curl -X DELETE http://localhost:8000/alerts/1
```

All set criteria must match (keywords/skills: any one hits). Matches are
recorded when a *new* posting is ingested; duplicates don't re-match.

### Pipeline observability

```bash
curl http://localhost:8000/pipeline/runs     # run history with counts
curl http://localhost:8000/pipeline/runs/1
curl http://localhost:8000/pipeline/events   # recent events incl. rejections
curl http://localhost:8000/health
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

49 tests: salary parsing, remote/seniority/skill detection, fingerprint
rules, ingestion normalization, dedupe merge, batch partial failure,
search filters/sorting/pagination, every analytics endpoint, alert
matching, pipeline run counts, seeding. GitHub Actions runs the suite on
every push (`.github/workflows/ci.yml`).

## Tech

Python 3.12 · FastAPI · Pydantic v2 · stdlib `sqlite3` (no ORM) ·
pytest + httpx · Docker · GitHub Actions

Made by ELN
