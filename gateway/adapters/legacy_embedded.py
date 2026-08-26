"""Legacy embedded UI gateway adapter."""

from __future__ import annotations

from adapters.base import GatewayAdapter


class LegacyEmbeddedAdapter(GatewayAdapter):
    def list_row_selector(self) -> str:
        return "iframe table tbody tr, table tbody tr"

    def form_field_prefix(self, resource: str) -> str:
        return resource
