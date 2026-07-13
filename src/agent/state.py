from typing import TypedDict

from src.schema import DraftBullets, FitScore, JobPosting


class AgentState(TypedDict):
    """State threaded through the ingest -> score -> draft pipeline."""

    postings: list[JobPosting]
    scores: dict[str, FitScore]
    drafts: dict[str, DraftBullets]
    ingest_failures: list[dict]
    score_failures: list[dict]
    draft_failures: list[dict]
