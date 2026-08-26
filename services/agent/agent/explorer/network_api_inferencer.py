"""Infer API operations from captured browser network traffic (SPA, Next.js, applet backends)."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

NEXTJS_MARKERS = ("/_next/data/", "/api/", "/trpc/")


def _path_only(url: str) -> str:
    parsed = urlparse(url)
    return parsed.path or "/"


def _normalize_resource_name(path: str) -> str:
    segments = [s for s in path.strip("/").split("/") if s and not s.isdigit() and not s.startswith("_")]
    segments = [s[:-5] if s.endswith(".json") else s for s in segments]
    if not segments:
        return "resource"
    if segments[0] == "api" and len(segments) > 1:
        segments = segments[1:]
    if segments[0] == "legacy" and len(segments) > 1:
        segments = segments[1:]
    return segments[-1].rstrip("s") or segments[0]


def _is_list_payload(body) -> tuple[bool, str | None]:
    if isinstance(body, list):
        return True, None
    if not isinstance(body, dict):
        return False, None
    for key, value in body.items():
        if isinstance(value, list) and key not in ("errors", "meta"):
            return True, key
    return False, None


def _is_object_payload(body) -> bool:
    return isinstance(body, dict) and body and not _is_list_payload(body)[0]


def _operation_name(method: str, path: str, *, list_op: bool = False, detail: bool = False) -> str:
    resource = _normalize_resource_name(path)
    if detail:
        return f"{resource}.view"
    if list_op:
        return f"{resource}.list"
    if method == "POST":
        return f"{resource}.create"
    if method in ("PUT", "PATCH"):
        return f"{resource}.update"
    if method == "DELETE":
        return f"{resource}.cancel"
    return f"{resource}.{method.lower()}"


def _gateway_path_from_target(path: str) -> str:
    """Map target API path to normalized gateway-relative path."""
    clean = path.strip("/")
    if clean.startswith("api/"):
        clean = clean[4:]
    if clean.startswith("legacy/"):
        clean = clean[7:]
    if clean.endswith(".json"):
        clean = clean[: -len(".json")]
    return f"/{clean}" if clean else "/"


def infer_operations_from_network(entries: list[dict], base_url: str = "") -> list[dict]:
    """Build operation definitions from JSON XHR/fetch captures."""
    if not entries:
        return []

    base_host = urlparse(base_url).netloc if base_url else ""
    seen: set[tuple[str, str]] = set()
    operations: list[dict] = []

    for entry in entries:
        method = (entry.get("method") or "GET").upper()
        url = entry.get("url") or ""
        if base_host and base_host not in urlparse(url).netloc and urlparse(url).netloc:
            continue

        path = _path_only(url)
        if not any(marker in path for marker in NEXTJS_MARKERS) and not path.startswith("/api") and "/api/" not in path:
            if method == "GET" and not re.search(r"/(api|legacy)/", path):
                continue

        body = entry.get("body_sample")
        path_key = re.sub(r"/\d+", "/{id}", path)
        dedupe_key = (method, path_key)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        list_op, array_key = _is_list_payload(body)
        detail = "{id}" in path_key or (method == "GET" and _is_object_payload(body) and not list_op)

        name = _operation_name(method, path, list_op=list_op, detail=detail)
        gateway_path = _gateway_path_from_target(path_key)

        op: dict = {
            "name": name,
            "method": method,
            "path": gateway_path,
            "networkDiscovery": {
                "source": "network_capture",
                "target_path": path_key,
                "sample_url": url,
                "response_array_key": array_key,
                "status": entry.get("status"),
            },
        }

        if list_op:
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            op["parameters"] = []
            if "page" in params:
                op["parameters"].append({"name": "page", "in": "query", "schema": {"type": "integer"}})
            if "per_page" in params or "limit" in params:
                op["parameters"].append({"name": "per_page", "in": "query", "schema": {"type": "integer"}})
            resource = _normalize_resource_name(path)
            op["responseSchema"] = {
                "type": "object",
                "properties": {
                    resource: {"type": "array", "items": {"type": "object"}},
                    "count": {"type": "integer"},
                },
            }

        if method in ("POST", "PUT", "PATCH") and isinstance(body, dict):
            op["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": {"type": "object", "example": body}}},
            }

        operations.append(op)

    return operations


def collect_network_entries(observations: list[dict]) -> list[dict]:
    entries: list[dict] = []
    for obs in observations:
        state = obs.get("state") or {}
        network = state.get("network") or []
        entries.extend(network)
        list_info = state.get("list") or {}
        if list_info.get("network"):
            entries.extend(list_info["network"])
    return entries


def merge_network_operations(existing: list[dict], network_ops: list[dict]) -> list[dict]:
    if not network_ops:
        return existing
    by_name = {op["name"]: dict(op) for op in existing}
    for op in network_ops:
        if op["name"] not in by_name:
            by_name[op["name"]] = op
        else:
            current = by_name[op["name"]]
            current["networkDiscovery"] = op.get("networkDiscovery")
            if op.get("responseSchema") and not current.get("responseSchema"):
                current["responseSchema"] = op["responseSchema"]
    return list(by_name.values())
