"""Rails HTML/Turbo gateway adapter."""

from __future__ import annotations

from adapters.base import GatewayAdapter


class RailsHtmlAdapter(GatewayAdapter):
    def list_row_selector(self) -> str:
        return "table tbody tr"

    def form_field_prefix(self, resource: str) -> str:
        return f"{resource}["
