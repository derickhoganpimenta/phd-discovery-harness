"""Classify UI surface type for adapter selection."""

from __future__ import annotations

SURFACE_SERVER_HTML = "server_html"
SURFACE_SPA_NEXT = "spa_next"
SURFACE_LEGACY = "legacy_embedded"


def classify_ui_surface(page, hint: str = "auto") -> str:
    if hint and hint != "auto":
        return hint

    html = page.content()
    lower = html.lower()

    if any(marker in lower for marker in ("__next_data__", "/_next/static", 'id="__next"')):
        return SURFACE_SPA_NEXT

    if any(marker in lower for marker in ("<applet", "application/x-java-applet", "legacy_embedded")):
        return SURFACE_LEGACY

    has_table = page.locator("table").count() > 0
    has_resource_links = page.locator('a[href*="/"]').count() > 0
    if has_table and has_resource_links:
        return SURFACE_SERVER_HTML

    if page.locator("#__next, [data-reactroot]").count() > 0:
        return SURFACE_SPA_NEXT

    return SURFACE_SERVER_HTML
