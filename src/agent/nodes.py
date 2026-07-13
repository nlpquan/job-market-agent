from src.agent.state import AgentState
from src.config import NotionConfig
from src.ingest.notion import fetch_postings


async def ingest_node(state: AgentState) -> AgentState:
    """Pull job postings from the Notion tracker database into state."""
    postings, failures = await fetch_postings(NotionConfig())
    return {**state, "postings": postings, "ingest_failures": failures}


def score_node(state: AgentState) -> AgentState:
    """Score each posting in state against the candidate profile."""
    raise NotImplementedError("score_node: scoring logic not yet implemented")


def draft_node(state: AgentState) -> AgentState:
    """Draft tailored bullets for postings that clear the fit threshold."""
    raise NotImplementedError("draft_node: drafting logic not yet implemented")
