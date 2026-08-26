"""Analyze list/index pages for ids, columns, and link patterns."""

from __future__ import annotations

from agent.explorer.table_extract import extract_table_structure


def analyze_list_page(page, path: str) -> dict:
    """Inspect the current page for tabular list structure."""
    structure = extract_table_structure(page)
    if not structure:
        return {"has_table": False, "path": path}

    resource_prefix = path.rstrip("/") or None
    sample = structure.get("sample_records", [])[:3]
    id_sources = []
    for record in sample:
        if record.get("id") is not None:
            id_sources.append(
                {
                    "id": record["id"],
                    "url": record.get("url"),
                    "source": "row_link",
                }
            )

    return {
        "has_table": True,
        "path": path,
        "resource_prefix": resource_prefix,
        "columns": structure.get("headers", []),
        "column_keys": structure.get("column_keys", []),
        "id_in_links": any(record.get("id") is not None for record in sample),
        "id_sources": id_sources,
        "sample_records": sample,
        "row_count": structure.get("row_count", 0),
    }
