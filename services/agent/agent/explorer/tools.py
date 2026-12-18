"""Agent tool definitions for hybrid discovery loop (Fase 5)."""

from __future__ import annotations

from agent.adapters.registry import get_adapter
from agent.explorer.pagination_detector import detect_pagination
from agent.explorer.prober import extract_form_fields
from agent.explorer.ui_classifier import classify_ui_surface


def tool_catalog() -> list[dict]:
    return [
        {"name": "navigate", "description": "Navigate to a path relative to base URL", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}},
        {"name": "extract_table", "description": "Extract list/table structure from current page", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "additionalProperties": False}},
        {"name": "extract_form", "description": "Navigate to form path and extract field metadata", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "additionalProperties": False}},
        {"name": "detect_pagination", "description": "Detect pagination metadata on list page", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "additionalProperties": False}},
        {"name": "fetch_list_page", "description": "Navigate to list path and extract rows", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}},
        {"name": "capture_network", "description": "Return captured XHR/fetch JSON responses", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "click_accessible", "description": "Click link or button by accessible name", "parameters": {"type": "object", "properties": {"target": {"type": "string"}, "role": {"type": "string", "enum": ["link", "button"]}}, "required": ["target"], "additionalProperties": False}},
        {"name": "classify_surface", "description": "Classify UI surface (server_html, spa_next, legacy)", "parameters": {"type": "object", "properties": {"hint": {"type": "string"}}, "additionalProperties": False}},
        {"name": "screenshot", "description": "Capture current page title and URL as evidence", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "done", "description": "Finish exploration with summary", "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "additionalProperties": False}},
    ]


def run_tool(name: str, adapter, page, **kwargs) -> dict:
    if name == "navigate":
        if not kwargs.get("path") or not kwargs.get("base_url"):
            return {"error": "navigate requires path and base_url"}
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
        if not kwargs.get("path") or not kwargs.get("base_url"):
            return {"error": "fetch_list_page requires path and base_url"}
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
