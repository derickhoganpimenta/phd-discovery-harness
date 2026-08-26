# DSR Phases 6–8 — Side Effects, External Validity, Publication

## Phase 6 — Levels 4–5 (implemented)

### 6.1 Cancel class + notify → NotificationLog
- `workflows.py` `run_state_workflows` at exploration level ≥ 4 navigates to `/notification_logs` after cancel workflow
- Observations include `result.side_effects` with `{type: notification_log, present: bool}`

### 6.2 Side-effect metrics
- `EvaluationService.side_effect_metrics_for` scores trigger operations and observed side effects
- Reported in evaluation summary and metrics JSON

### 6.3 Semantic equivalence
- `EvaluationService.semantic_match?` for operation name fuzzy matching
- `operation_aliases` in `config/ground_truth.json` (e.g. `member.search` ↔ `member.list`)

### 6.4 Cross-navigation
- `CROSS_NAV_WORKFLOWS` at exploration level 5 probes `/members?q=harness` and `/members`

## Phase 7 — External validity (implemented)

- **Second target:** `targets/spa-demo/` — static SPA demo on port 3001
- **Gateway adapters:** `gateway/adapters/` registry (rails_html, spa_next, legacy_embedded)
- **Cloudflare:** documented in `docs/external-targets.md` with forward headers
- **Catalog independence:** agent mode uses `_operations_from_observations()` without full catalog

## Phase 8 — Publication artefacts

- **Experiment protocol:** `docs/experiment-protocol.md`
- **Academic synthesis:** `docs/academic-synthesis.md`
- **Evaluation UI:** `/targets/:slug/evaluation_reports`
- **Batch aggregation:** `bin/rails harness:batch_evaluate[slug,10]`
- **Observability profile:** `docker compose --profile observability up -d`

## DSR iteration diagram

```
Problem (UI-only systems)
    → Artefact (harness pipeline)
    → Metrics (Tasks A–D, 4 discovery modes)
    → Iteration (DSR cycles 1–n)
    → Publication (thesis chapter / article)
```

## Known limitations (for thesis)

- Browser-backed execution, not native HTTP API reverse engineering
- Anti-bot and Cloudflare require authorized staging + Chrome + forward headers
- Adapter maintenance cost scales with UI pattern diversity
- LLM agent loop quality depends on local LiteLLM configuration

## Commands

```bash
docker compose --profile observability up -d
cd platform && bin/rails harness:evaluate[slug]
bin/rails harness:batch_evaluate[slug,10]
cd targets/spa-demo && npm run dev
```
