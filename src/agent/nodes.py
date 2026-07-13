from src.agent.state import AgentState
from src.config import DraftingConfig, NotionConfig
from src.drafting.draft import draft_bullets
from src.ingest.notion import fetch_postings
from src.scoring.fit import load_profile, score_posting


async def ingest_node(state: AgentState) -> AgentState:
    """Pull job postings from the Notion tracker database into state."""
    try:
        postings, failures = await fetch_postings(NotionConfig())
    except Exception as exc:
        return {
            **state,
            "postings": [],
            "ingest_failures": [{"page_id": None, "error": str(exc)}],
        }
    return {**state, "postings": postings, "ingest_failures": failures}


def score_node(state: AgentState) -> AgentState:
    """Score each posting in state against the candidate profile."""
    profile = load_profile()

    scores = {}
    failures = []
    for posting in state["postings"]:
        url = str(posting.source_url)
        try:
            scores[url] = score_posting(posting, profile)
        except Exception as exc:
            failures.append({"posting_url": url, "error": str(exc)})

    return {**state, "scores": scores, "score_failures": failures}


def draft_node(state: AgentState) -> AgentState:
    """Draft tailored bullets for postings that clear the fit threshold."""
    profile = load_profile()
    config = DraftingConfig()

    postings_by_url = {str(posting.source_url): posting for posting in state["postings"]}

    drafts = {}
    failures = []
    for url, score in state["scores"].items():
        if score.score < config.fit_threshold:
            continue
        try:
            drafts[url] = draft_bullets(postings_by_url[url], profile, score, config)
        except Exception as exc:
            failures.append({"posting_url": url, "error": str(exc)})

    return {**state, "drafts": drafts, "draft_failures": failures}
