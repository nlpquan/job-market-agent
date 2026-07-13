import json

from anthropic import Anthropic

from src.config import ScoringConfig
from src.schema import FitScore, JobPosting, Profile

TOOL_NAME = "submit_fit_score"


def load_profile(path: str = "profile.json") -> Profile:
    with open(path, encoding="utf-8") as f:
        return Profile.model_validate(json.load(f))

SYSTEM_PROMPT = (
    "You score how well a candidate profile fits a job posting. "
    "matched_skills must only list skills present in the candidate's profile. "
    "missing_skills must only list skills the posting appears to require that "
    "are absent from the profile. Base the score on overlap between the "
    "posting's requirements and the profile's skills and experience."
)


def _profile_summary(profile: Profile) -> str:
    experience_lines = []
    for entry in profile.experience:
        bullets = "\n".join(f"  - {bullet}" for bullet in entry.bullets)
        experience_lines.append(f"{entry.title} at {entry.company}\n{bullets}")

    return (
        f"Skills: {', '.join(profile.skills)}\n\n"
        f"Experience:\n" + "\n\n".join(experience_lines)
    )


def _posting_summary(posting: JobPosting) -> str:
    return (
        f"Title: {posting.title}\n"
        f"Company: {posting.company}\n"
        f"Location: {posting.location}\n\n"
        f"Description:\n{posting.raw_description}"
    )


def score_posting(
    posting: JobPosting, profile: Profile, config: ScoringConfig | None = None
) -> FitScore:
    config = config or ScoringConfig()
    client = Anthropic()

    response = client.messages.create(
        model=config.model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        tools=[
            {
                "name": TOOL_NAME,
                "description": "Submit the fit score for this posting.",
                "input_schema": FitScore.model_json_schema(),
            }
        ],
        tool_choice={"type": "tool", "name": TOOL_NAME},
        messages=[
            {
                "role": "user",
                "content": (
                    f"Candidate profile:\n{_profile_summary(profile)}\n\n"
                    f"Job posting:\n{_posting_summary(posting)}"
                ),
            }
        ],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == TOOL_NAME:
            return FitScore.model_validate(block.input)

    raise RuntimeError("model response did not include a fit score tool call")
