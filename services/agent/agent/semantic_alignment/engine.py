"""CMOM-inspired mapping composer using MCP-retrieved context."""

from __future__ import annotations

import json
import hashlib
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from agent.semantic_alignment.contract import ALIGNMENT_SCHEMA_VERSION, validate_alignment_set
from agent.semantic_alignment.cmomgen_selection import tokenize
from agent.semantic_alignment.mcp_server import (
    load_corpus,
    retrieve_candidates_from_corpus,
    retrieve_reference_patterns_from_corpus,
)

logger = logging.getLogger(__name__)


async def _open_mcp_session():
    """Yield an initialized MCP session for one discovery run."""
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
    except ImportError as exc:
        raise RuntimeError("Install services/agent/requirements-mcp.txt for MCP runs") from exc

    endpoint = os.environ.get("SASI_MCP_URL", "http://semantic-mcp:8000/mcp")
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def session_context():
        async with streamablehttp_client(endpoint) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session

    return session_context()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def _call_tool(
    session, tool: str, arguments: dict[str, Any], *, discovery_run_id: int | None = None
) -> dict[str, Any]:
    started = time.monotonic()
    response = await session.call_tool(tool, arguments)
    if response.structuredContent:
        result = dict(response.structuredContent)
    else:
        result = None
        for item in response.content:
            if getattr(item, "type", None) == "text":
                parsed = json.loads(item.text)
                if isinstance(parsed, dict):
                    result = parsed
                    break
        if result is None:
            raise ValueError(f"MCP tool {tool} returned no JSON object")
    logger.info(
        "SASI MCP tool completed",
        extra={
            "event": "sasi_tool_call",
            "discovery_run_id": discovery_run_id,
            "tool_name": tool,
            "args_sha256": _sha256_json(arguments),
            "result_sha256": _sha256_json(result),
            "duration_ms": round((time.monotonic() - started) * 1000, 3),
            "status": "completed",
        },
    )
    return result


def _call_local_tool(
    tool: str, arguments: dict[str, Any], corpus: dict, *, discovery_run_id: int | None = None
) -> dict[str, Any]:
    started = time.monotonic()
    if tool == "retrieve_candidates":
        result = retrieve_candidates_from_corpus(corpus, arguments["query"], arguments.get("limit", 10))
    elif tool == "retrieve_reference_patterns":
        result = retrieve_reference_patterns_from_corpus(
            corpus, arguments["namespace_pattern"], arguments.get("limit", 10)
        )
    else:
        raise ValueError(f"Unsupported local semantic retrieval tool: {tool}")
    logger.info(
        "SASI text-context retrieval completed",
        extra={
            "event": "sasi_tool_call",
            "discovery_run_id": discovery_run_id,
            "tool_name": tool,
            "args_sha256": _sha256_json(arguments),
            "result_sha256": _sha256_json(result),
            "duration_ms": round((time.monotonic() - started) * 1000, 3),
            "status": "completed",
            "delivery_channel": "prompt_text",
        },
    )
    return result


