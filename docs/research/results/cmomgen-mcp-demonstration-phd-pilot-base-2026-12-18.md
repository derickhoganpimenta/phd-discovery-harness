# CMOMgen Concepts and MCP Demonstration on `phd-pilot-base`

**Date:** 2026-12-18
**Study:** `sasi-cmomgen-demonstration-v1`
**Valid run:** `20261218-run09` / Discovery Run `980190992`
**Status:** technical demonstration completed; human semantic review pending.

## Scope and interpretation

This is a descriptive demonstration, with no before-and-after comparison or causal inference. The harness adapts concepts from CMOMgen/CMOM-RS—label preprocessing, lexical selection of covering sets, and pattern retrieval—to propose alignments between API concepts observed in the target and an independent vocabulary. Integration uses a read-only MCP sidecar.

The run **did not execute the upstream repository as a full reproduction**. The upstream reproduction workspace remains separate; its prerequisites and limitations are documented in `research/reproduction/cmomgen-original/`. The run should also not be described as validated semantic matching: lexical outputs are candidate hypotheses pending review.

## Reproducible configuration

- **Target:** `phd-pilot-base`, in isolated Compose project `sasi-demo-target-20261218-run09`, HTTP port `3007`, PostgreSQL port `5440`.
- **Target upstream snapshot:** commit `7ee389d3ec8eb372c585cc9d30683c27312346d2`; tree `473983dc68599eb7b950db6d5e55c209347b0643`; Compose SHA-256 `0b2dd027d03b5f3194d1a2ff1176923bd273497e2d373cb0b894a6c928905d1d`.
- **Reset:** per-model counts and hashes are in [reset.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/reset.json). `created_at`, `updated_at`, and `User.password_digest` (with a nondeterministic BCrypt salt) were excluded from the fingerprint.
- **Harness:** branch `codex/sasi-mcp-development`, commit `7ee389d3ec8eb372c585cc9d30683c27312346d2`; the working tree was dirty. Hashes for critical files and images are in the [manifest](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/manifest.json).
- **Model:** OpenAI `gpt-4o-mini`, temperature `0`; no seed was configured. The API key was not exported to artifacts.
- **Treatment:** `SASI_SEMANTIC_CONTEXT_MODE=mcp`, `SASI_ALIGNMENT_MODE=off`; configuration was verified inside the worker. Composer/ICL was disabled. The mounted corpus was W3C ORG v1.0.0, split `train`, SHA-256 `7e5a42338b19c2433ed1369dfbcdc7419a542639635cc08b6e064eefde3b1305`.
- **Protocol/SDK:** MCP `2025-11-25`, SDK `mcp` 1.30.0; worker Python 3.12, Playwright 1.66.0; target Ruby 3.3.7.
- **Corpus:** ten ORG terms independent of the target; no ICL examples were used. Upstream provenance is in `sources/README.md`.

## Observed results

The worker stored four target observations and completed inference with MCP semantic context applied. The manifest records hashes for the source Operational Model and semantic context. The aligner submitted 23 source concepts (7 entities and 16 operations) for retrieval and produced 23 proposals: **21 `unresolved` and 2 lexical proposals**. The run metric records 28 MCP calls/retrievals in total.

The two proposals not marked `unresolved` were `Member` → `org:hasMember` and `Membership` → `org:Membership`. Both were selected by `cmom-rs-lexical-full-coverage`; the output sets `semantic_review_required=true`. Although the `confidence` field is `0.94`, this is the lexical selector's score and **is not a probability of semantic correctness or an approval**. Details and references are in [semantic-proposals.sanitized.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-proposals.sanitized.json).

A [CSV review worksheet](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-review-worksheet.csv) and a [sanitized observation evidence index](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/observation-evidence-index.sanitized.json) were prepared for subsequent adjudication. Both omit row values, credentials, cookies, and personal data; reviewer decisions and notes are blank.

Generation produced eight API operations covering list and detail access for members, memberships, sessions, and notification logs. The API passed these read-only functional checks, with no mutations to the target:

| Check | Result |
|---|---:|
| `GET /docs` | HTTP 200 |
| `GET /openapi.json` | HTTP 200 |
| `POST /v1/session` with seed credential | success; token not recorded |
| `GET /v1/members` with session | HTTP 200; 10 of 10 records returned |

Sanitized results: [api-validation.sanitized.json](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/api-validation.sanitized.json). The OpenAPI 3.1 document passed local structural checks (9 paths and 9 operations, including the session route); no formal OpenAPI validator was installed. The sanitized document and runtime manifest are in `evidence/generated-api.sanitized.json`.

## Evidence and benefits supported by this run

- **MCP context boundary operated:** the worker queried the sidecar and used the returned context during inference; [mcp-transport.sanitized.log](../../../research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/mcp-transport.sanitized.log) preserves requests without session IDs or internal IP addresses.
- **Proposal traceability:** each proposal includes corpus identifiers, retrieved IDs, the selection method, and observation references. Cases without coverage remain visible as `unresolved`.
- **Link between alignment and generation:** the run associated hashed context, the Operational Model, OpenAPI, and runtime manifest with the same Discovery Run.
- **Limited functional validation:** documentation, OpenAPI, session authentication, and one GET operation were exercised against the authorized target.

The artifacts demonstrate integration, traceability, and operation in this case. They do not show that the ontology improved precision, completeness, or quality relative to a condition without an ontology.

## Preserved preparation failures

The attempts were not deleted or included in the valid results:

- `run06`: MCP retrieval occurred; inference failed. The initial failure did not preserve sufficient detail.
- `run07`: malformed LLM data (`KeyError: 'name'`); this led to explicit defensive normalization.
- `run08`: generation completed, but the run was excluded because worker recreation loaded `semantic_context=off` and `alignment=mcp`; no MCP context was provided before inference.
- `run05`: exploration failed because the tool schema lacked required parameters and dispatch supplied `base_url` twice.

`run09` was enqueued only after verifying `context=mcp`, `alignment=off`, corpus, model, and key configuration inside the container. See each attempt's `attempt-status.json`.

Normal MCP session shutdown also emitted `ClosedResourceError` in the sidecar SSE writer after the `DELETE /mcp` request; the run completed and tool requests received HTTP 200 responses. This shutdown noise should be monitored, but it was not treated as an inference failure.

## Limitations and next steps

1. Obtain expert review of all 23 proposals, especially the two lexical hypotheses; record the relation, evidence, and decision. Do not assume that `equivalent` means correct.
2. Review/approve public Schema.org↔ORG examples before any ICL run; this run did not test example-guided composition.
3. Validate all eight operations and authorized workflows, including behavior, contracts, and parameters, beyond the single GET that was exercised.
4. Repeat the run with a reset and frozen configuration to characterize operational reproducibility; this case is a single run, not a statistical sample.
5. Preserve `run01`–`run08` as preparation history, excluded from treatment results.

No independent ground truth or semantic judgment was created for this run. No semantically correct correspondence, causal benefit, or full CMOMgen reproduction is claimed.
