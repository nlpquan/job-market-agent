from src.agent.state import AgentState
from src.config import NotionConfig
from src.ingest.notion import fetch_postings
from src.scoring.fit import load_profile, score_posting


async def ingest_node(state: AgentState) -> AgentState:
    """Pull job postings from the Notion tracker database into state."""
    postings, failures = await fetch_postings(NotionConfig())
    return {**state, "postings": postings, "ingest_failures": failures}


def score_node(state: AgentState) -> AgentState:
    """Score each posting in state against the candidate profile."""
    profile = load_profile()
    scores = {
        str(posting.source_url): score_posting(posting, profile)
        for posting in state["postings"]
    }
    return {**state, "scores": scores}


def draft_node(state: AgentState) -> AgentState:
    """Draft tailored bullets for postings that clear the fit threshold."""
    raise NotImplementedError("draft_node: drafting logic not yet implemented")