def _compose_from_reference_examples(
    source: dict[str, str], class_set: dict[str, Any], examples: list[dict[str, Any]], model_name: str
) -> tuple[dict[str, Any], str, int] | None:
    """Apply pattern-guided ICL when examples and a composer model are configured."""
    if not examples or not model_name:
        return None
    from litellm import completion

    allowed_ids = [item["id"] for item in class_set["candidates"]]
    prompt = {
        "source": source,
        "selected_target_classes": class_set["candidates"],
        "reference_examples": examples,
        "required_output": {
            "target_expression": {"operator": "and|or", "terms": ["allowed target ids"]}
        },
    }
    seed = int(os.environ.get("SASI_SEED", "42"))
    prompt_json = json.dumps(prompt, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    prompt_sha256 = hashlib.sha256(prompt_json.encode("utf-8")).hexdigest()
    response = completion(
        model=model_name,
        temperature=0,
        seed=seed,
        messages=[
            {
                "role": "system",
                "content": (
                    "Compose a target expression for the source concept using the selected target classes. "
                    "Use the reference examples only to infer expression structure. Return one JSON object and "
                    "use target IDs only from the selected_target_classes list."
                ),
            },
            {"role": "user", "content": prompt_json},
        ],
    )
    content = response.choices[0].message.content or ""
    result = json.loads(content.strip().removeprefix("```json").removesuffix("```").strip())
    expression = result.get("target_expression")
    if not isinstance(expression, dict):
        raise ValueError("ICL composition returned no target_expression")
    _validate_selected_expression(expression, set(allowed_ids))
    return expression, prompt_sha256, seed


def _validate_selected_expression(expression: dict[str, Any], allowed_ids: set[str]) -> None:
    operator = expression.get("operator")
    terms = expression.get("terms")
    if operator not in {"and", "or"} or not isinstance(terms, list) or not terms:
        raise ValueError("ICL composition returned an invalid boolean expression")
    for term in terms:
        if isinstance(term, str):
            if term not in allowed_ids:
                raise ValueError("ICL composition used a target ID outside the selected class set")
        elif isinstance(term, dict):
            _validate_selected_expression(term, allowed_ids)
        else:
            raise ValueError("ICL composition returned an invalid expression term")


def align_operational_model(
    model: dict,
    observations: list[dict],
    *,
    transport: str = "mcp",
    corpus_path: str | Path | None = None,
    discovery_run_id: int | None = None,
) -> tuple[list[dict], dict]:
    """Run the same candidate/pattern functions over text or MCP delivery.

    The application adaptation operates on discovered API concepts and a
    versioned corpus. ``transport="text"`` runs the shared retrieval functions
    in-process; ``transport="mcp"`` invokes them through the semantic sidecar.
    The report's demonstrative configuration uses MCP; the in-process transport
    remains available for local debugging. Optional reference ICL still requires
    matching training examples and a configured composer.
    """
    corpus_version = "unknown"
    corpus_split = None
    corpus_sha256 = None
    proposals: list[dict] = []
    calls = 0
    retrieval_calls = 0
    composition_fallbacks = 0
    icl_examples_used = 0
    try:
        import asyncio

        if transport not in {"text", "mcp"}:
            raise ValueError("transport must be 'text' or 'mcp'")

        corpus = load_corpus(Path(corpus_path)) if transport == "text" and corpus_path else None
        if transport == "text" and corpus is None:
            corpus = load_corpus()

        sources = _source_concepts(model)
        composer_model = os.environ.get("SASI_COMPOSER_MODEL", "").strip()

        async def run_pipeline():
            nonlocal corpus_version, corpus_split, corpus_sha256, calls, retrieval_calls, composition_fallbacks, icl_examples_used
            if transport == "mcp":
                session_context = await _open_mcp_session()
            else:
                @asynccontextmanager
                async def no_session():
                    yield None

                session_context = no_session()

            async with session_context as session:
                for source in sources:
                    args = {"query": source["label"], "limit": 10}
                    if transport == "mcp":
                        result = await _call_tool(
                            session, "retrieve_candidates", args, discovery_run_id=discovery_run_id
                        )
                        calls += 1
                    else:
                        result = _call_local_tool(
                            "retrieve_candidates", args, corpus, discovery_run_id=discovery_run_id
                        )
                    retrieval_calls += 1
                    corpus_version = result.get("corpus_version", corpus_version)
                    corpus_split = result.get("corpus_split", corpus_split)
                    corpus_sha256 = result.get("corpus_sha256", corpus_sha256)
                    class_sets = result.get("class_sets", [])
                    if not class_sets:
                        proposals.append(_unresolved(source, corpus_version))
                        continue

                    pattern_examples: dict[tuple[str, ...], list[dict[str, Any]]] = {}
                    for class_set in class_sets:
                        namespace_pattern = class_set.get("namespace_pattern", [])
                        if not namespace_pattern:
                            continue
                        args = {"namespace_pattern": namespace_pattern, "limit": 10}
                        if transport == "mcp":
                            pattern_result = await _call_tool(
                                session, "retrieve_reference_patterns", args, discovery_run_id=discovery_run_id
                            )
                            calls += 1
                        else:
                            pattern_result = _call_local_tool(
                                "retrieve_reference_patterns", args, corpus, discovery_run_id=discovery_run_id
                            )
                        retrieval_calls += 1
                        corpus_version = pattern_result.get("corpus_version", corpus_version)
                        corpus_split = pattern_result.get("corpus_split", corpus_split)
                        corpus_sha256 = pattern_result.get("corpus_sha256", corpus_sha256)
                        pattern_examples[tuple(class_set["candidate_ids"])] = pattern_result.get("examples", [])

                    best = class_sets[0]
                    candidate_ids = list(best["candidate_ids"])
                    examples = pattern_examples.get(tuple(candidate_ids), [])
                    composition_error = None
                    composition_prompt_sha256 = None
                    composition_seed = None
                    if composer_model and not examples:
                        composed = None
                        composition_error = "NoCompatibleExamples"
                        composition_fallbacks += 1
                    else:
                        try:
                            composition = _compose_from_reference_examples(source, best, examples, composer_model)
                            if composition:
                                composed, composition_prompt_sha256, composition_seed = composition
                                icl_examples_used += len(examples)
                            else:
                                composed = None
                        except Exception as exc:
                            logger.warning("SASI ICL composition unavailable; using selected CMOM-RS class set: %s", exc)
                            composed = None
                            composition_error = type(exc).__name__
                            composition_fallbacks += 1
                    expression = composed or {"operator": "and", "terms": candidate_ids}
                    sequences = _evidence_for(source, observations)
                    proposals.append({
                        "schema_version": ALIGNMENT_SCHEMA_VERSION,
                        "source": source,
                        "target_expression": expression,
                        "relation": "composed_from" if len(candidate_ids) > 1 else "equivalent",
                        "confidence": float(best.get("score", 0.0)),
                        "evidence_refs": sequences,
                        "retrieval_ids": candidate_ids + [str(item.get("id")) for item in examples if item.get("id")],
                        "corpus_version": corpus_version,
                        "selection_method": result.get("selection_method", "cmom-rs-lexical-full-coverage"),
                        "composition_method": "pattern-guided-icl" if composed else "selected-class-set",
                        "composition_prompt_sha256": composition_prompt_sha256,
                        "composition_seed": composition_seed,
                        "composition_example_ids": [str(item.get("id")) for item in examples if item.get("id")],
                    })
                    if composition_error:
                        proposals[-1]["composition_error_category"] = composition_error

        asyncio.run(run_pipeline())
        validate_alignment_set(proposals, observations=observations)
        return proposals, {
            "status": "completed",
            "engine": "cmomgen-lexical-rs-mcp-v1",
            "transport": transport,
            "corpus_version": corpus_version,
            "corpus_split": corpus_split,
            "corpus_sha256": corpus_sha256,
            "mcp_calls": calls,
            "retrieval_calls": retrieval_calls,
            "composition_fallbacks": composition_fallbacks,
            "icl_examples_used": icl_examples_used,
            "source_concepts": len(sources),
            "composer_model": composer_model or None,
            "method_components": [
                "weighted-label-preprocessing",
                "cmom-rs-lexical-full-coverage-selection",
                "namespace-pattern-retrieval",
                "optional-pattern-guided-icl-composition",
            ],
        }
    except Exception as exc:
        logger.warning("SASI alignment unavailable; retaining operational model: %s", exc)
        return [], {
            "status": "fallback",
            "engine": "cmomgen-lexical-rs-mcp-v1",
            "transport": transport,
            "corpus_version": corpus_version,
            "corpus_split": corpus_split,
            "corpus_sha256": corpus_sha256,
            "mcp_calls": calls,
            "retrieval_calls": retrieval_calls,
            "composition_fallbacks": composition_fallbacks,
            "icl_examples_used": icl_examples_used,
            "error_category": type(exc).__name__,
        }


def _source_concepts(model: dict) -> list[dict[str, str]]:
    result = []
    entities = model.get("entities", [])
    if isinstance(entities, dict):
        # LLM inference may encode entities as {"resource": {schema...}};
        # the heuristic catalog uses [{"name": "Resource", ...}].
        entity_items = [
            entity if isinstance(entity, dict) and entity.get("name") else {"name": name}
            for name, entity in entities.items()
        ]
    elif isinstance(entities, list):
        entity_items = entities
    else:
        entity_items = []
    for entity in entity_items:
        if isinstance(entity, dict) and entity.get("name"):
            result.append({"type": "entity", "id": str(entity["name"]), "label": str(entity["name"])})
    for operation in model.get("operations", []):
        if isinstance(operation, dict) and operation.get("name"):
            result.append({"type": "operation", "id": str(operation["name"]), "label": str(operation["name"])})
    return result


def _evidence_for(source: dict, observations: list[dict]) -> list[int]:
    evidence = []
    for observation in observations:
        action = observation.get("action", {})
        state = observation.get("state", {})
        target = str(action.get("target", ""))
        operation = str(action.get("operation", ""))
        tokens = tokenize(source["label"])
        haystack = f"{target} {operation} {state}".lower()
        if tokens and any(token in haystack for token in tokens):
            if isinstance(observation.get("sequence"), int):
                evidence.append(observation["sequence"])
    return sorted(set(evidence))[:5]


def _unresolved(source: dict, corpus_version: str) -> dict:
    return {
        "schema_version": ALIGNMENT_SCHEMA_VERSION,
        "source": source,
        "relation": "unresolved",
        "confidence": 0.0,
        "evidence_refs": [],
        "retrieval_ids": [],
        "corpus_version": corpus_version,
        "selection_method": "cmom-rs-lexical-full-coverage",
        "composition_method": "not-composed-no-complete-class-set",
    }
