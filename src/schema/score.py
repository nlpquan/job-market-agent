from pydantic import BaseModel, Field, field_validator


class FitScore(BaseModel):
    """Result of scoring a posting against the candidate profile."""

    score: float = Field(ge=0, le=100, description="Overall fit score, 0-100")
    matched_skills: list[str]
    missing_skills: list[str]
    rationale: str = Field(description="One-line explanation of the score")

    @field_validator("rationale")
    @classmethod
    def rationale_is_one_line(cls, value: str) -> str:
        if "\n" in value:
            raise ValueError("rationale must be a single line")
        return value
