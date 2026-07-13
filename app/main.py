import asyncio
import time

from app.run_logger import build_run_summary, write_run_log
from src.agent import build_graph


async def run() -> None:
    graph = build_graph()
    start = time.monotonic()

    result = await graph.ainvoke(
        {
            "postings": [],
            "scores": {},
            "drafts": {},
            "ingest_failures": [],
            "score_failures": [],
            "draft_failures": [],
        }
    )

    duration = time.monotonic() - start
    summary = build_run_summary(result, duration)
    log_path = write_run_log(summary)
    print(f"run log written to {log_path}")


if __name__ == "__main__":
    asyncio.run(run())
