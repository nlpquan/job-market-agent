from src.agent import build_graph


def run() -> None:
    graph = build_graph()
    graph.invoke({"postings": [], "scores": {}, "drafts": {}})


if __name__ == "__main__":
    run()
