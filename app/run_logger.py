import json
import os
import uuid
from datetime import datetime, timezone

from src.agent.state import AgentState

LOG_DIR = "logs"


def _pass_rate(success: int, attempted: int) -> float | None:
    return round(success / attempted, 4) if attempted else None


def build_run_summary(
    state: AgentState, duration_seconds: float, tag: str | None = None
) -> dict:
    postings_processed = len(state["postings"])
    postings_attempted = postings_processed + len(state["ingest_failures"])

    scores_attempted = len(state["scores"]) + len(state["score_failures"])
    drafts_attempted = len(state["drafts"]) + len(state["draft_failures"])

    summary = {
        "run_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(duration_seconds, 2),
        "postings_processed": postings_processed,
        "postings_above_threshold": drafts_attempted,
        "schema_validation": {
            "postings_pass_rate": _pass_rate(postings_processed, postings_attempted),
            "scores_pass_rate": _pass_rate(len(state["scores"]), scores_attempted),
            "drafts_pass_rate": _pass_rate(len(state["drafts"]), drafts_attempted),
        },
        "failures": {
            "ingest": state["ingest_failures"],
            "score": state["score_failures"],
            "draft": state["draft_failures"],
        },
        "postings": {
            str(posting.source_url): {"title": posting.title, "company": posting.company}
            for posting in state["postings"]
        },
        "scores": {
            url: json.loads(score.model_dump_json())
            for url, score in state["scores"].items()
        },
        "drafts": {
            url: json.loads(draft.model_dump_json())
            for url, draft in state["drafts"].items()
        },
    }
    if tag:
        summary["tag"] = tag
    return summary


def write_run_log(summary: dict) -> str:
    os.makedirs(LOG_DIR, exist_ok=True)
    filename = f"{summary['timestamp'].replace(':', '-')}_{summary['run_id']}.json"
    path = os.path.join(LOG_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return path


def build_crash_summary(error: Exception, duration_seconds: float) -> dict:
    return {
        "run_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(duration_seconds, 2),
        "crashed": True,
        "error": f"{type(error).__name__}: {error}",
    }
