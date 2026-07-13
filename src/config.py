import os

from dotenv import load_dotenv

load_dotenv()


class NotionConfig:
    """Connection details and property-name mapping for the postings tracker database."""

    token: str = os.environ.get("NOTION_TOKEN", "")
    database_id: str = os.environ.get("NOTION_DATABASE_ID", "")

    prop_title: str = os.environ.get("NOTION_PROP_TITLE", "Title")
    prop_company: str = os.environ.get("NOTION_PROP_COMPANY", "Company")
    prop_location: str = os.environ.get("NOTION_PROP_LOCATION", "Location")
    prop_url: str = os.environ.get("NOTION_PROP_URL", "URL")
    prop_description: str = os.environ.get("NOTION_PROP_DESCRIPTION", "Description")
    prop_posted_at: str = os.environ.get("NOTION_PROP_POSTED_AT", "Posted Date")


class ScoringConfig:
    """Model settings for fit-scoring calls."""

    model: str = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")


class DraftingConfig:
    """Model settings and gating threshold for bullet-drafting calls."""

    model: str = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
    fit_threshold: float = float(os.environ.get("DRAFT_FIT_THRESHOLD", "65"))
