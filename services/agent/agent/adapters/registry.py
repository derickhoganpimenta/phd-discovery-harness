"""Resolve UI adapter from surface hint."""

from __future__ import annotations

from agent.adapters.legacy_embedded import LegacyEmbeddedAdapter
from agent.adapters.rails_html import RailsHtmlAdapter
from agent.adapters.spa_next import SpaNextAdapter
from agent.explorer.ui_classifier import SURFACE_LEGACY, SURFACE_SPA_NEXT, classify_ui_surface


def get_adapter(surface: str):
    if surface in (SURFACE_SPA_NEXT, "spa"):
        return SpaNextAdapter()
    if surface in (SURFACE_LEGACY, "legacy_embedded"):
        return LegacyEmbeddedAdapter()
    return RailsHtmlAdapter()


def resolve_surface(page, hint: str = "auto") -> str:
    return classify_ui_surface(page, hint)
