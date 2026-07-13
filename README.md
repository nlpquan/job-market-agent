# job-market-agent

Scans curated job postings, scores fit against a structured resume profile, and drafts
tailored application bullets for postings that clear a fit threshold.

## Run log sample

Output from `eval/run_eval.py` against the fixed 24-posting regression set
(`eval/results/`):

```json
{
  "total_postings": 24,
  "schema_validation_pass_rate": 1.0,
  "tool_call_failure_rate": 0.0,
  "results": [
    {
      "title": "AI Engineer (LLM, Agents)",
      "company": "Everfit",
      "score": 78.0,
      "matched_skills": ["Python", "FastAPI", "RAG", "LLM Fine-Tuning (LoRA/PEFT)", "Multi-Agent Orchestration"],
      "missing_skills": ["Direct OpenAI/Anthropic SDK usage", "LangGraph", "LLM observability"]
    },
    {
      "title": "Chief AI Transformation Officer-CAITO, Data Warehousing",
      "company": "CMC Technology & Solution",
      "score": 3.0,
      "rationale": "This is a C-level executive role requiring 15+ years of IT leadership and enterprise-scale experience, while the candidate is an early-career developer with personal AI projects and no leadership or enterprise track record."
    }
  ]
}
```

Scores across the set ranged from 3 to 78, and every posting produced schema-valid
output on the first try.

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full pipeline diagram. In
short: `ingest` pulls postings from a Notion tracker via the Notion MCP server, `score`
rates each one against a candidate profile through a forced structured tool call, and
`draft` writes tailored resume bullets for postings that clear a fit threshold - all
three nodes run as a LangGraph state graph.

## Technical win

The first live drafting run hit a real failure: the model's tool call came back with
the entire response wrapped as a string inside one field instead of matching the
`DraftBullets` schema, and the resulting validation error crashed the whole graph
invocation - including postings that had already scored and drafted successfully in
the same run. Fixed by isolating failures per posting instead of per batch, so one bad
response now costs one result instead of the run. Full writeup in
[eval/FAILURES.md](eval/FAILURES.md#3-malformed-tool-call-output-crashed-the-whole-graph-run).

## Metrics

From two live runs against the real tracker (not the eval snapshot), run back to back:

- **Postings processed:** 24 real postings each run
- **Postings scored above the fit threshold (drafted):** 5, then 4 on the next run -
  the model's judgment isn't perfectly deterministic near the threshold boundary,
  which the eval harness's drift check exists to catch if it gets worse over time
- **Schema-validation pass rate:** 100% postings, 100% drafts both runs; scores hit
  100% on one run and 95.8% (23/24) on the other - the one miss is failure 4 in
  `eval/FAILURES.md`, caught and isolated rather than crashing the run
- **Tool-call failure rate across both live runs:** 1 failure out of 48 scoring calls
  (~2%)

## How to run locally

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in `NOTION_TOKEN`, `NOTION_DATABASE_ID`, and
`ANTHROPIC_API_KEY`. Add a `profile.json` in the project root matching the `Profile`
schema in `src/schema/profile.py` (skills and experience entries, each with a stable
`id`).

Run the pipeline once:

```
python -m app.main
```

Re-score the fixed regression set:

```
python eval/run_eval.py
```

A Windows Task Scheduler job can be installed to run the pipeline daily -
see `infra/register_scheduled_task.ps1`.

## Failures

Every real failure hit during development or operation - what happened, root cause,
the fix, and whether it recurred - is logged in
[eval/FAILURES.md](eval/FAILURES.md).
