# Academic synthesis — PhD Discovery Harness v2

## Research question

Can a **hybrid structural–semantic** discovery pipeline infer operational models from UI-only systems with measurable Tasks A–D fidelity?

## Artefact

The phd-discovery-harness implements:

1. **Platform** — target registration, discovery orchestration, evaluation reports
2. **Agent worker** — Playwright exploration, probing, hybrid agent loop
3. **Gateway** — browser-backed API execution with UI adapters
4. **Metrics** — Entity/Operation F1, parameter discovery, state transitions, side effects

## Empirical design

Four controlled discovery modes (`scripted`, `heuristic`, `llm`, `agent`) × pilot target × optional spa-demo external target.

Protocol: `docs/experiment-protocol.md`  
Ground truth: `platform/config/ground_truth.json`

## Results template

| Mode | Entity F1 | Operation F1 | Param recall | Transition F1 |
|------|-----------|--------------|--------------|---------------|
| scripted | — | — | — | — |
| heuristic | — | — | — | — |
| llm | — | — | — | — |
| agent | — | — | — | — |

Fill after running `harness:batch_evaluate[slug,10]` per mode.

## DSR contribution mapping

| Cycle | Deliverable |
|-------|-------------|
| 1 | Functional scaffold + pilot integration |
| 2 | Reproducible protocol + Tasks A/B evaluation |
| 3 | Task C parameter probing + schema v2 observations |
| 4 | Task D transitions + OpenAPI `x-state-transitions` |
| 5 | Hybrid agent + comparative experiment |
| 6–8 | Side effects, external validity, publication package |

## Limitations

- Catalog fallback in scripted/heuristic modes masks pure inference gaps
- Agent mode requires LiteLLM credentials for full tool-calling loop
- Legacy/applet targets need dedicated adapters (Level 1)
- Thesis claims should separate **internal validity** (pilot) from **external validity** (spa-demo)

## Next publication steps

1. Run 10+ evaluations per mode on pilot-base
2. Export evaluation reports from UI
3. Integrate tables into thesis chapter / article draft
4. Update pilot project progress document with v2.0 results
