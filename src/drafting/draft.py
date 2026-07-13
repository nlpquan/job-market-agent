from anthropic import Anthropic

from src.config import DraftingConfig
from src.schema import DraftBullets, FitScore, JobPosting, Profile

TOOL_NAME = "submit_draft_bullets"

SYSTEM_PROMPT = (
    "You draft 2-3 tailored resume bullet candidates for a specific job posting. "
    "Every bullet must be grounded in one of the candidate's real experience entries "
    "and must not invent achievements or numbers not supported by that entry's "
    "existing bullets. Prefer experience entries whose skills overlap with the "
    "posting's requirements."
)


def _experience_summary(profile: Profile) -> str:
    entries = []
    for entry in profile.experience:
        bullets = "\n".join(f"  - {bullet}" for bullet in entry.bullets)
        entries.append(f"id: {entry.id}\n{entry.title} at {entry.company}\n{bullets}")
    return "\n\n".join(entries)


def _posting_summary(posting: JobPosting) -> str:
    return (
        f"Title: {posting.title}\n"
        f"Company: {posting.company}\n\n"
        f"Description:\n{posting.raw_description}"
    )


def _tool_schema(profile: Profile) -> dict:
    schema = DraftBullets.model_json_schema()
    valid_ids = [entry.id for entry in profile.experience]
    schema["$defs"]["BulletCandidate"]["properties"]["source_experience_id"]["enum"] = (
        valid_ids
    )
    return schema


def draft_bullets(
    posting: JobPosting,
    profile: Profile,
    fit_score: FitScore,
    config: DraftingConfig | None = None,
) -> DraftBullets:
    config = config or DraftingConfig()
    client = Anthropic()

    response = client.messages.create(
        model=config.model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        tools=[
            {
                "name": TOOL_NAME,
                "description": "Submit the drafted bullet candidates for this posting.",
                "input_schema": _tool_schema(profile),
            }
        ],
        tool_choice={"type": "tool", "name": TOOL_NAME},
        messages=[
            {
                "role": "user",
                "content": (
                    f"Candidate experience entries:\n{_experience_summary(profile)}\n\n"
                    f"Job posting:\n{_posting_summary(posting)}\n\n"
                    f"Matched skills: {', '.join(fit_score.matched_skills)}\n"
                    f"Missing skills: {', '.join(fit_score.missing_skills)}\n\n"
                    f'Set posting_source_url to "{posting.source_url}".'
                ),
            }
        ],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == TOOL_NAME:
            return DraftBullets.model_validate(block.input)

    raise RuntimeError("model response did not include a draft bullets tool call")
