"""Execute operations via captured network API patterns (SPA / legacy applet backends)."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse

from browser_adapter import SESSIONS
from browser_launch import launch_browser, resolve_browser_channel
from forward_headers import forward_headers_dict
from pagination import pagination_response_meta
from table_scraper import scrape_table


def _normalize_op_path(path: str) -> str:
    path = path.strip("/")
    path = re.sub(r"^api/", "", path)
    path = re.sub(r"^legacy/", "", path)
    if path.endswith(".json"):
        path = path[: -len(".json")]
    return path


def _path_matches(candidate: str, rel_path: str) -> bool:
    candidate = _normalize_op_path(candidate)
    rel_path = rel_path.strip("/")
    if not candidate:
        return False
    cand_parts = candidate.split("/")
    rel_parts = rel_path.split("/")
    if len(cand_parts) != len(rel_parts):
        return False
    for cand, actual in zip(cand_parts, rel_parts):
        if cand.startswith("{") and cand.endswith("}"):
            continue
        if cand != actual:
            return False
    return True


def find_manifest_operation(manifest: dict, method: str, rel_path: str) -> dict | None:
    rel_path = rel_path.strip("/")
    for _name, op in (manifest.get("operations") or {}).items():
        if op.get("method", "GET").upper() != method.upper():
            continue
        candidates = []
        if op.get("target_path"):
            candidates.append(op["target_path"])
        if op.get("path"):
            gateway = op["path"].split("/v1/")[-1] if "/v1/" in op["path"] else op["path"]
            candidates.append(gateway)
        network_path = (op.get("networkDiscovery") or {}).get("target_path")
        if network_path:
            candidates.append(network_path)
        if any(_path_matches(candidate, rel_path) for candidate in candidates):
            return op
    return None


def execute_network_operation(
    token: str,
    manifest_op: dict,
    *,
    query: dict | None = None,
    body: dict | None = None,
) -> dict:
    session = SESSIONS[token]
    base = session["base_url"]
    headers = session.get("forward_headers") or {}
    channel = resolve_browser_channel(session=session)
    network = manifest_op.get("networkDiscovery") or {}
    target_path = network.get("target_path") or manifest_op.get("target_path") or manifest_op.get("path", "")
    method = manifest_op.get("method", "GET").upper()
    query = query or {}
    body = _flatten_json_body(body or {})

    target_path = _substitute_path_params(target_path, query, body)
    url = urljoin(base, target_path.lstrip("/"))
    if query and method == "GET":
        url = f"{url}?{urlencode({k: v for k, v in query.items() if k not in ('id',)})}"

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p, channel=channel, headless=True)
        context = browser.new_context(extra_http_headers=headers or None)
        if session.get("cookies"):
            context.add_cookies(session["cookies"])
        request = context.request

        if method == "GET":
            response = request.get(url)
        elif method == "POST":
            response = request.post(url, **_playwright_body(body))
        elif method == "PATCH":
            response = request.patch(url, **_playwright_body(body))
        elif method == "PUT":
            response = request.put(url, **_playwright_body(body))
        elif method == "DELETE":
            response = request.delete(url)
        else:
            browser.close()
            raise ValueError(f"Unsupported HTTP method {method}")

        status = response.status
        try:
            payload = response.json()
        except Exception:
            payload = {"raw": response.text()[:4000]}
        browser.close()

    if status >= 400:
        raise ValueError(f"Target API returned {status}")

    return _normalize_network_response(payload, manifest_op, query)


def execute_spa_list(token: str, rel_path: str, *, query: dict | None = None) -> dict:
    """Browser fallback for SPA lists without networkDiscovery metadata."""
    session = SESSIONS[token]
    base = session["base_url"]
    headers = session.get("forward_headers") or {}
    channel = resolve_browser_channel(session=session)
    query = query or {}
    page_num = int(query.get("page") or 1)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p, channel=channel, headless=True)
        context = browser.new_context(extra_http_headers=headers or None)
        if session.get("cookies"):
            context.add_cookies(session["cookies"])
        page = context.new_page()
        path = f"/{rel_path.strip('/')}"
        if page_num > 1:
            path = f"{path}?page={page_num}"
        page.goto(urljoin(base, path), wait_until="networkidle", timeout=25000)
        rows = scrape_table(page, page.url, resource_prefix=f"/{rel_path.strip('/')}")
        browser.close()

    has_next = len(rows) >= int(query.get("per_page") or 25)
    resource = rel_path.strip("/").split("/")[-1]
    meta = pagination_response_meta(rows, page_num, query.get("per_page"), has_next)
    return {resource: rows, **meta}


def _substitute_path_params(path: str, query: dict, body: dict) -> str:
    merged = {**body, **query}
    def repl(match):
        key = match.group(1)
        value = merged.get(key) or merged.get(f"{key}_id")
        if value is None:
            raise ValueError(f"Missing path parameter {key}")
        return str(value)

    return re.sub(r"\{(\w+)\}", repl, path)


def _normalize_network_response(payload: Any, manifest_op: dict, query: dict) -> dict:
    network = manifest_op.get("networkDiscovery") or {}
    array_key = network.get("response_array_key")

    if isinstance(payload, list):
        resource = manifest_op.get("name", "resource.list").split(".")[0]
        meta = pagination_response_meta(payload, int(query.get("page") or 1), query.get("per_page"), len(payload) >= 25)
        return {resource: payload, **meta}

    if isinstance(payload, dict) and array_key and isinstance(payload.get(array_key), list):
        rows = payload[array_key]
        meta = pagination_response_meta(rows, int(query.get("page") or 1), query.get("per_page"), len(rows) >= 25)
        return {array_key: rows, **payload, **meta}

    if manifest_op.get("method", "GET").upper() == "GET" and isinstance(payload, dict):
        for key, value in payload.items():
            if isinstance(value, list):
                meta = pagination_response_meta(value, int(query.get("page") or 1), query.get("per_page"), len(value) >= 25)
                return {key: value, **meta}

    resource = manifest_op.get("name", "resource").split(".")[0]
    if isinstance(payload, dict) and payload.get("id") is not None:
        return {resource: payload, **payload}
    return {resource: payload}


def _flatten_json_body(body: dict) -> dict:
    if not isinstance(body, dict):
        return {}
    flat = dict(body)
    for key in ("member", "class_session", "membership", "enrollment"):
        nested = flat.pop(key, None)
        if isinstance(nested, dict):
            flat = {**nested, **flat}
    expanded = {}
    for key, value in flat.items():
        match = re.match(r"^(\w+)\[(\w+)\]$", str(key))
        if match:
            expanded[match.group(2)] = value
        else:
            expanded[key] = value
    return expanded


def _playwright_body(body: dict) -> dict:
    return {
        "headers": {"Content-Type": "application/json"},
        "data": json.dumps(body or {}),
    }
