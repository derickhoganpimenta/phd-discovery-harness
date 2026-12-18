---
title: "Semantic Context for Autonomous API Generation: A CMOMgen-Inspired Demonstration through MCP"
subtitle: "A Descriptive Technical Case Study on an Authorized Web System"
author: "Derick Hogan Pimenta"
affiliation: "Instituto Superior Técnico, Universidade de Lisboa, Portugal"
lang: en-US
---

*Instituto Superior Técnico, Universidade de Lisboa, Portugal*

Autonomous agents that inspect authorized Web applications can generate API contracts and browser-backed operations, but observed fields and actions may lack reusable domain semantics. This paper presents a descriptive technical demonstration that connects selected concepts from CMOMgen, a method for complex multi-ontology matching, to an API-generation harness through the Model Context Protocol (MCP). The adaptation exposes an independent W3C Organization Ontology (ORG) vocabulary through a read-only MCP sidecar and supplies retrieved semantic context to the agent's inference step. In one completed run against the synthetic `phd-pilot-base` application, the harness issued 28 MCP retrieval calls for 23 source concepts and recorded 23 proposals: 21 unresolved cases and two lexical candidates, both pending human review. The run generated eight browser-backed API operations and passed limited structural and read-only functional checks. These observations support the feasibility of the integration boundary and the traceability of its outputs in this case. They do not establish semantic correctness, causal benefit, or generalization. The original CMOMgen repository was not reproduced, in-context-learning composition was not exercised, and semantic adjudication remains pending. The paper reports the setup, artifacts, observations, and limits without a before-and-after comparison.

### CCS CONCEPTS

Computing methodologies → Artificial intelligence; Software and its engineering → Software architectures; Information systems → Web applications.

**Additional Keywords and Phrases:** autonomous agents, API generation, ontology alignment, Model Context Protocol, semantic context retrieval, reproducibility.


## INTRODUCTION

Web applications often expose useful data and workflows through user interfaces without providing a suitable machine-readable API. An autonomous agent can inspect an authorized application, record observable interactions, infer a model of entities and operations, and synthesize an API contract backed by browser automation. A remaining challenge is semantic interpretation: names and values observed in a user interface do not necessarily identify domain concepts in a reusable, explicit way.

This work examines whether semantic resources can be made available within such an agent workflow using a standardized tool interface. It connects two distinct ideas. CMOMgen addresses complex multi-ontology matching by retrieving candidate ontology classes and examples, then using in-context learning (ICL) to generate complex OWL expressions [1]. MCP provides a protocol through which an AI application can discover and invoke tools and resources [2]. In this demonstration, an MCP sidecar makes an external ontology vocabulary available during API inference.

The study is deliberately descriptive. It documents the integration, its observable behavior, and the evidence produced by a single run. It does not compare the treatment with a system lacking semantic context, and it does not estimate a causal effect. The implementation applies selected CMOMgen/CMOM-RS concepts to Web/API concepts; it is neither a reproduction of the upstream CMOMgen pipeline nor an evaluation of the full method.

The contributions are: (1) a concrete architecture for semantic-context retrieval through MCP during autonomous API generation; (2) a versioned demonstration record with sanitized logs and generated artifacts; and (3) a bounded account of capabilities and limitations supported by this run. The code, protocol, target, and evidence are linked to the public repository branch [codex/sasi-mcp-development](https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development).

## BACKGROUND AND RELATED WORK

### Complex multi-ontology matching

Ontology matching identifies relations between entities in separate ontologies. CMOMgen addresses complex multi-ontology matching in which one source class may correspond to a logical expression assembled from classes and properties drawn from two or more target ontologies. Its published pipeline combines candidate retrieval, reference-mapping example selection, and ICL generation of OWL expressions, and was evaluated on biomedical tasks [1].

The present work transfers only selected methodological ideas: weighted lexical preprocessing, full-coverage selection of lexical candidate sets, retrieval of patterns, and the optional role of examples in guiding composition. The source concepts in this demonstration are entities and operations inferred from a Web application, not classes from a source OWL ontology. The target vocabulary is ORG, and the harness's current implementation does not run the original CMOMgen code, its OWL generation pipeline, or its evaluation procedure. Consequently, outputs are candidate proposals rather than validated ontology mappings.

