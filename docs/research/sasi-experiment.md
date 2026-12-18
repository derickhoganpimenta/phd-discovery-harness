# SASI experimental proposal: CMOMgen × MCP (superseded version)

> **Archived prior design.** This document records a previous experimental proposal and does not define the current empirical protocol. The current study is a descriptive demonstration of applying adapted CMOMgen/CMOM-RS concepts through MCP, without before/after comparisons or causal claims. See the [demonstration study plan](cmomgen-demonstration-study.md) and [results report](results/cmomgen-mcp-demonstration-phd-pilot-base-2026-12-18.md). The earlier controlled evaluation proposal is summarized in [controlled-evaluation-plan.md](controlled-evaluation-plan.md); historical results from 2026-12-16 remain preserved.

The former comparative sections are historical. Their research questions, hypotheses, `off`/`mcp` arms, run comparisons, and effect claims are **not the current protocol**.

**Thesis:** *Autonomous API Generation from Authorized Web Systems Using AI-Driven Agents* — PhD in Computer Science and Engineering, Instituto Superior Técnico.

The current demonstration documents an adapted semantic alignment layer inspired by CMOMgen and exposed to the agent through Model Context Protocol (MCP), within API generation from an expressly authorized Web system. It does not propose a before/after comparison or assume unobserved results. The work concerns the existing artifact, not offensive security evaluation or reverse engineering of private APIs. Exploration remains limited to the authorized URL, owner-provided credentials, `allowed_host` policies, and temporary mutations subject to `allow_temp_record_probing`.

The earlier design considered CMOMgen/CMOM-RS methods: candidate class-set selection, pattern retrieval, and example-guided composition. The adaptation applies these concepts to API entities and operations and exposes retrieval through MCP. The upstream implementation operates on biomedical OWL ontologies and does not consume OperationalModel/OpenAPI; the harness keeps an adapted implementation without incorporating upstream code. Publication, corpus, and configuration versions should be recorded per run.

The observed harness workflow is:

```text
Authorized Web target
  -> Playwright + UI adapters + network capture
  -> Observations v2/evidence
  -> OperationalModel seed for semantic queries
  -> CMOMgen-inspired selection/retrieval via MCP (optional)
  -> infer_model (scripted | heuristic | llm | agent) with retrieved context
  -> OperationalModel JSON
  -> OpenAPI 3.1 + runtime manifest
  -> FastAPI browser-backed gateway
  -> executable API, logs, and Rails evaluation
```

The current implementation retains the existing path as the default. The demonstration path uses `SASI_SEMANTIC_CONTEXT_MODE=mcp` and the `sasi` profile; `off` remains the default. Proposals are supplied to inference as hypotheses, not ground truth. A semantic-context retrieval failure blocks the treatment rather than being treated as a successful application. The current case documents the workflow and generated artifacts without comparing against a condition without an ontology.

The prior proposal's research questions, hypotheses, target blocks, ground-truth protocol, factorial conditions, ICL arms, reset/randomization plan, metrics, validity risks, and incremental implementation plan are superseded and are not reproduced here as active requirements. Their historical version remains available in the Git history. Do not use the former proposed `off` versus `mcp` comparison or the 2026-12-16 pilot as confirmatory evidence.

The current study uses `phd-pilot-base` as a descriptive demonstration. Its independent vocabulary source is the W3C Organization Ontology (ORG). The ten published ORG labels are lexical candidates, not approved semantic correspondences. The valid run `20261218-run09` recorded 23 proposals: 21 `unresolved` and two lexical candidates pending human review. ICL was not used. The report and run evidence are linked from [cmomgen-demonstration-study.md](cmomgen-demonstration-study.md).

## References

- Silva, M. C.; Faria, D.; Pesquita, C. (2026). *CMOMgen: Complex Multi-Ontology Alignment via Pattern-Guided In-Context Learning*. Journal of Web Semantics, 100884. [Upstream repository](https://github.com/liseda-lab/CMOMgen).
- Huyen, C. *AI Engineering: Building Applications with Foundation Models*. O'Reilly, 2025; relevant to context, tools, observability, and agent evaluation.
- Iusztin, P.; Labonne, M. Work on context engineering and agents; exact selected bibliographic references should be fixed in any preregistered protocol rather than attributed an unverified formulation.
- Model Context Protocol. Freeze the specification and version in the replication manifest.
