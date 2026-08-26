"""Agent tool definitions for hybrid discovery loop (Fase 5)."""

from __future__ import annotations

from agent.adapters.registry import get_adapter
from agent.explorer.pagination_detector import detect_pagination
from agent.explorer.prober import extract_form_fields
from agent.explorer.ui_classifier import classify_ui_surface


def tool_catalog() -> list[dict]:
    return [
        {"name": "navigate", "description": "Navigate to a path relative to base URL"},
        {"name": "extract_table", "description": "Extract list/table structure from current page"},
        {"name": "extract_form", "description": "Navigate to form path and extract field metadata"},
        {"name": "detect_pagination", "description": "Detect pagination metadata on list page"},
        {"name": "fetch_list_page", "description": "Navigate to list path and extract rows"},
        {"name": "capture_network", "description": "Return captured XHR/fetch JSON responses"},
        {"name": "click_accessible", "description": "Click link or button by accessible name"},
        {"name": "classify_surface", "description": "Classify UI surface (server_html, spa_next, legacy)"},
        {"name": "screenshot", "description": "Capture current page title and URL as evidence"},
        {"name": "done", "description": "Finish exploration with summary"},
    ]


def run_tool(name: str, adapter, page, **kwargs) -> dict:
    if name == "navigate":
        adapter.navigate_to(page, kwargs["path"], kwargs["base_url"])
        return {"url": page.url, "title": page.title()}
    if name == "extract_table":
        return adapter.extract_list(page, kwargs.get("path", "/"), base_url=kwargs.get("base_url"))
    if name == "extract_form":
        if kwargs.get("path") and kwargs.get("base_url"):
            adapter.navigate_to(page, kwargs["path"], kwargs["base_url"])
        return {"fields": extract_form_fields(page), "url": page.url}
    if name == "detect_pagination":
        return detect_pagination(page, kwargs.get("path", "/"), kwargs.get("base_url", page.url))
    if name == "fetch_list_page":
        adapter.navigate_to(page, kwargs["path"], kwargs["base_url"])
        return adapter.extract_list(page, kwargs["path"], base_url=kwargs["base_url"], max_pages=kwargs.get("max_pages", 2))
    if name == "capture_network" and hasattr(adapter, "capture"):
        return {"network": adapter.capture.snapshot()}
    if name == "click_accessible":
        page.get_by_role(kwargs.get("role", "link"), name=kwargs["target"]).click()
        return {"url": page.url}
    if name == "classify_surface":
        return {"ui_surface": classify_ui_surface(page, kwargs.get("hint", "auto"))}
    if name == "screenshot":
        return {"url": page.url, "title": page.title()}
    if name == "done":
        return {"summary": kwargs.get("summary", "done")}
    return {"error": f"unknown tool {name}"}
