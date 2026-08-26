"""Gateway UI adapter registry (mirrors agent adapters)."""

from __future__ import annotations

from adapters.base import GatewayAdapter
from adapters.rails_html import RailsHtmlAdapter
from adapters.spa_next import SpaNextAdapter
from adapters.legacy_embedded import LegacyEmbeddedAdapter

REGISTRY = {
    "server_html": RailsHtmlAdapter(),
    "rails_html": RailsHtmlAdapter(),
    "spa": SpaNextAdapter(),
    "spa_next": SpaNextAdapter(),
    "legacy_embedded": LegacyEmbeddedAdapter(),
}


def get_adapter(ui_surface: str) -> GatewayAdapter:
    return REGISTRY.get(ui_surface, RailsHtmlAdapter())
