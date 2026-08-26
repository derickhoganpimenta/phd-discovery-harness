"""Next.js / SPA gateway adapter."""

from __future__ import annotations

from adapters.base import GatewayAdapter


class SpaNextAdapter(GatewayAdapter):
    def list_row_selector(self) -> str:
        return "[data-testid='list-row'], table tbody tr, [role='row']"

    def form_field_prefix(self, resource: str) -> str:
        return f"{resource}."
