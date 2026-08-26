"""Tests for overlaying decrypted secrets from the platform internal API."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from agent.db import overlay_platform_secrets


def test_overlay_replaces_encrypted_login_fields(monkeypatch):
    monkeypatch.setenv("PLATFORM_URL", "http://platform:4000")
    monkeypatch.setenv("INTERNAL_API_TOKEN", "dev-internal-token")
    payload = {
        "target_login_email": "operator@pilot.local",
        "target_login_password": "password123",
        "target_login_url": "http://host.docker.internal:3001/session/new",
    }
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode()
    response.__enter__.return_value = response
    response.__exit__.return_value = False

    run = {
        "id": 42,
        "target_login_email": '{"p":"cipher"}',
        "target_login_password": '{"p":"cipher"}',
        "target_login_url": "http://host.docker.internal:3001/session/new",
    }
    with patch("agent.db.urllib.request.urlopen", return_value=response):
        overlaid = overlay_platform_secrets(run)

    assert overlaid["target_login_email"] == "operator@pilot.local"
    assert overlaid["target_login_password"] == "password123"


def test_overlay_skips_without_platform_url(monkeypatch):
    monkeypatch.delenv("PLATFORM_URL", raising=False)
    run = {"id": 1, "target_login_password": '{"p":"cipher"}'}
    assert overlay_platform_secrets(run)["target_login_password"] == '{"p":"cipher"}'