### Model Context Protocol

MCP specifies a client-server protocol for AI applications to connect with external tools and context sources. Its protocol-level interoperability is distinct from the semantic meaning of the data returned by a tool [2]. In this system, MCP is the retrieval interface; ORG provides the domain vocabulary; and CMOMgen-inspired candidate selection supplies the adaptation logic. These components have complementary roles and should not be conflated.

MCP integration also introduces operational and security considerations. The MCP literature discusses server lifecycle, security, and privacy risks [3]. The demonstration therefore uses a read-only sidecar, keeps target authorization in the worker, and sanitizes exported logs and artifacts.

### Agent engineering

Engineering guidance for foundation-model applications emphasizes evaluation, context retrieval, tool use, failure handling, and security as parts of a system rather than properties guaranteed by the model alone [4]. Iusztin and Labonne similarly describe modular data and model pipelines, evaluation, and production-oriented practices for LLM systems [5]. These works inform the separation of the browser worker, semantic retrieval service, inference step, generated API, and evidence record. They do not provide empirical validation of this particular integration.

## SYSTEM ARCHITECTURE AND ADAPTATION

The `phd-discovery-harness` architecture follows this path: an authorized target is explored using Playwright and application adapters; observations are persisted as evidence; the worker builds a seed operational model; semantic concepts are submitted to the alignment engine; the engine retrieves context from an MCP sidecar; and the inference stage produces an operational model from which OpenAPI and a browser-backed runtime are synthesized.

The semantic sidecar is a separate service. The worker retains responsibility for browser access, credentials, authorization, and the target boundary. The sidecar exposes read-oriented retrieval over a mounted vocabulary corpus. The main implementation points are the [semantic alignment engine](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/services/agent/agent/semantic_alignment/engine.py), [MCP server](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/services/agent/agent/semantic_alignment/mcp_server.py), [candidate selection module](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/services/agent/agent/semantic_alignment/cmomgen_selection.py), and [inference model builder](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/services/agent/agent/inference/model_builder.py).

The demonstration corpus consists of ten terms from W3C ORG, an independent vocabulary source selected for the case. It was mounted read-only, versioned as 1.0.0, and recorded with SHA-256 `7e5a42338b19c2433ed1369dfbcdc7419a542639635cc08b6e064eefde3b1305`. Independence here means the vocabulary source was not derived from the target application's routes, models, interface, or documentation. It does not imply that any lexical candidate is semantically correct. No ICL examples were supplied during the run.

The study design, source extracts, and corpus provenance are in the repository's [demonstration study directory](https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1). The [study protocol](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/docs/research/cmomgen-demonstration-study.md) specifies scope and interpretation; the [original CMOMgen preflight](https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development/research/reproduction/cmomgen-original) separately documents why the upstream repository was inspected but not reproduced.

## DEMONSTRATION METHOD

### Design and target

We conducted a descriptive technical case study on [`phd-pilot-base`](https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development/bases/phd-pilot-base), a synthetic application included in the repository. The target was run in an isolated Docker Compose project with a dedicated HTTP port and database port. A deterministic reset record captured the target snapshot and initial-state fingerprints. The demonstration was exploratory and purposively selected to exercise the harness; it is not a statistically representative sample of Web systems.

The valid run is `20261218-run09` (Discovery Run `980190992`), executed on 18 December 2026. The target repository snapshot was recorded as commit `7ee389d3ec8eb372c585cc9d30683c27312346d2` with tree `473983dc68599eb7b950db6d5e55c209347b0643`. The target Compose configuration was recorded by SHA-256. The run manifest records that the harness working tree was dirty at execution time and provides a SHA-256 digest for the relevant dirty diff and for the critical code, configuration, corpus, and reset files. The current public branch provides those source files and the complete sanitized run package; the run should not be described as having executed from a clean Git commit.

### Configuration and procedure

