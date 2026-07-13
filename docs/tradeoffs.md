# Tradeoffs

Decisions made during the build, and why the alternative was passed over.

## Notion as the ingestion source, not a job board API

Job board APIs (LinkedIn Talent API, Indeed Publisher API) mostly require partner or
enterprise approval that isn't available for a personal project, and scraping a job
board directly raises ToS concerns and isn't really an MCP tool-use integration
anyway - it's a scraper wearing an MCP label. Notion has an official, actively
maintained MCP server, so the integration demonstrates real tool-use rather than a
hand-rolled wrapper, and it doubles as the tracker: postings get pulled in, scored,
and drafted against the same place they're curated, instead of syncing between two
systems.

Cost: postings only enter the pipeline when manually added to the tracker. There's no
autonomous discovery step. That's a deliberate scope boundary, not an oversight - the
project is ingest/score/draft against curated postings, not a crawler.

## Forced tool calls instead of prompt-and-parse

Both scoring and drafting build a tool definition directly from the target Pydantic
model's JSON schema and set `tool_choice` to force that tool, rather than asking the
model to "return JSON matching this shape" in the prompt and parsing the response
text. This trades a slightly more verbose call for a response that's structurally
constrained by the API rather than merely requested. It still isn't a guarantee - a
live run produced one malformed tool call where the model's response didn't match the
schema shape - but it took a full validation error, not a truncated or commentary-
wrapped JSON blob.

## Per-node failure isolation instead of fail-fast

`score_node` and `draft_node` catch exceptions per posting instead of per batch. This
was a direct response to the malformed tool call above: the first version let a single
bad response crash the entire graph invocation, losing every other posting's result in
the same run. The cost is that a systemic problem (e.g., an expired API key) now
produces N failure records instead of one clear error - acceptable for an unattended
job where a full log of what failed matters more than fast failure.

## Windows Task Scheduler instead of a VM with cron

The project brief allows either. A VM keeps the agent running independent of any one
machine, but requires provisioning and paying for a server. Task Scheduler runs on the
machine already being used for the job search, at no additional cost, at the price of
only running while that machine is on. For the current usage pattern - one person,
one laptop, checked daily anyway - the uptime tradeoff wasn't worth the added
infrastructure.

## No cap on daily draft volume

`draft_node` runs against every posting that clears `DRAFT_FIT_THRESHOLD`, with no
per-run limit on how many get drafted. This is fine at the current tracker size, but
means cost scales linearly with however many new above-threshold postings accumulate
between runs. Revisit if the tracker grows large enough for that to matter - a per-run
cap or a "only draft postings not already drafted" check would be the fix, not a
redesign.

## Committing eval/results/, gitignoring logs/

Both are JSON run summaries, treated differently. `logs/` is operational output from
real runs - it can contain postings pulled from a private tracker and is gitignored
accordingly. `eval/results/` is the regression history against a fixed, already-public
test set, and it's the evidence that scoring hasn't silently drifted between changes -
worth keeping in the repo rather than treating as disposable.
