from src.agent.state import AgentState


def ingest_node(state: AgentState) -> AgentState:
    """Pull job postings from configured sources into state.

    Source connectors are not wired up yet.
    """
    raise NotImplementedError("ingest_node: source connector not yet configured")


def score_node(state: AgentState) -> AgentState:
    """Score each posting in state against the candidate profile."""
    raise NotImplementedError("score_node: scoring logic not yet implemented")


def draft_node(state: AgentState) -> AgentState:
    """Draft tailored bullets for postings that clear the fit threshold."""
    raise NotImplementedError("draft_node: drafting logic not yet implemented")
