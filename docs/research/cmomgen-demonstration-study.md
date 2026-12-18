# Demonstration Study: Applying CMOMgen Concepts in SASI

**Thesis:** *Autonomous API Generation from Authorized Web Systems Using AI-Driven Agents* — PhD in Computer Science and Engineering, Instituto Superior Técnico.

## 1. Objective and scope of claims

This report documents the adapted application of CMOMgen/CMOM-RS methodological concepts to the autonomous API generation workflow in `phd-discovery-harness`, with semantic context provided through MCP. The concepts were operationalized for entities and operations observed in Web/API systems. This implementation is not a full reproduction of the upstream repository and does not incorporate original CMOMgen code.

This is a **descriptive demonstration case**. It does not compare before and after, perform causal ablation, or test superiority against a condition without an ontology. The report presents what was connected to the system, how the workflow operates, and which benefits are supported by the observed artifacts. It does not attribute causal improvements to the ontology that this design does not measure.

## 2. Guiding questions

1. How are an independent semantic vocabulary, candidate selection, pattern retrieval, and example-guided composition applied to the target's operational model?
2. How does MCP make this context retrievable and auditable within the agent workflow?
3. Which project capabilities does the application demonstrate, and which limitations or costs are visible in the runs and artifacts?

## 3. Target, corpus, and reference

- Use `phd-pilot-base` as the demonstration case, in an authorized environment with an initial state recorded through reset.
- Create a domain corpus independent of the target's routes, models, fields, UI, and documentation. Each source must have a citation, license, version/date, and hash. The schema is in `research/studies/sasi-cmomgen-demonstration-v1/domain-corpus.schema.json`.
- The investigator approved the W3C Organization Ontology (ORG) as the vocabulary source on 2026-12-18. The extract, upstream commit, blob, and provenance are in `research/studies/sasi-cmomgen-demonstration-v1/sources/`. The ten labels are terms published in the ontology; they are lexical candidates, not approved semantic alignments.
- The investigator approved the ORG source and terms. The upstream commit and blob are recorded in `sources/README.md`; verify the local SHA-256 of the extract and final JSON before each run. The curated extract hash does not replace the upstream blob identifier.
- The initial training corpus covers vocabulary only. Schema.org↔ORG examples are in a separate review file. Schema.org v30.1 (CC BY-SA 3.0) and ORG (PDDL 1.0) are cited and pinned; crosswalks remain outside ICL context until explicitly approved semantically. Do not create artificial 1:n compositions or write examples from the target ground truth.
- Keep the retrieval corpus separate from the reference set used for review. The agent receives only vocabulary and examples approved for the demonstration; the review reference is not mounted in the worker or MCP.
- Select workflows **intentionally** to cover different concept and expression types (for example, entity, action, state, relation, transition, and 1:n composition). This selection demonstrates capabilities; it is not a statistical sample of the application universe.
- Conduct human semantic review of proposals and functional API review against authorized target behavior. Record disagreements and `unresolved` cases; do not treat structural validation as proof of semantic correctness.

The catalog and reference labels have distinct roles. The independent catalog supplies concepts and patterns to the method; the review reference helps experts judge proposals and remains outside the inference path.

## 4. Demonstration protocol

1. Pin harness and target commits, image digests, model and parameters, corpus version/hash, MCP configuration, seed when supported, and browser configuration.
2. Create an isolated experimental Compose project with `scripts/research/reset_sasi_demo_target.sh`; the target already active on ports 3000/5432 is not restarted and does not share the run database. The fingerprint removes timestamps and `User.password_digest` (non-deterministic BCrypt salt), while retaining counts and hashes of the remaining seed attributes.
3. Run discovery with `SASI_SEMANTIC_CONTEXT_MODE=mcp`, the independent corpus mounted read-only, and, when ICL composition is part of the demonstration, the composition model and parameters recorded. The text condition may be used only for internal debugging/parity; it will not be treated as a comparison arm in the report.
4. For each run, save the OperationalModel, alignment proposals, candidate/example IDs, evidence references, hashes and sanitized tool-call logs, OpenAPI/runtime manifest, and validation results.
5. Have an expert review proposals, classifying the relation and evidence as acceptable, incorrect, incomplete, or `unresolved`. Document representative cases and disagreements without hiding negative results.
6. Validate the generated API using OpenAPI contract checks and authorized functional workflows. Report validation results as observed properties of the demonstration, without claiming they are better than an API without an ontology.

