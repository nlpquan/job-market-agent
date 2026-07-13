import asyncio

from src.agent import build_graph


async def run() -> None:
    graph = build_graph()
    await graph.ainvoke(
        {
            "postings": [],
            "scores": {},
            "drafts": {},
            "ingest_failures": [],
            "score_failures": [],
            "draft_failures": [],
        }
    )


if __name__ == "__main__":
    asyncio.run(run())
