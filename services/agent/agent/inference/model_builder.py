"""Build operational model from observations."""

from __future__ import annotations

import json
import logging
import os
import re

from agent.explorer.network_api_inferencer import (
    collect_network_entries,
    infer_operations_from_network,
    merge_network_operations,
)
from agent.inference.catalog import ENTITIES, OPERATIONS
from agent.inference.transition_builder import build_transitions, merge_catalog_transitions

logger = logging.getLogger(__name__)

CATALOG_TRANSITIONS = [
    {"entity": "Membership", "from": "active", "action": "membership.suspend", "to": "suspended"},
    {"entity": "Membership", "from": "suspended", "action": "membership.reactivate", "to": "active"},
    {"entity": "Membership", "from": "active", "action": "membership.cancel", "to": "cancelled"},
    {"entity": "ClassSession", "from": "scheduled", "action": "class_session.cancel", "to": "cancelled"},
    {"entity": "Enrollment", "from": "confirmed", "action": "enrollment.cancel", "to": "cancelled"},
]


def _safe_provider_error(exc: Exception) -> str:
    """Keep useful provider diagnostics while preventing credential leakage."""
    message = str(exc)
    message = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*", r"\1[REDACTED]", message)
    message = re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "[REDACTED_API_KEY]", message)
    return message[:1000]


def infer_model(
    observations: list[dict],
    context_prompt: str | None,
    llm_config=None,
    *,
    discovery_mode: str = "heuristic",
    semantic_context: dict | None = None,
    llm_seed: int | None = None,
) -> dict:
    """Heuristic inference; uses LiteLLM when API key is configured."""
    if discovery_mode == "scripted":
        return _catalog_model(context_prompt, observations, source="catalog")

    api_key = None
    model_name = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    api_base = None

    if llm_config:
        api_key = llm_config.api_key
        model_name = llm_config.model
        api_base = llm_config.api_base
    else:
        api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")

    use_llm = discovery_mode in ("llm", "agent") and api_key
    if semantic_context is not None and not use_llm:
        raise RuntimeError("semantic-context treatment requires a configured LLM; heuristic fallback is not allowed")
    if use_llm:
        try:
            import litellm

            prompt = {
                "context": context_prompt,
                "observations": observations,
                "instruction": (
                    "Infer entities and normalized operations from UI observations. Return a JSON object with keys "
                    "entities and operations. Each operation must include an absolute path and HTTP method; include "
                    "a stable dotted name when it can be supported by the observations."
                ),
            }
            if semantic_context is not None:
                prompt["semantic_context"] = semantic_context
                prompt["instruction"] += (
                    " Treat semantic_context mappings as candidate hypotheses, not ground truth. "
                    "Use them only when supported by the observations; do not add operations unsupported by observations."
                )
            completion_kwargs = {
                "model": model_name,
                "messages": [{"role": "user", "content": json.dumps(prompt)}],
                "response_format": {"type": "json_object"},
                "api_key": api_key,
                "temperature": 0,
            }
            if llm_seed is not None:
                completion_kwargs["seed"] = int(llm_seed)
            if api_base:
                completion_kwargs["api_base"] = api_base
            response = litellm.completion(**completion_kwargs)
            content = response.choices[0].message.content
            parsed = json.loads(content)
            parsed["operations"] = _normalize_llm_operations(parsed.get("operations", []))
            parsed["source"] = "llm"
            parsed["llm_model"] = model_name
            parsed["transitions"] = merge_catalog_transitions(
                build_transitions(observations),
                CATALOG_TRANSITIONS,
            )
            _apply_probe_hints(parsed.get("operations", []), observations)
            _apply_list_hints(parsed.get("operations", []), observations)
            parsed["operations"] = _apply_network_discovery(parsed.get("operations", []), observations)
            return parsed
        except Exception as exc:
            if semantic_context is not None:
                detail = _safe_provider_error(exc)
                raise RuntimeError(
                    f"semantic-context inference failed ({type(exc).__name__}): {detail}; treatment run must not fall back"
                ) from exc
            logger.warning("LLM inference failed, falling back to heuristic: %s", exc)

    if discovery_mode == "agent":
        operations = _operations_from_observations(observations)
        source = "agent"
    else:
        operations = [dict(op) for op in OPERATIONS]
        source = "heuristic"

    _apply_probe_hints(operations, observations)
    _apply_list_hints(operations, observations)
    operations = _apply_network_discovery(operations, observations)

    visited = {obs.get("action", {}).get("target") for obs in observations if obs.get("action")}
    probed_ops = {obs.get("action", {}).get("operation") for obs in observations if obs.get("action", {}).get("type") == "form_probe"}
    if visited and discovery_mode != "agent":
        filtered = []
        for op in operations:
            root = op["path"].split("/")[1].split("{")[0].rstrip("s")
            if any(v and root in str(v).strip("/") for v in visited):
                filtered.append(op)
            elif op["name"] in probed_ops:
                filtered.append(op)
        operations = filtered or operations

    return {
        "entities": ENTITIES,
        "operations": operations,
        "source": source,
        "context_prompt": context_prompt,
        "transitions": merge_catalog_transitions(build_transitions(observations), CATALOG_TRANSITIONS),
    }


