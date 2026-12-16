# Exploratory run evidence — 2026-12-16

This directory preserves a sanitized evidence bundle for the exploratory
`phd-pilot-base` comparisons described in
[`phd-pilot-base-comparison-2026-12-16.md`](../../results/phd-pilot-base-comparison-2026-12-16.md).

## Files

- `run-summary.json` — run IDs, status/timestamps, target slug, counts, engine
  metadata, MCP call counts, corpus versions, proposal relation counts, two
  representative candidate expressions, and summarized evaluation metrics.
- `agent-worker.log` — worker start/completion lines for the CMOM-RS/MCP runs.
- `semantic-mcp.log` — MCP request processing and HTTP response excerpts from
  the sidecar logs. Peer addresses and session identifiers were removed.
- `SHA256SUMS` — SHA-256 checksums for the three evidence files above.

No raw observations, page URLs, screenshots, cookies, credentials, or target
records are included. The run summary was exported from the Rails database on
2026-12-16 in current harness revision `2bbbf43`; this revision now tracks the
target source but was not recorded by the historical runs. The source MCP logs identify
generic `CallToolRequest` messages and HTTP status codes; they do not identify
the tool name or establish semantic correctness. The run metadata and alignment
proposals in the JSON summary supplement that transport evidence.

## Evidence interpretation

Runs `980190986` and `980190987` completed with the `cmomgen-lexical-rs-mcp-v1`
engine and 23 structurally valid proposals each. The v1 corpus left 19
proposals unresolved; the v2 corpus returned 6 `equivalent` and 17
`composed_from` candidate sets. Structural validation is not semantic
adjudication. The v2 vocabulary was derived from this target, so it is not an
independent benchmark. Ground truth contains no semantic alignment labels;
semantic precision/recall/F1 remain unevaluated.

The current target source is versioned in `bases/phd-pilot-base/` in revision
`2bbbf43`. No target tree hash was recorded at run time, so the historical runs
cannot be tied conclusively to byte-identical source. The corresponding branch is
[`codex/sasi-mcp-development`](https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development).
The logs and database snapshot establish what was observed in these local
executions; they do not make the sequential, non-reset comparison causal or
replicated.
