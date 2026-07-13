from unittest.mock import AsyncMock

import pytest

from src.agent import nodes as nodes_module
from tests.conftest import with_updates


def _empty_state(**overrides) -> dict:
    base = {
        "postings": [],
        "scores": {},
        "drafts": {},
        "ingest_failures": [],
        "score_failures": [],
        "draft_failures": [],
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_ingest_node_populates_postings_from_fetch_postings(monkeypatch, sample_posting):
    mock_fetch = AsyncMock(return_value=([sample_posting], []))
    monkeypatch.setattr(nodes_module, "fetch_postings", mock_fetch)

    result = await nodes_module.ingest_node(_empty_state())

    assert result["postings"] == [sample_posting]
    assert result["ingest_failures"] == []
    mock_fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_ingest_node_passes_through_row_level_failures(monkeypatch, sample_posting):
    mock_fetch = AsyncMock(
        return_value=([sample_posting], [{"page_id": "bad-1", "error": "invalid url"}])
    )
    monkeypatch.setattr(nodes_module, "fetch_postings", mock_fetch)

    result = await nodes_module.ingest_node(_empty_state())

    assert result["postings"] == [sample_posting]
    assert result["ingest_failures"] == [{"page_id": "bad-1", "error": "invalid url"}]


@pytest.mark.asyncio
async def test_ingest_node_catches_full_connection_failure(monkeypatch):
    mock_fetch = AsyncMock(side_effect=RuntimeError("mcp handshake failed"))
    monkeypatch.setattr(nodes_module, "fetch_postings", mock_fetch)

    result = await nodes_module.ingest_node(_empty_state())

    assert result["postings"] == []
    assert len(result["ingest_failures"]) == 1
    assert "mcp handshake failed" in result["ingest_failures"][0]["error"]


def test_score_node_scores_each_posting(monkeypatch, sample_posting, sample_profile, sample_fit_score):
    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    monkeypatch.setattr(nodes_module, "score_posting", lambda posting, profile: sample_fit_score)

    result = nodes_module.score_node(_empty_state(postings=[sample_posting]))

    assert result["scores"][str(sample_posting.source_url)] is sample_fit_score
    assert result["score_failures"] == []


def test_score_node_isolates_per_posting_failure(
    monkeypatch, sample_posting, sample_profile, sample_fit_score
):
    other_posting = with_updates(sample_posting, source_url="https://example.com/jobs/other")

    def fake_score_posting(posting, profile):
        if str(posting.source_url) == str(other_posting.source_url):
            raise ValueError("malformed tool call")
        return sample_fit_score

    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    monkeypatch.setattr(nodes_module, "score_posting", fake_score_posting)

    result = nodes_module.score_node(
        _empty_state(postings=[sample_posting, other_posting])
    )

    assert len(result["scores"]) == 1
    assert str(sample_posting.source_url) in result["scores"]
    assert len(result["score_failures"]) == 1
    assert result["score_failures"][0]["posting_url"] == str(other_posting.source_url)


def test_draft_node_only_drafts_postings_above_threshold(
    monkeypatch, sample_posting, sample_profile, sample_fit_score, sample_draft_bullets
):
    below_threshold_url = "https://example.com/jobs/low-fit"
    above_threshold_url = str(sample_posting.source_url)

    low_score = sample_fit_score.model_copy(update={"score": 10.0})
    high_score = sample_fit_score.model_copy(update={"score": 90.0})

    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    drafted_urls = []

    def fake_draft_bullets(posting, profile, score, config):
        drafted_urls.append(str(posting.source_url))
        return sample_draft_bullets

    monkeypatch.setattr(nodes_module, "draft_bullets", fake_draft_bullets)

    state = _empty_state(
        postings=[sample_posting],
        scores={below_threshold_url: low_score, above_threshold_url: high_score},
    )
    result = nodes_module.draft_node(state)

    assert drafted_urls == [above_threshold_url]
    assert above_threshold_url in result["drafts"]
    assert below_threshold_url not in result["drafts"]


def test_draft_node_isolates_per_posting_failure(
    monkeypatch, sample_posting, sample_profile, sample_fit_score
):
    high_score = sample_fit_score.model_copy(update={"score": 90.0})

    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    monkeypatch.setattr(
        nodes_module,
        "draft_bullets",
        lambda posting, profile, score, config: (_ for _ in ()).throw(
            ValueError("malformed draft tool call")
        ),
    )

    state = _empty_state(
        postings=[sample_posting],
        scores={str(sample_posting.source_url): high_score},
    )
    result = nodes_module.draft_node(state)

    assert result["drafts"] == {}
    assert len(result["draft_failures"]) == 1
    assert result["draft_failures"][0]["posting_url"] == str(sample_posting.source_url)
