from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from src.config import ScoringConfig
from src.scoring.fit import score_posting
from tests.helpers import tool_use_message


def test_score_posting_returns_valid_fit_score(sample_posting, sample_profile):
    valid_input = {
        "score": 72,
        "matched_skills": ["Python"],
        "missing_skills": ["Go"],
        "rationale": "Solid overlap on core skills.",
    }
    fake_client = MagicMock()
    fake_client.messages.create.return_value = tool_use_message("submit_fit_score", valid_input)

    with patch("src.scoring.fit.Anthropic", return_value=fake_client):
        result = score_posting(sample_posting, sample_profile, ScoringConfig())

    assert result.score == 72
    assert result.matched_skills == ["Python"]
    assert result.missing_skills == ["Go"]


def test_score_posting_raises_on_missing_required_field(sample_posting, sample_profile):
    """Regression case: a live tool call once omitted missing_skills entirely
    (FAILURES.md #4). score_posting must raise, not silently coerce."""
    malformed_input = {
        "score": 62,
        "matched_skills": ["Python"],
        "rationale": "No missing_skills field in this response.",
    }
    fake_client = MagicMock()
    fake_client.messages.create.return_value = tool_use_message(
        "submit_fit_score", malformed_input
    )

    with patch("src.scoring.fit.Anthropic", return_value=fake_client):
        with pytest.raises(ValidationError, match="missing_skills"):
            score_posting(sample_posting, sample_profile, ScoringConfig())


def test_score_posting_raises_when_no_tool_call_returned(sample_posting, sample_profile):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = MagicMock(content=[])

    with patch("src.scoring.fit.Anthropic", return_value=fake_client):
        with pytest.raises(RuntimeError, match="did not include a fit score tool call"):
            score_posting(sample_posting, sample_profile, ScoringConfig())
