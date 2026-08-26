"""Base gateway UI adapter."""

from __future__ import annotations

from abc import ABC, abstractmethod


class GatewayAdapter(ABC):
    @abstractmethod
    def list_row_selector(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def form_field_prefix(self, resource: str) -> str:
        raise NotImplementedError

    def normalize_list_path(self, path: str) -> str:
        return path
