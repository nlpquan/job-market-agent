from unittest.mock import MagicMock, patch

import pytest

from src.config import DraftingConfig
from src.drafting.draft import draft_bullets
from tests.helpers import tool_use_message


def test_draft_bullets_returns_valid_output(sample_posting, sample_profile, sample_fit_score):
    valid_input = {
        "posting_source_url": str(sample_posting.source_url),
        "bullets": [
            {"text": "Built a RAG pipeline serving 1000+ daily queries.", "source_experience_id": "exp-1"},
            {"text": "Built REST APIs handling 100+ daily requests.", "source_experience_id": "exp-2"},
        ],
    }
    fake_client = MagicMock()
    fake_client.messages.create.return_value = tool_use_message(
        "submit_draft_bullets", valid_input
    )

    with patch("src.drafting.draft.Anthropic", return_value=fake_client):
        result = draft_bullets(sample_posting, sample_profile, sample_fit_score, DraftingConfig())

    assert len(result.bullets) == 2
    assert result.bullets[0].source_experience_id == "exp-1"


def test_draft_bullets_constrains_source_experience_id_to_real_ids(
    sample_posting, sample_profile, sample_fit_score
):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = tool_use_message(
        "submit_draft_bullets",
        {
            "posting_source_url": str(sample_posting.source_url),
            "bullets": [
                {"text": "Built X.", "source_experience_id": "exp-1"},
                {"text": "Built Y.", "source_experience_id": "exp-2"},
            ],
        },
    )

    with patch("src.drafting.draft.Anthropic", return_value=fake_client):
        draft_bullets(sample_posting, sample_profile, sample_fit_score, DraftingConfig())

    tool_schema = fake_client.messages.create.call_args.kwargs["tools"][0]["input_schema"]
    allowed_ids = tool_schema["$defs"]["BulletCandidate"]["properties"]["source_experience_id"]["enum"]
    assert allowed_ids == ["exp-1", "exp-2"]


def test_draft_bullets_raises_when_no_tool_call_returned(
    sample_posting, sample_profile, sample_fit_score
):
    fake_client = MagicMock()
    fake_client.messages.create.return_value = MagicMock(content=[])

    with patch("src.drafting.draft.Anthropic", return_value=fake_client):
        with pytest.raises(RuntimeError, match="did not include a draft bullets tool call"):
            draft_bullets(sample_posting, sample_profile, sample_fit_score, DraftingConfig())