def _normalize_llm_operations(operations) -> list[dict]:
    """Validate generated operations and fill missing IDs from their HTTP route.

    The operation ID is a syntactic label for the generated API. Deriving it
    from method/path does not assert semantic equivalence with any ontology.
    """
    if not isinstance(operations, list):
        raise ValueError("LLM response field 'operations' must be an array")

    normalized = []
    for index, value in enumerate(operations):
        if not isinstance(value, dict):
            logger.warning("Skipping malformed LLM operation at index %s", index)
            continue
        operation = dict(value)
        path = operation.get("path")
        if not isinstance(path, str) or not path.startswith("/"):
            logger.warning("Skipping LLM operation without an absolute path at index %s", index)
            continue

        method = str(operation.get("method") or "GET").upper()
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            logger.warning("Skipping LLM operation with unsupported method at index %s", index)
            continue
        operation["method"] = method

        if not isinstance(operation.get("name"), str) or not operation["name"].strip():
            segments = [part for part in path.strip("/").split("/") if part]
            resource = next(
                (part for part in reversed(segments) if not (part.startswith("{") and part.endswith("}"))),
                "resource",
            )
            resource = resource.removesuffix(".json")
            if resource.endswith("ies") and len(resource) > 3:
                resource = resource[:-3] + "y"
            elif resource.endswith("s") and not resource.endswith("ss") and len(resource) > 1:
                resource = resource[:-1]

            has_id = any(part.startswith("{") and part.endswith("}") for part in segments)
            suffix = {
                "GET": "view" if has_id else "list",
                "POST": "create",
                "PUT": "update",
                "PATCH": "update",
                "DELETE": "delete",
            }[method]
            operation["name"] = f"{resource}.{suffix}"
            operation["name_source"] = "derived_from_http_route"
        normalized.append(operation)

    if not normalized:
        raise ValueError("LLM response contained no operations with usable HTTP paths")
    return normalized


def _catalog_model(context_prompt, observations, source="catalog") -> dict:
    operations = [dict(op) for op in OPERATIONS]
    _apply_probe_hints(operations, observations)
    _apply_list_hints(operations, observations)
    operations = _apply_network_discovery(operations, observations)
    return {
        "entities": ENTITIES,
        "operations": operations,
        "source": source,
        "context_prompt": context_prompt,
        "transitions": CATALOG_TRANSITIONS,
    }


def _operations_from_observations(observations: list[dict]) -> list[dict]:
    network_ops: list[dict] = []
    for obs in observations:
        list_state = (obs.get("state") or {}).get("list") or {}
        for op in list_state.get("network_operations") or []:
            network_ops.append(dict(op))

    if network_ops:
        return network_ops

    by_name = {op["name"]: dict(op) for op in OPERATIONS}
    discovered = set()

    for obs in observations:
        action = obs.get("action", {})
        if action.get("type") == "form_probe" and action.get("operation"):
            discovered.add(action["operation"])
        if action.get("type") == "workflow" and action.get("operation"):
            discovered.add(action["operation"])
        if action.get("type") == "navigate" and action.get("target"):
            path = action["target"]
            for op in OPERATIONS:
                if op["path"] == path or path.startswith(op["path"].split("{")[0]):
                    discovered.add(op["name"])

    return [by_name[name] for name in discovered if name in by_name] or [dict(op) for op in OPERATIONS]


def _apply_network_discovery(operations: list[dict], observations: list[dict]) -> list[dict]:
    ui_surfaces = {
        (obs.get("state") or {}).get("ui_surface")
        for obs in observations
        if (obs.get("state") or {}).get("ui_surface")
    }
    if not ui_surfaces.intersection({"spa_next", "legacy_embedded"}):
        list_network_ops = []
        for obs in observations:
            for op in (obs.get("state") or {}).get("list", {}).get("network_operations") or []:
                list_network_ops.append(op)
        if list_network_ops:
            return merge_network_operations(operations, list_network_ops)
        return operations

    entries = collect_network_entries(observations)
    for obs in observations:
        list_state = (obs.get("state") or {}).get("list") or {}
        entries.extend(list_state.get("network") or [])
        for op in list_state.get("network_operations") or []:
            pass

    base_url = next((obs.get("page_url") for obs in observations if obs.get("page_url")), "")
    network_ops = infer_operations_from_network(entries, base_url)

    for obs in observations:
        for op in (obs.get("state") or {}).get("list", {}).get("network_operations") or []:
            network_ops = merge_network_operations(network_ops, [op])

    if ui_surfaces.intersection({"spa_next", "legacy_embedded"}) and network_ops:
        return merge_network_operations([], network_ops) if not operations else merge_network_operations(operations, network_ops)
    return merge_network_operations(operations, network_ops) if network_ops else operations


