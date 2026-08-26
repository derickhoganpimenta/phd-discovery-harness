"""Tests for config_loader module."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import config_loader
from config_loader import get_target, invalidate_cache


class TestGetTarget:
    def test_returns_none_when_not_found(self, monkeypatch):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.mappings.return_value.first.return_value = None
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        monkeypatch.setattr(config_loader, "engine", mock_engine)

        assert get_target("missing") is None

    def test_parses_json_string_fields(self, monkeypatch):
        row = {
            "slug": "pilot",
            "normalized_url": "http://localhost:3000",
            "openapi_spec": json.dumps({"openapi": "3.0.0"}),
            "runtime_manifest": json.dumps({"adapter": "browser"}),
        }
        mock_conn = MagicMock()
        mock_conn.execute.return_value.mappings.return_value.first.return_value = row
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        monkeypatch.setattr(config_loader, "engine", mock_engine)

        result = get_target("pilot")
        assert result["openapi_spec"]["openapi"] == "3.0.0"
        assert result["runtime_manifest"]["adapter"] == "browser"

    def test_caches_results(self, monkeypatch):
        row = {"slug": "pilot", "openapi_spec": {"openapi": "3.0.0"}, "runtime_manifest": {}}
        mock_conn = MagicMock()
        mock_conn.execute.return_value.mappings.return_value.first.return_value = row
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        monkeypatch.setattr(config_loader, "engine", mock_engine)

        get_target("pilot")
        get_target("pilot")
        assert mock_conn.execute.call_count == 1


class TestInvalidateCache:
    def test_clears_lru_cache(self, monkeypatch):
        row = {"slug": "pilot", "openapi_spec": {}, "runtime_manifest": {}}
        mock_conn = MagicMock()
        mock_conn.execute.return_value.mappings.return_value.first.return_value = row
        mock_engine = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        monkeypatch.setattr(config_loader, "engine", mock_engine)

        get_target("pilot")
        invalidate_cache("pilot")
        get_target("pilot")
        assert mock_conn.execute.call_count == 2
