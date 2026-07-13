from langgraph.graph import END, StateGraph

from src.agent.nodes import draft_node, ingest_node, score_node
from src.agent.state import AgentState


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("score", score_node)
    graph.add_node("draft", draft_node)

    graph.set_entry_point("ingest")
    graph.add_edge("ingest", "score")
    graph.add_edge("score", "draft")
    graph.add_edge("draft", END)

    return graph.compile()