The worker used OpenAI `gpt-4o-mini` at temperature 0; no model seed was configured. Semantic context mode was `mcp`, while the separate alignment mode was `off`. The MCP protocol revision was `2025-11-25`; the Python worker used Python 3.12, MCP SDK 1.30.0, and Playwright 1.66.0. Target mutations were disabled. The run lasted approximately 30 seconds and used the ORG training split. The API key value was not recorded.

The worker submitted the concepts in its inferred operational model to the semantic retrieval engine, supplied the returned context to inference, and generated the operational model, OpenAPI document, and runtime manifest. The process recorded the reset, configuration, model and corpus metadata, output hashes, sanitized MCP transport logs, semantic proposals, generated API artifact, and functional checks. The run manifest and provenance record are available as [manifest.json](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/manifest.json) and [manifest-provenance.json](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/manifest-provenance.json).

The study does not use before-and-after comparisons, a control arm, or causal analysis. No independent semantic ground truth was constructed for the run, and no human semantic adjudication was completed. Run attempts `run05`–`run08` were retained as preparation history but excluded from the valid treatment result because they failed or did not receive the intended MCP context.

## RESULTS

### Semantic retrieval and proposals

The worker recorded four observations and applied MCP-returned semantic context during inference. The retrieval engine logged 28 MCP calls. It processed 23 source concepts: seven entities and sixteen operations. It produced 23 proposal records: 21 were marked `unresolved`, and two were lexical candidates (`Member` → `org:hasMember`; `Membership` → `org:Membership`). Both lexical candidates were marked as requiring semantic review. The recorded score of 0.94 is the lexical selector's score, not a probability of correctness or a human approval.

The run did not use ICL: no retrieval examples were used, and no composer model was configured. It therefore provides no evidence about pattern-guided composition benefits. The [sanitized proposal artifact](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-proposals.sanitized.json) and blank [semantic-review worksheet](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/semantic-review-worksheet.csv) preserve the outputs and pending status.

### Generated API and validation

The run generated eight browser-backed API operations covering list and detail access for four resources. The OpenAPI 3.1 artifact contained nine paths and nine operations, including session authentication. Local structural checks passed for the document's basic fields and operations; a formal OpenAPI schema validator was not installed.

The functional checks were read-only with respect to target data. `GET /docs`, `GET /openapi.json`, and `POST /v1/session` returned HTTP 200. An authenticated `GET /v1/members` also returned HTTP 200 and all ten seed records. No mutating request was made. The test did not exercise the other seven generated operations or a full set of application workflows. Sanitized records are provided in [api-validation.sanitized.json](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/api-validation.sanitized.json) and [generated-api.sanitized.json](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/generated-api.sanitized.json).

### Empirical evidence and supported benefits

