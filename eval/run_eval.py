import json
import os
import sys
import uuid
from datetime import datetime, timezone

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.schema import JobPosting
from src.scoring.fit import load_profile, score_posting

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_SET_PATH = os.path.join(EVAL_DIR, "test_postings.json")
RESULTS_DIR = os.path.join(EVAL_DIR, "results")
DRIFT_THRESHOLD = 10.0


def load_test_postings() -> list[JobPosting]:
    with open(TEST_SET_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return [JobPosting.model_validate(row) for row in data]


def latest_previous_result() -> dict | None:
    if not os.path.isdir(RESULTS_DIR):
        return None
    files = sorted(f for f in os.listdir(RESULTS_DIR) if f.endswith(".json"))
    if not files:
        return None
    with open(os.path.join(RESULTS_DIR, files[-1]), encoding="utf-8") as f:
        return json.load(f)


def compute_drift(current_results: list[dict], previous: dict | None) -> list[dict]:
    if not previous:
        return []

    previous_by_url = {r["source_url"]: r["score"] for r in previous["results"]}
    drift = []
    for result in current_results:
        prev_score = previous_by_url.get(result["source_url"])
        if prev_score is None:
            continue
        delta = result["score"] - prev_score
        if abs(delta) >= DRIFT_THRESHOLD:
            drift.append(
                {
                    "source_url": result["source_url"],
                    "title": result["title"],
                    "previous_score": prev_score,
                    "current_score": result["score"],
                    "delta": round(delta, 2),
                }
            )
    return drift


def run() -> tuple[dict, str]:
    postings = load_test_postings()
    profile = load_profile()

    results = []
    failures = []
    for posting in postings:
        try:
            score = score_posting(posting, profile)
        except Exception as exc:
            failures.append({"source_url": str(posting.source_url), "error": str(exc)})
            continue
        results.append(
            {
                "source_url": str(posting.source_url),
                "title": posting.title,
                "company": posting.company,
                "score": score.score,
                "matched_skills": score.matched_skills,
                "missing_skills": score.missing_skills,
                "rationale": score.rationale,
            }
        )

    previous = latest_previous_result()
    drift = compute_drift(results, previous)

    total = len(postings)
    summary = {
        "run_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_postings": total,
        "schema_validation_pass_rate": round(len(results) / total, 4) if total else None,
        "tool_call_failure_rate": round(len(failures) / total, 4) if total else None,
        "results": results,
        "failures": failures,
        "drift": drift,
    }

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(
        RESULTS_DIR, f"{summary['timestamp'].replace(':', '-')}.json"
    )
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    return summary, out_path


def main() -> None:
    summary, out_path = run()
    print(f"postings evaluated: {summary['total_postings']}")
    print(f"schema validation pass rate: {summary['schema_validation_pass_rate']}")
    print(f"tool-call failure rate: {summary['tool_call_failure_rate']}")
    if summary["drift"]:
        print(f"score drift flagged ({DRIFT_THRESHOLD}+ point change):")
        for d in summary["drift"]:
            print(f"  - {d['title']}: {d['previous_score']} -> {d['current_score']}")
    else:
        print("no score drift flagged")
    print(f"results written to {out_path}")


if __name__ == "__main__":
    main()
