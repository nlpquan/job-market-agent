from datetime import datetime, timezone

from pydantic import BaseModel, Field, HttpUrl


class JobPosting(BaseModel):
    """A single job posting pulled from a source connector."""

    title: str
    company: str
    location: str
    source_url: HttpUrl
    raw_description: str
    posted_at: datetime | None = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
