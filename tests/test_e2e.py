from unittest.mock import AsyncMock

import pytest

from src.agent import nodes as nodes_module
from src.agent.graph import build_graph


@pytest.mark.asyncio
async def test_full_graph_run_produces_schema_valid_output(
    monkeypatch, sample_posting, sample_profile, sample_fit_score, sample_draft_bullets
):
    """Runs the real 3-node graph end to end with every external call (MCP,
    Anthropic) mocked, and confirms the final state is fully schema-valid
    with no failures - the happy path the whole pipeline is built around."""

    monkeypatch.setattr(
        nodes_module, "fetch_postings", AsyncMock(return_value=([sample_posting], []))
    )
    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    monkeypatch.setattr(
        nodes_module, "score_posting", lambda posting, profile: sample_fit_score
    )
    monkeypatch.setattr(
        nodes_module,
        "draft_bullets",
        lambda posting, profile, score, config: sample_draft_bullets,
    )

    graph = build_graph()
    result = await graph.ainvoke(
        {
            "postings": [],
            "scores": {},
            "drafts": {},
            "ingest_failures": [],
            "score_failures": [],
            "draft_failures": [],
        }
    )

    assert result["postings"] == [sample_posting]
    assert result["ingest_failures"] == []

    url = str(sample_posting.source_url)
    assert result["scores"][url] is sample_fit_score
    assert result["score_failures"] == []

    assert result["drafts"][url] is sample_draft_bullets
    assert result["draft_failures"] == []


@pytest.mark.asyncio
async def test_full_graph_run_skips_drafting_below_threshold(
    monkeypatch, sample_posting, sample_profile, sample_fit_score
):
    below_threshold_score = sample_fit_score.model_copy(update={"score": 10.0})

    monkeypatch.setattr(
        nodes_module, "fetch_postings", AsyncMock(return_value=([sample_posting], []))
    )
    monkeypatch.setattr(nodes_module, "load_profile", lambda: sample_profile)
    monkeypatch.setattr(
        nodes_module, "score_posting", lambda posting, profile: below_threshold_score
    )
    draft_calls = []
    monkeypatch.setattr(
        nodes_module,
        "draft_bullets",
        lambda posting, profile, score, config: draft_calls.append(posting) or None,
    )

    graph = build_graph()
    result = await graph.ainvoke(
        {
            "postings": [],
            "scores": {},
            "drafts": {},
            "ingest_failures": [],
            "score_failures": [],
            "draft_failures": [],
        }
    )

    assert draft_calls == []
    assert result["drafts"] == {}