Planned local configuration for the demonstration run:

```dotenv
SASI_SEMANTIC_CONTEXT_MODE=mcp
SASI_ALIGNMENT_MODE=off
SASI_ALIGNMENT_CORPUS_FILE=./research/studies/sasi-cmomgen-demonstration-v1/corpus-train.json
SASI_COMPOSER_MODEL=
```

The sidecar and worker can be started with `docker compose --profile sasi up --build -d agent-worker semantic-mcp`. Starting services does not create a run; a subsequent discovery request may call the configured model and incur costs. This workflow still requires the demonstration corpus and validation gates before use.

Power analysis and condition randomization are unnecessary for this descriptive objective. The number and choice of workflows must be justified by capability coverage and practical limits, without calling them a representative sample. Repeated runs may be used to check operational reproducibility; they will not be used for before/after comparison.

## 5. Benefits to demonstrate and corresponding evidence

| Potential benefit | Acceptable case evidence | Claim limitation |
|---|---|---|
| Express complex alignments | Reviewed 1:n composition example, expression tree, and IDs of retrieved concepts | Demonstrates expressiveness in the selected case; does not prove an average precision improvement |
| Make decisions traceable | Proposed relation linked to evidence IDs, corpus version/hash, MCP calls, and review rationale | Demonstrates pipeline traceability; does not guarantee every proposal is correct |
| Reuse domain knowledge | Versioned/licensed external corpus retrieved through the MCP sidecar | Demonstrates architectural separation and possible reuse; generalization requires additional cases |
| Integrate semantic context into generation | Context hash, inference record, and run-generated artifacts | Demonstrates that the path was invoked; without a counterfactual condition, its effect is not quantified |
| Validate generated APIs | OpenAPI and authorized workflow results | Demonstrates validity/performance observed for this target and configuration |

Use wording such as “the system enabled representation,” “the run recorded,” and “the review identified.” Avoid “improved,” “increased,” or “reduced” when the phrase implies an unobserved counterfactual.

## 6. Provenance, privacy, and reporting

Each demonstration must have an ID and manifest containing code, target, configuration, model, corpus, seed, tool calls, output hashes, human review, API validation, and failures. Sanitize logs and screenshots; remove credentials, cookies, personal data, and sensitive payloads.

The numbers and evidence from the 2026-12-16 pilot remain historical. They may contextualize the motivation and explain limitations, but must not be used as a “before” measurement for an “after” measurement.

Proposed editorial structure for a report of up to 10 pages: introduction and problem; CMOMgen and MCP background; architecture and adaptation; demonstration case protocol; results and evidence; observed benefits; limitations and threats to validity; conclusion. Check pagination and formatting against the selected publication template.

## 7. Execution status and next steps

Demonstration run `20261218-run09` completed on 2026-12-18. The effective MCP configuration was verified inside the worker before execution. The result, manifest, lexical proposals, and functional checks are in [cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md](results/cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md) and the versioned directory `research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/`.

Failed/configuration attempts `run05`–`run08` were preserved; they are not treatment results. The valid run recorded 23 proposals, of which 21 were `unresolved` and two were lexical candidates without semantic review. None was declared a correct alignment. ICL was not used.

Next steps:

1. Conduct human semantic review of the 23 proposals, particularly the two lexical candidates, and save decisions/evidence.
2. Review the three candidate crosswalks in `sources/schema-org-icl-examples-review.json`; only accepted examples may enter ICL training.
3. Expand functional validation of the eight generated operations and authorized workflows; the current run exercised only docs/OpenAPI, authentication, and one read-only GET operation.
4. Repeat with reset and fixed configuration to characterize operational reproducibility; do not turn repetition into a before/after comparison.

The earlier factorial design is preserved as historical material in `docs/research/controlled-evaluation-plan.md` and `research/experiments/sasi-controlled-v1/`; it does not govern this study.
