"""Pydantic request/response schemas for the API."""

from pydantic import BaseModel, Field, field_validator


class PostingIn(BaseModel):
    """One raw posting as a source sends it; the pipeline cleans it up."""

    title: str = Field(min_length=1, max_length=300)
    company: str = Field(min_length=1, max_length=200)
    location: str | None = None
    description: str = ""
    url: str | None = None
    salary: str | None = Field(
        default=None,
        description="Free-text salary, e.g. '$120k-$150k CAD' or '$60/hour'.",
    )
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str | None = None
    remote_type: str | None = Field(
        default=None, description="remote | hybrid | onsite; detected if omitted."
    )
    posted_at: str | None = Field(
        default=None, description="ISO date/datetime the source published it."
    )

    @field_validator("title", "company", mode="before")
    @classmethod
    def _strip_required(cls, value):
        return value.strip() if isinstance(value, str) else value


class BatchIn(BaseModel):
    """A batch from one named source.

    Records stay raw dicts here so one malformed record is reported in the
    pipeline run instead of rejecting the whole batch with a 422.
    """

    source: str = Field(min_length=1, max_length=100)
    postings: list[dict] = Field(min_length=1)


class AlertIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    keywords: list[str] = []
    skills: list[str] = []
    location: str | None = None
    remote_type: str | None = None

    @field_validator("remote_type")
    @classmethod
    def _valid_remote_type(cls, value):
        if value is not None and value.lower() not in ("remote", "hybrid", "onsite"):
            raise ValueError("remote_type must be remote, hybrid or onsite")
        return value.lower() if value else value


class PostingOut(BaseModel):
    id: int
    title: str
    company: str
    location: str
    remote_type: str
    seniority: str
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    description: str
    url: str | None
    sources: list[str]
    skills: list[str]
    seen_count: int
    first_seen: str
    last_seen: str


class RecordError(BaseModel):
    index: int
    error: str


class IngestReport(BaseModel):
    run_id: int
    source: str
    received: int
    inserted: int
    duplicates: int
    rejected: int
    errors: list[RecordError] = []
    posting_ids: list[int] = []


class SearchResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[PostingOut]


class PipelineRunOut(BaseModel):
    id: int
    source: str
    started_at: str
    finished_at: str | None
    received: int
    inserted: int
    duplicates: int
    rejected: int


class PipelineEventOut(BaseModel):
    id: int
    run_id: int | None
    event_type: str
    message: str
    created_at: str


class AlertOut(BaseModel):
    id: int
    name: str
    keywords: list[str]
    skills: list[str]
    location: str | None
    remote_type: str | None
    created_at: str


class AlertMatchOut(PostingOut):
    match_id: int
    matched_at: str
