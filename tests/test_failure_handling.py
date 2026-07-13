"""
Regression tests for real failures logged in eval/FAILURES.md.

Each test replays the exact malformed shape observed in a real run, going
through the real production code path (not a generic mock), to confirm the
failure is caught and isolated rather than crashing the run.
"""

from unittest.mock import MagicMock, patch

from src.agent import nodes as nodes_module
from tests.conftest import with_updates
from tests.helpers import tool_use_message


def test_missing_missing_skills_field_is_caught_not_crashed(monkeypatch, sample_posting, sample_profile):
    """FAILURES.md #4: a live run got a FitScore tool call back without the
    required missing_skills field. score_node must record it as a failure
    for that one posting and keep scoring the rest of the batch."""

    good_posting = with_updates(sample_posting, title="Good Posting")
    bad_posting = with_updates(
        sample_posting,
        title="Bad Posting",
        source_url="https://example.com/jobs/bad-posting",
    )

    # Exact shape observed in the real failure: missing_skills omitted entirely.
    malformed_payload = {
        "score": 62,
        "matched_skills": ["Python"],
        "rationale": "Some rationale, no missing_skills field.",
    }
    valid_payload = {
        "score": 72,
        "matched_skills": ["Python"],
        "missing_skills": ["Go"],
        "rationale": "Solid overlap.",
    }

    fake_client = MagicMock()

    def fake_create(**kwargs):
        prompt = kwargs["messages"][0]["content"]
        if "Bad Posting" in prompt:
            return tool_use_message("submit_fit_score", malformed_payload)
        return tool_use_message("submit_fit_score", valid_payload)

    fake_client.messages.create.side_effect = fake_create

    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)

    with patch("src.scoring.fit.Anthropic", return_value=fake_client):
        state = {
            "postings": [good_posting, bad_posting],
            "scores": {},
            "drafts": {},
            "ingest_failures": [],
            "score_failures": [],
            "draft_failures": [],
        }
        result = nodes_module.score_node(state)

    # The whole run did not crash, and the good posting still scored.
    assert str(good_posting.source_url) in result["scores"]
    assert result["scores"][str(good_posting.source_url)].score == 72

    # The bad posting was isolated as a failure, not silently dropped or crashed on.
    assert str(bad_posting.source_url) not in result["scores"]
    assert len(result["score_failures"]) == 1
    assert result["score_failures"][0]["posting_url"] == str(bad_posting.source_url)
    assert "missing_skills" in result["score_failures"][0]["error"]
