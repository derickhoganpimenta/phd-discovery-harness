"""Pagination helpers for gateway runtime (mirrors agent pagination_detector)."""

from __future__ import annotations

from urllib.parse import parse_qs, urlencode, urljoin, urlparse


def build_paginated_url(base_path: str, base_url: str, page: int, param_name: str = "page") -> str:
    parsed = urlparse(urljoin(base_url, base_path))
    query = parse_qs(parsed.query)
    query[param_name] = [str(page)]
    flat = urlencode({k: v[0] for k, v in query.items()})
    return parsed._replace(query=flat).geturl()


def pagination_response_meta(rows: list, page: int, per_page: int | None, has_next: bool) -> dict:
    per_page = per_page or len(rows)
    return {
        "count": len(rows),
        "page": page,
        "per_page": per_page,
        "has_next": has_next,
        "next_page": page + 1 if has_next else None,
    }
