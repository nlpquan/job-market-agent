import argparse
import asyncio
import sys
import time

from app.run_logger import build_crash_summary, build_run_summary, write_run_log
from src.agent import build_graph


async def run(tag: str | None = None) -> None:
    graph = build_graph()
    start = time.monotonic()

    try:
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
    except Exception as exc:
        duration = time.monotonic() - start
        log_path = write_run_log(build_crash_summary(exc, duration))
        print(f"run crashed, log written to {log_path}: {exc}", file=sys.stderr)
        raise

    duration = time.monotonic() - start
    summary = build_run_summary(result, duration, tag=tag)
    log_path = write_run_log(summary)
    print(f"run log written to {log_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tag", default=None, help="Label stored in the run log for later reference"
    )
    args = parser.parse_args()
    asyncio.run(run(tag=args.tag))


if __name__ == "__main__":
    main()
