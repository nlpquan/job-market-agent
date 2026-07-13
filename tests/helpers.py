import json
from types import SimpleNamespace


def tool_use_message(name: str, input_dict: dict) -> SimpleNamespace:
    """Build a fake Anthropic Message response containing a single tool_use block."""
    block = SimpleNamespace(type="tool_use", name=name, input=input_dict)
    return SimpleNamespace(content=[block])


def mcp_text_result(payload: dict) -> SimpleNamespace:
    """Build a fake MCP CallToolResult wrapping a JSON payload, matching the
    shape returned by the mcp Python SDK's ClientSession.call_tool."""
    return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(payload))])


def notion_page(
    page_id: str,
    title: str,
    company: str,
    location: str,
    url: str,
    description: str,
    posted_date: str | None = None,
) -> dict:
    """Build a Notion API page object matching the tracker's property schema."""
    return {
        "id": page_id,
        "url": url,
        "properties": {
            "Title": {"type": "title", "title": [{"type": "text", "plain_text": title}]},
            "Company": {
                "type": "rich_text",
                "rich_text": [{"type": "text", "plain_text": company}],
            },
            "Location": {
                "type": "rich_text",
                "rich_text": [{"type": "text", "plain_text": location}],
            },
            "URL": {"type": "url", "url": url},
            "Description": {
                "type": "rich_text",
                "rich_text": [{"type": "text", "plain_text": description}],
            },
            "Posted Date": {
                "type": "date",
                "date": {"start": posted_date} if posted_date else None,
            },
        },
    }