Three capabilities are directly supported in this case. First, the worker-to-sidecar MCP retrieval path operated and the returned context was recorded as applied during inference. Second, the proposals are traceable to corpus identifiers, retrieval outputs, selection methods, and observation references; cases without coverage remain explicitly unresolved. Third, the same run links semantic-context metadata to the generated operational model, OpenAPI artifact, and runtime manifest. The [sanitized MCP transport log](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/mcp-transport.sanitized.log) and [observation evidence index](https://github.com/derickhoganpimenta/phd-discovery-harness/blob/codex/sasi-mcp-development/research/studies/sasi-cmomgen-demonstration-v1/runs/20261218-run09/evidence/observation-evidence-index.sanitized.json) support these observations.

These are integration and traceability benefits in the demonstrated configuration. Because the study has no counterfactual, they do not show that semantic context improved precision, recall, completeness, API quality, or task success compared with a system without semantic context.

## DISCUSSION

The demonstration shows that an existing API-generation workflow can expose an independent vocabulary through a dedicated MCP service and pass the retrieved context into an agent's inference step. This architecture allows the semantic source and the target-system browser worker to remain separate components. It also makes retrieval observable through tool-call logs and run-level provenance.

The output distribution is as important as the successful integration. Most source concepts remained unresolved, and the two lexical candidates have not been adjudicated. This is an explicit boundary of the evidence: the implementation can preserve candidate provenance and uncertainty, but lexical overlap alone cannot validate semantic equivalence. The case therefore supports claims about connecting components and recording outputs, not about the correctness or usefulness of particular mappings.

The distinction between the method and the transport should also be preserved. CMOMgen contributes the methodological inspiration for candidate retrieval and example-guided composition; MCP provides the interface for exposing retrieval capabilities to the agent. MCP does not itself perform ontology alignment, and a working MCP call is not evidence of semantic validity.

## LIMITATIONS AND FUTURE WORK

This is a single run on one synthetic target, selected purposively. The result is descriptive and does not support statistical generalization. The run used no model seed and its execution-time harness tree was marked dirty, although the manifest records hashes for critical files and a digest of the dirty diff. Future reruns should use a clean, tagged source snapshot and verify the recorded hashes before execution.

There is no independent ground truth or completed human semantic review. The 23 proposals, including the two lexical candidates, must not be treated as correct mappings. ICL was disabled, so the core example-guided composition stage of CMOMgen was not exercised. The independent corpus contained ten ORG terms, limiting coverage. API validation exercised documentation, schema delivery, authentication, and a single read-only list operation rather than all eight generated operations. The OpenAPI checks were structural, not a formal schema validation. A sidecar SSE writer also emitted a `ClosedResourceError` during normal session shutdown after the final session delete; the run completed, but this operational warning should be monitored.

The next steps are to (1) obtain independent expert review of all proposals, including evidence and unresolved judgments; (2) review public Schema.org-to-ORG candidate examples before enabling ICL; (3) test all generated operations and representative authorized workflows; and (4) repeat the demonstration from a clean, hash-verified snapshot to characterize operational repeatability. These steps would improve evidence quality but do not retroactively change this run's findings. Any later controlled comparison would constitute a separate study and is outside the scope of this paper.

## CONCLUSION

This paper documented a CMOMgen-inspired semantic retrieval adaptation in an autonomous API-generation harness, with ontology context exposed through MCP. In a single authorized demonstration, the MCP retrieval path operated, produced traceable proposals, and supplied context to inference before API synthesis. The run also generated a browser-backed API and passed limited structural and read-only functional checks.

The evidence does not establish semantic correctness, the benefit of ICL, causal improvement, or generalization. Twenty-one concepts remained unresolved, the two lexical candidates await human review, and most generated operations were not functionally exercised. The principal contribution of this case is a documented and auditable integration example with clearly bounded claims, not a reproduction of the full CMOMgen method or a comparative performance result.

## REFERENCES

[1] Marta Contreiras Silva, Daniel Faria, and Catia Pesquita. 2026. CMOMgen: Complex multi-ontology alignment via pattern-guided in-context learning. *Journal of Web Semantics* 90 (2026), Article 100884. https://doi.org/10.1016/j.websem.2026.100884.

[2] Model Context Protocol. 2025. *Model Context Protocol Specification*, revision 2025-11-25. https://modelcontextprotocol.io/specification/2025-11-25.

[3] Xinyi Hou, Yanjie Zhao, Shenao Wang, and Haoyu Wang. 2026. Model Context Protocol (MCP): Landscape, Security Threats, and Future Research Directions. *ACM Transactions on Software Engineering and Methodology* 35, 10 (2026), Article 302, 37 pages. https://doi.org/10.1145/3796519.

[4] Chip Huyen. 2024. *AI Engineering: Building Applications with Foundation Models*. O'Reilly Media. https://www.oreilly.com/library/view/ai-engineering/9781098166298/.

[5] Paul Iusztin and Maxime Labonne. 2024. *LLM Engineer's Handbook: Master the Art of Engineering Large Language Models from Concept to Production*. Packt Publishing. https://www.packtpub.com/en-gb/product/llm-engineers-handbook-9781836200062.

[6] Dave Reynolds. 2014. *The Organization Ontology*. W3C Recommendation, 16 January 2014. https://www.w3.org/TR/vocab-org/.

[7] Derick Hogan Pimenta. 2026. *phd-discovery-harness: CMOMgen-Inspired Semantic Context and MCP Demonstration*. Source code and sanitized study artifacts, branch `codex/sasi-mcp-development`, commit `c759b02`. https://github.com/derickhoganpimenta/phd-discovery-harness/tree/codex/sasi-mcp-development.
