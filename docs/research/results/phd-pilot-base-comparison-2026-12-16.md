# Exploratory MCP wiring comparison (pre-CMOM-RS adaptation): phd-pilot-base

**Date:** 2026-12-16 (UTC)  
**Target:** `host-docker-internal` (`http://host.docker.internal:3000`)  
**Purpose:** record the initial MCP wiring comparison with semantic alignment disabled versus the retrieval-only implementation that preceded the CMOM-RS lexical adaptation.

## Setup

Both runs used the same registered target, heuristic discovery, `server_html` UI profile, and exploration level 2. The target was configured with LLM and mutation behavior disabled. The baseline ran with `SASI_ALIGNMENT_MODE=off`; the treatment ran with `SASI_ALIGNMENT_MODE=mcp`. The treatment used corpus version `sasi-pilot-2026-12-15-v1` (SHA-256 `bbcbca0e247ce093109bfc4fa49dc02cb3262aba897ceaaeed6b82c1638fab32`).

| Condition | Discovery run | Alignment result | MCP calls |
| --- | ---: | --- | ---: |
| Before / alignment off | `980190983` | `disabled` | 0 |
| MCP wiring / retrieval-only | `980190984` | `completed` (`lexical-mcp-baseline-v1`) | 23 |

Both runs completed. The target was not reset between runs; exploration level 2 was used with mutations disabled.

## Results

| Measure | Alignment off | MCP enabled | Difference |
| --- | ---: | ---: | ---: |
| Entities discovered | 7 | 7 | 0 |
| Operations discovered | 16 | 16 | 0 |
| Transitions discovered | 9 | 9 | 0 |
| Entity F1 | 1.0000 | 1.0000 | 0.0000 |
| Operation F1 | 0.9677 | 0.9677 | 0.0000 |
| Transition F1 | 1.0000 | 1.0000 | 0.0000 |
| Parameter precision / recall | 0.0789 / 0.2500 | 0.0789 / 0.2500 | 0 / 0 |
| Semantic alignment proposals | 0 | 23 | +23 |
| Structurally valid proposals | 0 | 23 | +23 |

The entities, operations, and transitions arrays were identical between these two runs. The MCP treatment added 23 validated alignment records to the operational model. All 23 records require semantic review; structural validation does not establish that a mapping is correct.

The benchmark ground truth is version `2026-08-26` and contains no `semantic_alignments`. Accordingly, the evaluator marked semantic alignment quality as **not evaluated** for both runs. These data show that the MCP integration ran and enriched the model, but do not show improved semantic accuracy or improved API discovery quality.

## Reproduction

Run from the harness repository with the Compose stack and `phd-pilot-base` available. Each command below creates a new run; keep the resulting IDs for the comparison.

```sh
SASI_ALIGNMENT_MODE=off docker compose up -d --force-recreate agent-worker
docker compose exec -T platform bin/rails runner 't=TargetSystem.find_by!(slug:"host-docker-internal"); r=t.discovery_runs.create!(exploration_level:2); KafkaProducer.request_discovery!(r); puts r.id'

SASI_ALIGNMENT_MODE=mcp docker compose up -d --force-recreate agent-worker
docker compose exec -T platform bin/rails runner 't=TargetSystem.find_by!(slug:"host-docker-internal"); r=t.discovery_runs.create!(exploration_level:2); KafkaProducer.request_discovery!(r); puts r.id'

docker compose exec -T -e SLUG=host-docker-internal -e RUN_IDS=<baseline-id>,<mcp-id> platform bin/rails harness:compare_runs
```

Observed comparison command for the recorded runs:

```sh
docker compose exec -T -e SLUG=host-docker-internal -e RUN_IDS=980190983,980190984 platform bin/rails harness:compare_runs
```

## Limits

