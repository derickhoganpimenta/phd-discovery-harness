"""Build operational model from observations."""

from __future__ import annotations

import json
import os

from agent.inference.catalog import ENTITIES, OPERATIONS


def infer_model(observations: list[dict], context_prompt: str | None) -> dict:
    """Heuristic inference; uses LiteLLM when API key is configured."""
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        try:
            import litellm

            prompt = {
                "context": context_prompt,
                "observations": observations,
                "instruction": "Infer entities and normalized operations from UI observations. Return JSON with keys entities, operations.",
            }
            response = litellm.completion(
                model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": json.dumps(prompt)}],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception:
            pass

    operations = [dict(op) for op in OPERATIONS]
    _apply_probe_hints(operations, observations)
    _apply_list_hints(operations, observations)

    visited = {obs.get("action", {}).get("target") for obs in observations if obs.get("action")}
    if visited:
        filtered = []
        for op in operations:
            root = op["path"].split("/")[1].split("{")[0].rstrip("s")
            if any(v and root in v.strip("/") for v in visited):
                filtered.append(op)
        operations = filtered or operations

    return {
        "entities": ENTITIES,
        "operations": operations,
        "source": "heuristic",
        "context_prompt": context_prompt,
    }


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
        probe = by_operation.get(op["name"])
        if not probe:
            continue
        payload = probe.get("state", {}).get("payload_template")
        if not payload or not op.get("requestBody"):
            continue

        schema = op["requestBody"]["content"]["application/json"]["schema"]
        properties = schema.setdefault("properties", {})
        for key, value in payload.items():
            properties.setdefault(key, _schema_from_probe_value(value))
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
        }
