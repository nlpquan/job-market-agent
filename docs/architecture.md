# Architecture

## Pipeline

The agent is a three-node graph that runs sequentially: ingest, then score, then draft.
Each node reads and writes a shared state object and produces output that's validated
against a Pydantic schema before being accepted.

```
                    +------------------+
                    |  Notion tracker   |
                    |  (postings you    |
                    |   curate)         |
                    +--------+---------+
                             |  MCP (stdio)
                             v
+-------------+     +------------------+     +------------------+
|   ingest    | --> |      score       | --> |      draft       |
|             |     |                  |     |                  |
| query the   |     | Anthropic API,   |     | Anthropic API,   |
| tracker via |     | forced tool call |     | forced tool call |
| the Notion  |     | -> FitScore      |     | -> DraftBullets, |
| MCP server, |     | per posting      |     | only for postings|
| map rows -> |     |                  |     | >= fit threshold |
| JobPosting  |     |                  |     |                  |
+-------------+     +------------------+     +------------------+
                                                        |
                                                        v
                                          +------------------------+
                                          | logs/<timestamp>.json   |
                                          | run summary: postings   |
                                          | processed, schema pass  |
                                          | rates, failures         |
                                          +------------------------+
```

## Nodes

**ingest** (`src/ingest/notion.py`) - Spawns the official Notion MCP server as a
subprocess over stdio, resolves the tracker database's data source, and queries it.
Each row is mapped into a `JobPosting`. Rows that fail schema validation are recorded
in `ingest_failures` rather than dropped, so a single malformed row doesn't lose the
rest of the batch. A full connection failure (bad token, network error) is caught the
same way, so the node degrades to "zero postings, one failure record" instead of
crashing the run.

**score** (`src/scoring/fit.py`) - For each posting, calls the Anthropic API with a
tool definition built from `FitScore`'s JSON schema and `tool_choice` forced to that
tool, so the model's response is structured output rather than free text to parse.
Per-posting failures (malformed tool call, API error) are caught and recorded in
`score_failures`.

**draft** (`src/drafting/draft.py`) - Same forced-tool-call pattern as scoring, but
only runs for postings whose fit score clears `DRAFT_FIT_THRESHOLD`. The tool schema's
`source_experience_id` enum is built per-call from the candidate profile's actual
experience entry IDs, so a bullet can't cite an experience entry that doesn't exist.

## State and schemas

`AgentState` (`src/agent/state.py`) threads `postings`, `scores`, `drafts`, and three
parallel failure lists through the graph. All four output schemas live in
`src/schema/`: `JobPosting`, `Profile`, `FitScore`, `DraftBullets`.

## Tool-use integration

Ingestion is MCP tool-use, not a hardcoded Notion API client: `src/ingest/notion.py`
spawns `npx @notionhq/notion-mcp-server` and drives it via the `mcp` Python SDK's
stdio client, calling `API-retrieve-a-database` and `API-query-data-source` as MCP
tools rather than making direct HTTP calls against the Notion REST API.

## Logging and scheduling

Every run of `app/main.py` writes a structured JSON summary to `logs/` (gitignored -
these are operational artifacts, not project history) via `app/run_logger.py`, whether
it completes normally or crashes partway through. `infra/register_scheduled_task.ps1`
registers a Windows Task Scheduler job that runs the pipeline once a day.

## Evaluation

`eval/test_postings.json` is a fixed snapshot of 24 real postings. `eval/run_eval.py`
re-scores that fixed set on demand and writes a timestamped result to `eval/results/`
(committed - this is the regression history, not a transient log), comparing the new
scores against the most recent prior run and flagging any posting whose score moved by
10+ points.
