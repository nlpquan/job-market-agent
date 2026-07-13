from pydantic import BaseModel, Field


class ExperienceEntry(BaseModel):
    """A single resume experience entry, keyed so draft bullets can cite their source."""

    id: str = Field(description="Stable identifier referenced by DraftBullets.source_experience_id")
    title: str
    company: str
    bullets: list[str] = Field(description="Existing resume bullets for this entry")


class Profile(BaseModel):
    """Structured candidate profile scored against each job posting."""

    name: str
    skills: list[str]
    experience: list[ExperienceEntry]