- This is one sequential run per condition, not a replicated or randomized experiment. It is exploratory evidence only; repeat across seeds and run order before drawing causal conclusions.
- The target's data was not reset between runs. Although mutations were disabled, repeated browsing can still introduce environmental variation.
- The current harness evaluator has no semantic alignment ground truth for this target, so alignment precision, recall, and F1 cannot be calculated.
- These run IDs predate the CMOM-RS lexical full-coverage implementation now in the worker; use new run IDs when measuring that treatment.
- MCP tool calls succeeded and the run completed, but the sidecar logs emitted `ClosedResourceError` from its standalone SSE writer during session cleanup. This did not cause a run fallback; cleanup logging should be investigated before longer experiments.

## Follow-up with lexical CMOM-RS selection

After applying the paper's weighted-label preprocessing and lexical full-coverage 1:n selection, the worker ran a new treatment on the same target:

| Condition | Discovery run | Engine | MCP calls | Proposal validation |
| --- | ---: | --- | ---: | ---: |
| Reference | `980190983` | `off` | 0 | n/a |
| CMOM-RS lexical selection via MCP | `980190986` | `cmomgen-lexical-rs-mcp-v1` | 23 | 23/23 structurally valid |

The treatment emitted 23 source records: 19 `unresolved`, 2 single-target `equivalent`, and 2 multi-target `composed_from`. The two composite sets were `member.list` → `person.member AND resource.list` and `class_session.list` → `resource.list AND session.class`. Their scores are selection scores from label weights, not semantic correctness probabilities.

Entities (7), operations (16), and transitions (9) were identical between runs `980190983` and `980190986`. Evaluator metrics were unchanged: entity F1 1.0000, operation F1 0.9677, transition F1 1.0000, parameter precision 0.0789 and recall 0.2500. The semantic alignment evaluator still reports `evaluated: false`, because the target ground truth has no reference alignments.

This execution exercised weighted labels, CMOM-RS lexical full coverage, unresolved handling, 1:n expressions, evidence validation, and MCP transport. The current synthetic fixture has no namespace-tagged target candidates or reference examples, so the pattern-retrieval tool was not called; `SASI_COMPOSER_MODEL` was also empty, so no ICL request was made. The next experiment using pattern-guided composition needs a versioned, human-reviewed reference-example corpus and a fixed composer model. The sidecar still logs `ClosedResourceError` from its SSE writer after the MCP session closes, although all 23 tool calls succeeded and the run completed without fallback.

## Follow-up expanding vocabulary coverage

Corpus v2 adds provisional domain concepts and API actions derived from `phd-pilot-base` model and route names. Its SHA-256 is `ebf884e4aae4f713b07554eb7274d615c479b164dd1c666c78058f807cb18c37`. Corpus v1 is preserved at `research/fixtures/alignment-corpus-synthetic-v1.json` (SHA-256 `bbcbca0e247ce093109bfc4fa49dc02cb3262aba897ceaaeed6b82c1638fab32`).

| Condition | Discovery run | Corpus | Result |
| --- | ---: | --- | --- |
| Reference, alignment off | `980190983` | n/a | completed |
| CMOM-RS lexical selection via MCP | `980190987` | `sasi-pilot-phd-pilot-base-2026-12-16-v2` | completed; 23/23 proposals structurally valid |

The 19 concepts that had been unresolved with corpus v1 received candidate sets with v2. The treatment produced 6 single-target `equivalent` and 17 multi-target `composed_from` proposals. The latter include all 16 operations represented as a resource concept combined with an action concept, and `MembershipPlan` represented as `membership.record AND plan.definition`.

The API discovery arrays and evaluator metrics remained unchanged against run `980190983`: entities 7/7, operations 16/16, transitions 9/9; entity F1 1.0000, operation F1 0.9677, transition F1 1.0000. Semantic alignment quality remains unevaluated because no alignment references exist in ground truth. Structural validity means the proposal has valid shape and evidence references; it does not confirm the meaning of the correspondence.

The v2 vocabulary is intentionally provisional and was derived from the same target application's models and routes. Its coverage demonstrates that the lexical selector can construct candidate sets for these names; it is not an independent semantic benchmark and must not be reported as 23 correct mappings. The run made 49 MCP tool calls: 23 candidate-selection calls and 26 pattern-retrieval calls. No reference examples matched and `SASI_COMPOSER_MODEL` was empty, so ICL composition did not run.
