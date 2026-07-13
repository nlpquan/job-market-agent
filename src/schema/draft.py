from pydantic import BaseModel, Field


class BulletCandidate(BaseModel):
    """A single tailored resume bullet tied back to a source experience entry."""

    text: str
    source_experience_id: str = Field(
        description="Identifier of the resume experience entry this bullet is derived from"
    )


class DraftBullets(BaseModel):
    """Tailored bullet candidates drafted for a specific posting."""

    posting_source_url: str
    bullets: list[BulletCandidate] = Field(min_length=2, max_length=3)
