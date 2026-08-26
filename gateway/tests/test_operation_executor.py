"""Tests for operation_executor routing and helpers."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

import operation_executor
from browser_adapter import SESSIONS


@pytest.fixture(autouse=True)
def mock_get_target(monkeypatch):
    monkeypatch.setattr(operation_executor, "get_target", lambda _slug: None)


class TestExecuteOperation:
    def setup_method(self):
        SESSIONS.clear()
        SESSIONS["pilot:admin@example.com"] = {
            "base_url": "http://host.docker.internal:3000",
            "cookies": [],
        }

    def test_routes_unknown_operation(self):
        with pytest.raises(ValueError, match="Unsupported operation"):
            operation_executor.execute_operation("pilot:admin@example.com", "GET", "widgets/1")

    def test_list_members_delegates_to_scraper(self, monkeypatch):
        monkeypatch.setattr(
            operation_executor,
            "_with_page",
            lambda _token, callback: callback(MagicMock(), "http://host.docker.internal:3000"),
        )
        monkeypatch.setattr(
            operation_executor,
            "_scrape_table",
            lambda _page, _url, resource_prefix=None: [
                {"id": 1, "raw": "Alice alice@example.com", "name": "Alice", "url": "/members/1"}
            ],
        )

        payload = operation_executor.execute_operation("pilot:admin@example.com", "GET", "members")
        assert payload["count"] == 1
        assert payload["members"][0]["id"] == 1

    def test_create_member_maps_body_fields(self, monkeypatch):
        page = MagicMock()
        filled = {}

        def _fill(page_obj, mapping):
            filled.update(mapping)

        monkeypatch.setattr(
            operation_executor,
            "_with_page",
            lambda _token, callback: callback(page, "http://host.docker.internal:3000"),
        )
        monkeypatch.setattr(operation_executor, "_fill_named_fields", _fill)
        monkeypatch.setattr(operation_executor, "_submit_form", lambda _page: {"submitted": True, "ok": True, "http_status": 302})

        operation_executor.execute_operation(
            "pilot:admin@example.com",
            "POST",
            "members",
            body={"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"},
        )
        assert filled["member[first_name]"] == "Ada"
        assert filled["member[email]"] == "ada@example.com"

    def test_spa_create_member_uses_json_backend(self, monkeypatch):
        captured = {}

        def fake_network(token, op, query=None, body=None):
            captured["op"] = op
            captured["body"] = body
            return {"id": 99, "email": body["email"]}

        monkeypatch.setattr(
            operation_executor,
            "get_target",
            lambda _slug: {"runtime_manifest": {"ui_profile": "spa_next", "operations": {}}},
        )
        monkeypatch.setattr(operation_executor, "execute_network_operation", fake_network)

        payload = operation_executor.execute_operation(
            "pilot:admin@example.com",
            "POST",
            "members",
            body={"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"},
        )
        assert payload["id"] == 99
        assert captured["op"]["networkDiscovery"]["target_path"] == "/api/members"
        assert captured["body"]["email"] == "ada@example.com"
