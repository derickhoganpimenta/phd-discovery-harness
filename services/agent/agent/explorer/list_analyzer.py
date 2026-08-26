"""Analyze list/index pages for ids, columns, link patterns, and pagination."""

from __future__ import annotations

import os
from urllib.parse import urljoin

from agent.explorer.pagination_detector import detect_pagination
from agent.explorer.table_extract import extract_table_structure


def analyze_list_page(page, path: str, *, base_url: str | None = None, max_pages: int | None = None) -> dict:
    """Inspect the current page for tabular list structure and optional extra pages."""
    structure = extract_table_structure(page)
    if not structure:
        return {"has_table": False, "path": path}

    resource_prefix = path.rstrip("/") or None
    sample = list(structure.get("sample_records", []))
    id_sources = []
    for record in sample[:3]:
        if record.get("id") is not None:
            id_sources.append(
                {
                    "id": record["id"],
                    "url": record.get("url"),
                    "source": "row_link",
                }
            )

    effective_base = base_url or page.url
    pagination = detect_pagination(page, path, effective_base)
    budget = max_pages or int(os.environ.get("DISCOVERY_MAX_LIST_PAGES", "2"))
    pages_sampled = 1

    if pagination.get("has_pagination") and pagination.get("next_url") and budget > 1:
        try:
            page.goto(pagination["next_url"], wait_until="domcontentloaded", timeout=15000)
            extra = extract_table_structure(page)
            if extra:
                for record in extra.get("sample_records", [])[:3]:
                    if record.get("id") is not None and not any(r.get("id") == record["id"] for r in sample):
                        sample.append(record)
                        id_sources.append(
                            {
                                "id": record["id"],
                                "url": record.get("url"),
                                "source": "row_link_page2",
                            }
                        )
                pages_sampled = 2
        except Exception:
            pass

    return {
        "has_table": True,
        "path": path,
        "resource_prefix": resource_prefix,
        "columns": structure.get("headers", []),
        "column_keys": structure.get("column_keys", []),
        "id_in_links": any(record.get("id") is not None for record in sample),
        "id_sources": id_sources,
        "sample_records": sample[:6],
        "row_count": structure.get("row_count", 0),
        "pagination": pagination,
        "pages_sampled": pages_sampled,
    }
