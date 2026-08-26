"""Shared pytest fixtures for gateway tests."""

from __future__ import annotations

import os
import sys
from unittest.mock import MagicMock

import fakeredis
import pytest

# Disable Kafka listener before importing the FastAPI app.
os.environ.setdefault("KAFKA_RELOAD_ENABLED", "false")

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import config_loader
import main
import operation_executor
from browser_adapter import SESSIONS


@pytest.fixture(autouse=True)
def disable_access_log_publish(monkeypatch):
    monkeypatch.setenv("API_ACCESS_LOG_ENABLED", "false")


@pytest.fixture(autouse=True)
def clear_target_cache():
    config_loader.get_target.cache_clear()
    yield
    config_loader.get_target.cache_clear()


@pytest.fixture(autouse=True)
def clear_sessions():
    SESSIONS.clear()
    yield
    SESSIONS.clear()


@pytest.fixture
def fake_redis(monkeypatch):
    client = fakeredis.FakeRedis(decode_responses=False)
    monkeypatch.setattr(main, "redis_client", client)
    return client


@pytest.fixture
def client(fake_redis):
    from fastapi.testclient import TestClient

    return TestClient(main.app)


@pytest.fixture
def sample_target():
    return {
        "slug": "pilot-app",
        "normalized_url": "http://localhost:3000",
        "target_login_email": "admin@example.com",
        "target_login_password": "secret",
        "target_login_url": "http://localhost:3000/session/new",
        "access_mode": 0,
        "custom_api_host": None,
        "dns_verified_at": None,
        "status": 2,
        "openapi_spec": {
            "openapi": "3.0.0",
            "info": {"title": "Pilot API", "version": "1.0.0"},
            "paths": {},
        },
        "runtime_manifest": {"adapter": "browser"},
    }


@pytest.fixture
def mock_get_target(monkeypatch, sample_target):
    def _mock(slug: str):
        if slug == sample_target["slug"]:
            return sample_target.copy()
        return None

    monkeypatch.setattr(main, "get_target", _mock)
    monkeypatch.setattr(config_loader, "get_target", _mock)
    monkeypatch.setattr(operation_executor, "get_target", _mock)
    return _mock


@pytest.fixture
def mock_browser(monkeypatch, sample_target):
    def _login(slug, target, email=None, password=None, browser_channel=None):
        if (
            target.get("target_login_email")
            and target.get("target_login_password")
            and target.get("target_login_url")
            and not (email and password)
        ):
            raise ValueError("email and password are required for this target")
        resolved_email = email or "admin@example.com"
        token = f"{slug}:{resolved_email}"
        if browser_channel:
            token = f"{token}:{browser_channel}"
        SESSIONS[token] = {
            "cookies": [],
            "base_url": target["normalized_url"],
            "browser_channel": browser_channel or "chromium",
        }
        return token

    def _execute(token, method, rel_path, *, query=None, body=None):
        if method.upper() == "GET" and rel_path == "members":
            return {
                "members": [{"raw": "Alice Johnson alice@example.com"}, {"raw": "Bob Smith bob@example.com"}],
                "count": 2,
            }
        if method.upper() == "GET" and rel_path == "class_sessions":
            return {"class_sessions": [{"raw": "Yoga Class"}], "count": 1}
        raise ValueError(f"Unsupported operation: {method} /{rel_path}")

    login = MagicMock(side_effect=_login)
    execute = MagicMock(side_effect=_execute)
    monkeypatch.setattr(main, "login_target", login)
    monkeypatch.setattr(main, "execute_operation", execute)
    return {"login": login, "execute": execute}


@pytest.fixture
def session_headers(client, mock_get_target, mock_browser, sample_target):
    response = client.post(
        f"/{sample_target['slug']}/v1/session",
        json={"email": "admin@example.com", "password": "secret"},
    )
    token = response.json()["token"]
    return {"Authorization": f"Bearer {token}"}
