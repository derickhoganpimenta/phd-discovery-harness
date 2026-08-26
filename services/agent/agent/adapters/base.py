"""UI adapter protocol for heterogeneous surfaces."""

from __future__ import annotations

from typing import Protocol


class UIAdapter(Protocol):
    def extract_list(self, page, path: str, *, base_url: str | None = None) -> dict: ...

    def navigate_to(self, page, target: str, base_url: str) -> None: ...

    def perform_action(self, page, action: dict) -> dict: ...
