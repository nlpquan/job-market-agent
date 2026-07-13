import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from pydantic import ValidationError

from src.config import NotionConfig
from src.schema import JobPosting

RETRIEVE_DATABASE_TOOL = "API-retrieve-a-database"
QUERY_DATA_SOURCE_TOOL = "API-query-data-source"


def _server_params(config: NotionConfig) -> StdioServerParameters:
    headers = json.dumps(
        {"Authorization": f"Bearer {config.token}", "Notion-Version": "2025-09-03"}
    )
    npx_command = "npx.cmd" if sys.platform == "win32" else "npx"
    return StdioServerParameters(
        command=npx_command,
        args=["-y", "@notionhq/notion-mcp-server"],
        env={**os.environ, "OPENAPI_MCP_HEADERS": headers},
    )


@asynccontextmanager
async def notion_session(config: NotionConfig):
    async with stdio_client(_server_params(config)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


class NotionApiError(RuntimeError):
    """Raised when the Notion API returns an error response."""


def _raise_if_error(payload: dict) -> None:
    if payload.get("object") == "error":
        raise NotionApiError(
            f"{payload.get('status')} {payload.get('code')}: {payload.get('message')}"
        )


def _plain_text(prop: dict) -> str:
    rich_text = prop.get(prop.get("type", ""), [])
    if not isinstance(rich_text, list):
        return ""
    return "".join(part.get("plain_text", "") for part in rich_text)


def _row_to_posting(page: dict, config: NotionConfig) -> JobPosting:
    props = page.get("properties", {})

    url_prop = props.get(config.prop_url, {})
    source_url = url_prop.get("url") or page.get("url", "")

    date_prop = props.get(config.prop_posted_at, {}).get("date") or {}
    posted_at = date_prop.get("start")

    return JobPosting(
        title=_plain_text(props.get(config.prop_title, {})),
        company=_plain_text(props.get(config.prop_company, {})),
        location=_plain_text(props.get(config.prop_location, {})),
        source_url=source_url,
        raw_description=_plain_text(props.get(config.prop_description, {})),
        posted_at=datetime.fromisoformat(posted_at) if posted_at else None,
    )


async def _resolve_data_source_id(session: ClientSession, database_id: str) -> str:
    result = await session.call_tool(
        RETRIEVE_DATABASE_TOOL, {"database_id": database_id}
    )
    database = json.loads(result.content[0].text)
    _raise_if_error(database)
    data_sources = database.get("data_sources", [])
    if not data_sources:
        raise NotionApiError(f"database {database_id} has no queryable data sources")
    return data_sources[0]["id"]


async def fetch_postings(
    config: NotionConfig,
) -> tuple[list[JobPosting], list[dict]]:
    """Query the tracker database and return (valid postings, malformed rows).

    Each malformed row is reported as {"page_id": ..., "error": ...} rather
    than being silently dropped.
    """
    postings: list[JobPosting] = []
    failures: list[dict] = []

    async with notion_session(config) as session:
        data_source_id = await _resolve_data_source_id(session, config.database_id)

        result = await session.call_tool(
            QUERY_DATA_SOURCE_TOOL,
            {"data_source_id": data_source_id, "page_size": 100},
        )
        payload = json.loads(result.content[0].text)
        _raise_if_error(payload)

        for page in payload.get("results", []):
            try:
                postings.append(_row_to_posting(page, config))
            except ValidationError as exc:
                failures.append({"page_id": page.get("id", ""), "error": str(exc)})

    return postings, failures
