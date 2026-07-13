# Failure Log

Every failure hit during development or operation, with root cause and fix.
Recurrence is tracked so silent regressions don't slip back in.

## 1. MCP server subprocess not found on Windows

**What happened:** The Notion MCP server (spawned via `npx`) failed immediately
with `FileNotFoundError [WinError 2] The system cannot find the file specified`,
even though `npx` worked fine from an interactive shell.

**Root cause:** `StdioServerParameters.env` replaces the subprocess environment
entirely rather than extending it. Passing only the `OPENAPI_MCP_HEADERS` value
wiped `PATH`, so Windows couldn't resolve `npx.cmd` when spawning the process
directly (no shell involved). Windows also needed the `.cmd` shim explicitly —
spawning bare `npx` doesn't resolve on Windows without going through a shell.

**Fix applied:** Merge `os.environ` into the subprocess environment instead of
replacing it (`{**os.environ, "OPENAPI_MCP_HEADERS": headers}`), and pick
`npx.cmd` vs `npx` based on `sys.platform`. See `src/ingest/notion.py`.

**Recurred after fix:** No — verified with a live MCP handshake and tool call.

## 2. Wrong Notion API tool name (data source vs. database)

**What happened:** Querying the tracker database failed with
`McpError: Method API-post-database-query not found`.

**Root cause:** Assumed the older Notion API shape (query a database directly
by `database_id`). The current Notion API separates a database from its
underlying data source(s); querying requires a `data_source_id`, obtained by
first retrieving the database via `API-retrieve-a-database`. The MCP server's
actual tool list (`API-query-data-source`, not `API-post-database-query`)
only became visible by listing the server's tools directly instead of
assuming the tool name.

**Fix applied:** Added a resolution step that retrieves the database, reads
its `data_sources[0].id`, and queries that data source instead of the
database ID directly. See `_resolve_data_source_id` in `src/ingest/notion.py`.

**Recurred after fix:** No — verified against a real tracker database, one
posting fetched and validated cleanly.

## 3. Malformed tool-call output crashed the whole graph run

**What happened:** During a live run, the model's drafting tool call came
back as `{"bullets": "{\"posting_source_url\": ...full JSON as a string...}"}`
instead of matching the `DraftBullets` schema. The resulting Pydantic
`ValidationError` propagated all the way up through LangGraph and aborted the
entire run — including the postings that had already scored and drafted
successfully in the same batch.

**Root cause:** `score_node` and `draft_node` called the model and validated
its output inline with no error handling, so one malformed response took down
every other posting in the same batch instead of being isolated and logged.

**Fix applied:** Both nodes now iterate postings individually, catch
exceptions per posting, and record them into `score_failures` /
`draft_failures` on the agent state instead of raising. A bad response now
costs one posting's result, not the run. See `src/agent/nodes.py`.

**Recurred after fix:** Not yet observed again in subsequent runs — will keep
tracking via `score_failures`/`draft_failures` counts once the eval harness
is running regularly.

## 4. Score response missing a required field, in real operation

**What happened:** During the first live run against the full 24-posting
tracker (not the eval set), one posting's fit-score tool call came back
without the required `missing_skills` field, failing `FitScore` validation:
`1 validation error for FitScore / missing_skills / Field required`.

**Root cause:** Same underlying issue as failure 3 - the model's structured
output isn't a hard guarantee, just a strong constraint. This time it omitted
a required field rather than misshaping the whole response.

**Fix applied:** None needed beyond what failure 3 already put in place -
`score_node`'s per-posting isolation caught it, recorded it in
`score_failures`, and the run completed with the other 23 postings scored
normally (23/24, 0.9583 pass rate). This is the isolation fix working as
intended on a real, unplanned occurrence rather than a synthetic test.

**Recurred after fix:** N/A - this *is* the recurrence. Tracked going forward
via `scores_pass_rate` in each run's log; a rate that trends down over many
runs would be the signal to add retry-on-validation-failure rather than just
recording it.

## 5. Highest-scoring posting's own draft failed validation

**What happened:** In the run tagged `citable-first-use` (2026-07-13,
`logs/2026-07-13T06-33-13...json`), the single highest-scoring posting in the
batch (Everfit, "AI Engineer (LLM, Agents)", fit score 78.0) had its draft
attempt fail: the model returned 4 bullets, but `DraftBullets` caps `bullets`
at 3 (`List should have at most 3 items after validation, not 4`). The two
next-highest postings (72.0 each) drafted successfully.

**Root cause:** Same category as failures 3 and 4 - the forced tool schema
constrains the shape the model is instructed to return, but doesn't guarantee
the model stays within array-length limits stated only in the schema
metadata rather than enforced by the tool-call mechanism itself.

**Fix applied:** None needed beyond the existing isolation - `draft_node`
caught it, recorded it in `draft_failures`, and the other 3 above-threshold
postings drafted normally (3/4, 0.75 pass rate). Notable specifically because
it happened to be the top-ranked posting in a run being kept as a citable
reference, which is exactly the scenario per-posting isolation exists for:
losing the best-fit posting's result shouldn't cost the other three.

**Recurred after fix:** N/A - this is the first observed instance of this
specific shape (previous failures were a wrong-structure response and a
missing-field response; this one is an over-length array). If bullet-count
overruns become a recurring pattern, worth tightening the system prompt's
"2-3 bullets" instruction or adding a repair-and-retry step.
