"""CMOM-inspired mapping composer using MCP-retrieved context."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from agent.semantic_alignment.contract import ALIGNMENT_SCHEMA_VERSION, validate_alignment_set
from agent.semantic_alignment.cmomgen_selection import tokenize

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


async def _call_tool(session, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    response = await session.call_tool(tool, arguments)
    if response.structuredContent:
        return dict(response.structuredContent)
    for item in response.content:
        if getattr(item, "type", None) == "text":
            parsed = json.loads(item.text)
            if isinstance(parsed, dict):
                return parsed
    raise ValueError(f"MCP tool {tool} returned no JSON object")


def _compose_from_reference_examples(
    source: dict[str, str], class_set: dict[str, Any], examples: list[dict[str, Any]], model_name: str
) -> dict[str, Any] | None:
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
    response = completion(
        model=model_name,
        temperature=0,
        seed=42,
        messages=[
            {
                "role": "system",
                "content": (
                    "Compose a target expression for the source concept using the selected target classes. "
                    "Use the reference examples only to infer expression structure. Return one JSON object and "
                    "use target IDs only from the selected_target_classes list."
                ),
            },
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    )
    content = response.choices[0].message.content or ""
    result = json.loads(content.strip().removeprefix("```json").removesuffix("```").strip())
    expression = result.get("target_expression")
    if not isinstance(expression, dict):
        raise ValueError("ICL composition returned no target_expression")
    _validate_selected_expression(expression, set(allowed_ids))
    return expression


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


def align_operational_model(model: dict, observations: list[dict]) -> tuple[list[dict], dict]:
    """Run lexical CMOM-RS selection and pattern-guided composition over MCP.

    The application adaptation operates on discovered API concepts and a
    versioned target vocabulary. It uses the published lexical full-coverage
    strategy. Reference-example ICL is enabled when matching examples and an
    ``SASI_COMPOSER_MODEL`` are configured.
    """
    corpus_version = "unknown"
    proposals: list[dict] = []
    calls = 0
    try:
        import asyncio

        sources = _source_concepts(model)
        composer_model = os.environ.get("SASI_COMPOSER_MODEL", "").strip()

        async def run_pipeline():
            nonlocal corpus_version, calls
            async with await _open_mcp_session() as session:
                for source in sources:
                    result = await _call_tool(
                        session,
                        "retrieve_candidates",
                        {"query": source["label"], "limit": 10},
                    )
                    calls += 1
                    corpus_version = result.get("corpus_version", corpus_version)
                    class_sets = result.get("class_sets", [])
                    if not class_sets:
                        proposals.append(_unresolved(source, corpus_version))
                        continue

                    pattern_examples: dict[tuple[str, ...], list[dict[str, Any]]] = {}
                    for class_set in class_sets:
                        namespace_pattern = class_set.get("namespace_pattern", [])
                        if not namespace_pattern:
                            continue
                        pattern_result = await _call_tool(
                            session,
                            "retrieve_reference_patterns",
                            {"namespace_pattern": namespace_pattern, "limit": 10},
                        )
                        calls += 1
                        corpus_version = pattern_result.get("corpus_version", corpus_version)
                        pattern_examples[tuple(class_set["candidate_ids"])] = pattern_result.get("examples", [])

                    best = class_sets[0]
                    candidate_ids = list(best["candidate_ids"])
                    examples = pattern_examples.get(tuple(candidate_ids), [])
                    composition_error = None
                    try:
                        composed = _compose_from_reference_examples(source, best, examples, composer_model)
                    except Exception as exc:
                        logger.warning("SASI ICL composition unavailable; using selected CMOM-RS class set: %s", exc)
                        composed = None
                        composition_error = type(exc).__name__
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
                    })
                    if composition_error:
                        proposals[-1]["composition_error_category"] = composition_error

        asyncio.run(run_pipeline())
        validate_alignment_set(proposals, observations=observations)
        return proposals, {
            "status": "completed",
            "engine": "cmomgen-lexical-rs-mcp-v1",
            "corpus_version": corpus_version,
            "mcp_calls": calls,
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
            "corpus_version": corpus_version,
            "mcp_calls": calls,
            "error_category": type(exc).__name__,
        }


def _source_concepts(model: dict) -> list[dict[str, str]]:
    result = []
    for entity in model.get("entities", []):
        if entity.get("name"):
            result.append({"type": "entity", "id": str(entity["name"]), "label": str(entity["name"])})
    for operation in model.get("operations", []):
        if operation.get("name"):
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