def _schema_from_probe_value(value) -> dict:
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, int):
        return {"type": "integer"}
    if isinstance(value, float):
        return {"type": "number"}
    return {"type": "string"}


def _apply_probe_hints(operations: list[dict], observations: list[dict]) -> None:
    probes = [obs for obs in observations if obs.get("action", {}).get("type") == "form_probe"]
    by_operation = {}
    for obs in probes:
        op_name = obs.get("action", {}).get("operation")
        if op_name:
            by_operation[op_name] = obs

    for op in operations:
        operation_name = op.get("name")
        if not operation_name:
            continue
        probe = by_operation.get(operation_name)
        if not probe:
            continue
        payload = probe.get("state", {}).get("payload_template") or probe.get("state_after", {}).get("payload_template")
        fields = probe.get("state", {}).get("fields") or probe.get("state_before", {}).get("fields") or []

        if op.get("requestBody") and payload:
            schema = op["requestBody"]["content"]["application/json"]["schema"]
            properties = schema.setdefault("properties", {})
            required = set(schema.get("required") or [])
            for key, value in payload.items():
                properties.setdefault(key, _schema_from_probe_value(value))
            for field in fields:
                norm = field["name"]
                if norm in properties:
                    if field.get("required"):
                        required.add(norm)
                    if field.get("input_type") == "email":
                        properties[norm]["format"] = "email"
            if required:
                schema["required"] = sorted(required)
            schema["example"] = payload


def _apply_list_hints(operations: list[dict], observations: list[dict]) -> None:
    list_observations = [
        obs
        for obs in observations
        if obs.get("action", {}).get("type") == "navigate" and obs.get("state", {}).get("list", {}).get("has_table")
    ]
    by_path = {obs.get("action", {}).get("target"): obs for obs in list_observations}

    for op in operations:
        if op.get("method") != "GET" or "{" in op.get("path", ""):
            continue
        obs = by_path.get(op["path"])
        if not obs:
            continue

        list_info = obs["state"]["list"]
        resource_key = op["path"].strip("/").split("/")[-1]
        column_keys = list_info.get("column_keys") or []
        properties = {
            "id": {"type": "integer", "description": "Extracted from list row link when available"},
            "url": {"type": "string", "description": "Detail page URL from list row link"},
            "raw": {"type": "string", "description": "Unstructured row text fallback"},
        }
        for key in column_keys:
            properties.setdefault(key, {"type": "string"})

        op["responseSchema"] = {
            "type": "object",
            "properties": {
                resource_key: {
                    "type": "array",
                    "items": {"type": "object", "properties": properties},
                },
                "count": {"type": "integer"},
            },
        }
        op["listDiscovery"] = {
            "id_in_links": list_info.get("id_in_links", False),
            "columns": list_info.get("columns", []),
            "sample_ids": [item.get("id") for item in list_info.get("id_sources", []) if item.get("id") is not None],
            "pagination": list_info.get("pagination"),
        }

        pagination = list_info.get("pagination") or {}
        if pagination.get("has_pagination"):
            params = op.setdefault("parameters", [])
            param_names = {p.get("name") for p in params}
            if "page" not in param_names:
                params.append(
                    {
                        "name": "page",
                        "in": "query",
                        "required": False,
                        "schema": {"type": "integer", "minimum": 1, "default": 1},
                        "description": "Page number for paginated list",
                    }
                )
            if "per_page" not in param_names:
                params.append(
                    {
                        "name": "per_page",
                        "in": "query",
                        "required": False,
                        "schema": {"type": "integer", "minimum": 1},
                        "description": "Items per page when supported by target",
                    }
                )
            op["responseSchema"]["properties"].update(
                {
                    "page": {"type": "integer"},
                    "per_page": {"type": "integer"},
                    "has_next": {"type": "boolean"},
                    "next_page": {"type": "integer", "nullable": True},
                }
            )

        if op.get("name") == "member.list":
            param_names = {p.get("name") for p in op.setdefault("parameters", [])}
            if "q" not in param_names:
                op["parameters"].append(
                    {
                        "name": "q",
                        "in": "query",
                        "required": False,
                        "schema": {"type": "string"},
                        "description": "Search query (member.search alias)",
                    }
                )
