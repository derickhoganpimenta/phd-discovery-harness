"""Normalize target forward headers for Playwright and HTTP clients."""

from __future__ import annotations

import json

BLOCKED_HEADERS = {"host", "cookie", "content-length", "transfer-encoding"}


def parse_forward_headers(raw) -> list[dict]:
    if not raw:
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return []
    if isinstance(raw, dict):
        return [{"name": k, "value": str(v)} for k, v in raw.items()]
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict) and item.get("name")]
    return []


def forward_headers_dict(raw) -> dict[str, str]:
    headers = {}
    for item in parse_forward_headers(raw):
        name = str(item.get("name", "")).strip()
        if not name or name.lower() in BLOCKED_HEADERS:
            continue
        headers[name] = str(item.get("value", ""))
    return headers


def forward_header_names(raw) -> list[str]:
    return list(forward_headers_dict(raw).keys())
