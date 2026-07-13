from contextlib import asynccontextmanager

import pytest

from src.config import NotionConfig
from src.ingest import notion as notion_module
from src.ingest.notion import NotionApiError, fetch_postings
from tests.helpers import mcp_text_result, notion_page


class FakeSession:
    def __init__(self, responses: dict):
        self.responses = responses
        self.calls = []

    async def call_tool(self, name, args):
        self.calls.append((name, args))
        return mcp_text_result(self.responses[name])


def _patch_session(monkeypatch, session: FakeSession):
    @asynccontextmanager
    async def fake_notion_session(config):
        yield session

    monkeypatch.setattr(notion_module, "notion_session", fake_notion_session)


@pytest.mark.asyncio
async def test_fetch_postings_maps_valid_rows(monkeypatch):
    responses = {
        "API-retrieve-a-database": {"data_sources": [{"id": "ds-1"}]},
        "API-query-data-source": {
            "results": [
                notion_page(
                    page_id="page-1",
                    title="AI Engineer",
                    company="Acme",
                    location="Ho Chi Minh",
                    url="https://example.com/jobs/1",
                    description="Build things.",
                    posted_date="2026-07-01",
                )
            ]
        },
    }
    _patch_session(monkeypatch, FakeSession(responses))

    postings, failures = await fetch_postings(NotionConfig())

    assert failures == []
    assert len(postings) == 1
    assert postings[0].title == "AI Engineer"
    assert postings[0].company == "Acme"
    assert str(postings[0].source_url) == "https://example.com/jobs/1"


@pytest.mark.asyncio
async def test_fetch_postings_resolves_data_source_before_querying(monkeypatch):
    responses = {
        "API-retrieve-a-database": {"data_sources": [{"id": "ds-42"}]},
        "API-query-data-source": {"results": []},
    }
    session = FakeSession(responses)
    _patch_session(monkeypatch, session)

    await fetch_postings(NotionConfig())

    assert session.calls[0][0] == "API-retrieve-a-database"
    assert session.calls[1][0] == "API-query-data-source"
    assert session.calls[1][1]["data_source_id"] == "ds-42"


@pytest.mark.asyncio
async def test_fetch_postings_records_malformed_row_without_dropping_others(monkeypatch):
    good = notion_page(
        page_id="page-good",
        title="AI Engineer",
        company="Acme",
        location="Ho Chi Minh",
        url="https://example.com/jobs/good",
        description="Build things.",
    )
    bad = notion_page(
        page_id="page-bad",
        title="Broken Posting",
        company="Acme",
        location="Ho Chi Minh",
        url="",  # invalid URL -> JobPosting validation fails
        description="Build things.",
    )
    responses = {
        "API-retrieve-a-database": {"data_sources": [{"id": "ds-1"}]},
        "API-query-data-source": {"results": [good, bad]},
    }
    _patch_session(monkeypatch, FakeSession(responses))

    postings, failures = await fetch_postings(NotionConfig())

    assert len(postings) == 1
    assert postings[0].title == "AI Engineer"
    assert len(failures) == 1
    assert failures[0]["page_id"] == "page-bad"


@pytest.mark.asyncio
async def test_fetch_postings_raises_on_notion_api_error(monkeypatch):
    responses = {
        "API-retrieve-a-database": {
            "object": "error",
            "status": 401,
            "code": "unauthorized",
            "message": "API token is invalid.",
        },
    }
    _patch_session(monkeypatch, FakeSession(responses))

    with pytest.raises(NotionApiError, match="API token is invalid"):
        await fetch_postings(NotionConfig())
