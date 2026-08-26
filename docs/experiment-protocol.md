# Experiment Protocol — PhD Discovery Harness

Reproducible experimental protocol aligned with HARNESS.md §8 and Research Plan V4.

## 1. Environment reset

Before each experimental batch:

1. Reset pilot target seed data: `cd ../phd-pilot-base && bin/rails db:seed:replant`
2. Restart harness stack: `docker compose up --build -d`
3. Record versions in the run log:
   - Harness git commit (`git rev-parse HEAD`)
   - Pilot-base commit
   - `DISCOVERY_MODE`, `LLM_MODEL`, browser channel

## 2. Required credentials

| Target | Login URL | Email | Password |
|--------|-----------|-------|----------|
| phd-pilot-base | `/session/new` | `operator@pilot.local` | `password123` |

Discovery **must fail fast** when the landing page redirects to login and credentials are missing or invalid.

## 3. Discovery modes (controlled experiment)

Set per target or via `DISCOVERY_MODE` env:

| Mode | Description |
|------|-------------|
| `scripted` | Catalog-only; no LLM inference |
| `heuristic` | Catalog filtered by visited paths + probe hints |
| `llm` | LiteLLM inference from observations |
| `agent` | Hybrid tool loop (LiteLLM + Playwright tools) |

Run each mode with **N ≥ 10** discovery runs per target for statistical comparison.

## 4. Evaluation procedure

```bash
# Single target
cd platform && bin/rails harness:evaluate[slug]

# Batch (all ready targets)
bin/rails harness:batch_evaluate

# Multi-run aggregation (same slug, N runs)
bin/rails harness:batch_evaluate[slug,10]
```

Ground truth: `platform/config/ground_truth.json` (version `2026-08-26`).

Metrics reported per run:

- **Task A/B:** Entity P/R/F1, Operation P/R/F1 (with alias normalization)
- **Task C:** Parameter P/R, Requiredness accuracy, Type accuracy
- **Task D:** Transition P/R/F1 on `(source_state, action, target_state)` tuples
- **Level 4:** Side-effect presence (NotificationLog entries after cancel+notify)

## 5. Exploration levels

| Level | Behaviour |
|-------|-----------|
| 1 | List pages only |
| 2 | + Detail page navigation |
| 3 | + State-changing workflows (suspend, cancel) |
| 4 | + Side-effect verification (notification logs) |
| 5 | + Cross-navigation (same operation via alternate UI paths) |

Set `exploration_level` on discovery run (default 2).

## 6. Recording results

Export evaluation history from target page or:

```bash
bin/rails runner "EvaluationReport.order(:created_at).each { |r| puts [r.target_system.slug, r.metrics_json['operations']['f1'], r.created_at].join('\t') }"
```

## 7. Comparative experiment (Phase 5)

Publishable table format:

| Mode | Entity F1 (μ±σ) | Operation F1 | Param coverage | Transition F1 |
|------|-----------------|--------------|----------------|---------------|
| scripted | | | | |
| heuristic | | | | |
| llm | | | | |
| agent | | | | |

Document LLM provider, model, temperature (default 0), and `MAX_AGENT_STEPS`.

## 8. Limitations (explicit)

- Browser-backed API synthesis; not a REST reverse-engineering tool
- Anti-bot (Cloudflare) may block external targets — see `docs/external-targets.md`
- Legacy/applet UIs supported at Level 1 only via `legacy_embedded` adapter
- Ground truth never injected into agent worker
