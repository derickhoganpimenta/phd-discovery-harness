"""Tests for FastAPI gateway endpoints."""

from __future__ import annotations

import json

import pytest
from fastapi import HTTPException

import main
from browser_adapter import SESSIONS
from errors import InvalidTargetCredentials


class TestHealth:
    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestOpenApi:
    def test_openapi_json_returns_spec(self, client, mock_get_target, sample_target):
        response = client.get(f"/{sample_target['slug']}/openapi.json")
        assert response.status_code == 200
        assert response.json()["info"]["title"] == "Pilot API"

    def test_openapi_json_404_for_unknown_slug(self, client, mock_get_target):
        response = client.get("/unknown-slug/openapi.json")
        assert response.status_code == 404

    def test_openapi_json_404_when_spec_missing(self, client, monkeypatch, sample_target):
        target = sample_target.copy()
        target["openapi_spec"] = None

        def _mock(slug):
            return target if slug == target["slug"] else None

        monkeypatch.setattr(main, "get_target", _mock)
        response = client.get(f"/{target['slug']}/openapi.json")
        assert response.status_code == 404

    def test_swagger_docs_returns_html(self, client, mock_get_target, sample_target):
        response = client.get(f"/{sample_target['slug']}/docs")
        assert response.status_code == 200
        assert "swagger-ui" in response.text.lower()

    def test_postman_json_returns_collection(self, client, monkeypatch, sample_target):
        target = sample_target.copy()
        target["runtime_manifest"] = {
            "postman_collection": {
                "info": {
                    "name": "Pilot API",
                    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
                },
                "item": [],
            }
        }
        monkeypatch.setattr(main, "get_target", lambda slug: target if slug == target["slug"] else None)

        response = client.get(f"/{target['slug']}/postman.json")
        assert response.status_code == 200
        assert response.json()["info"]["name"] == "Pilot API"

    def test_postman_json_404_when_missing(self, client, mock_get_target, sample_target):
        response = client.get(f"/{sample_target['slug']}/postman.json")
        assert response.status_code == 404


class TestVerifyPlatformKey:
    def test_target_auth_mode_allows_missing_header(self):
        main.verify_platform_key({"access_mode": 0}, None)

    def test_restricted_mode_requires_api_key(self):
        with pytest.raises(HTTPException) as exc:
            main.verify_platform_key({"access_mode": 1}, None)
        assert exc.value.status_code == 401

    def test_restricted_mode_accepts_api_key(self):
        main.verify_platform_key({"access_mode": 1}, "test-key")


class TestCreateSession:
    def test_create_session_returns_token(self, client, mock_get_target, mock_browser, sample_target):
        response = client.post(
            f"/{sample_target['slug']}/v1/session",
            json={"email": "admin@example.com", "password": "secret"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["type"] == "target_session"
        assert body["token"] == "pilot-app:admin@example.com"
        assert body["browser_channel"] == "chromium"
        mock_browser["login"].assert_called_once()

    def test_create_session_404_for_unknown_slug(self, client, mock_get_target):
        response = client.post("/missing/v1/session", json={})
        assert response.status_code == 404

    def test_create_session_requires_api_key_in_restricted_mode(self, client, monkeypatch, sample_target):
        target = sample_target.copy()
        target["access_mode"] = 1

        monkeypatch.setattr(main, "get_target", lambda slug: target if slug == target["slug"] else None)
        response = client.post(f"/{target['slug']}/v1/session", json={})
        assert response.status_code == 401

    def test_create_session_accepts_platform_api_key(self, client, monkeypatch, mock_browser, sample_target):
        target = sample_target.copy()
        target["access_mode"] = 1

        monkeypatch.setattr(main, "get_target", lambda slug: target if slug == target["slug"] else None)
        response = client.post(
            f"/{target['slug']}/v1/session",
            json={"email": "admin@example.com", "password": "secret"},
            headers={"X-Platform-Api-Key": "platform-key"},
        )
        assert response.status_code == 200

    def test_create_session_requires_credentials_when_target_has_login(self, client, mock_get_target, mock_browser, sample_target):
        response = client.post(f"/{sample_target['slug']}/v1/session", json={})
        assert response.status_code == 400

    def test_create_session_rejects_invalid_credentials(self, client, mock_get_target, monkeypatch, sample_target):
        def _reject(*_args, **_kwargs):
            raise InvalidTargetCredentials("Invalid credentials")

        monkeypatch.setattr(main, "login_target", _reject)
        response = client.post(
            f"/{sample_target['slug']}/v1/session",
            json={"email": "admin@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401
        assert "invalid credentials" in response.json()["detail"].lower()
        assert SESSIONS == {}

    def test_create_session_honors_browser_channel(self, client, mock_get_target, mock_browser, sample_target):
        response = client.post(
            f"/{sample_target['slug']}/v1/session",
            json={"email": "admin@example.com", "password": "secret", "browser_channel": "chrome"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["token"] == "pilot-app:admin@example.com:chrome"
        assert body["browser_channel"] == "chrome"
        mock_browser["login"].assert_called_once()
        assert mock_browser["login"].call_args.kwargs["browser_channel"] == "chrome"


class TestListMembers:
    def test_list_members_requires_session(self, client, mock_get_target, sample_target):
        response = client.get(f"/{sample_target['slug']}/v1/members")
        assert response.status_code == 401
        assert "session" in response.json()["detail"].lower()

    def test_list_members_returns_payload(self, client, mock_get_target, mock_browser, sample_target, session_headers):
        response = client.get(f"/{sample_target['slug']}/v1/members", headers=session_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 2
        assert len(body["members"]) == 2

    def test_list_members_uses_cache(self, client, mock_get_target, mock_browser, sample_target, fake_redis, session_headers):
        slug = sample_target["slug"]
        client.get(f"/{slug}/v1/members", headers=session_headers)
        client.get(f"/{slug}/v1/members", headers=session_headers)
        mock_browser["execute"].assert_called_once()

    def test_list_members_serves_cached_response(self, client, mock_get_target, sample_target, fake_redis, session_headers):
        slug = sample_target["slug"]
        token = session_headers["Authorization"].removeprefix("Bearer ")
        cached = {"members": [{"raw": "cached row"}], "count": 1}
        fake_redis.setex(f"cache:{slug}:GET:members:{token}:{{}}:{{}}", 30, json.dumps(cached))
        response = client.get(f"/{slug}/v1/members", headers=session_headers)
        assert response.status_code == 200
        assert response.json() == cached

    def test_list_members_404_for_unknown_slug(self, client, mock_get_target):
        response = client.get("/missing/v1/members", headers={"Authorization": "Bearer missing:token"})
        assert response.status_code == 404

    def test_list_members_requires_api_key_in_restricted_mode(self, client, monkeypatch, sample_target, session_headers):
        target = sample_target.copy()
        target["access_mode"] = 2

        monkeypatch.setattr(main, "get_target", lambda slug: target if slug == target["slug"] else None)
        response = client.get(f"/{target['slug']}/v1/members", headers=session_headers)
        assert response.status_code == 401

    def test_list_members_rate_limited(self, client, mock_get_target, mock_browser, sample_target, monkeypatch, session_headers):
        monkeypatch.setattr(main, "rate_limit", lambda *_args, **_kwargs: (_ for _ in ()).throw(
            HTTPException(status_code=429, detail="Rate limit exceeded")
        ))
        response = client.get(f"/{sample_target['slug']}/v1/members", headers=session_headers)
        assert response.status_code == 429


class TestClassSessions:
    def test_list_class_sessions_returns_payload(self, client, mock_get_target, mock_browser, sample_target, session_headers):
        response = client.get(f"/{sample_target['slug']}/v1/class_sessions", headers=session_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 1
        assert len(body["class_sessions"]) == 1


class TestUnsupportedOperations:
    def test_unknown_operation_returns_404(self, client, mock_get_target, session_headers, sample_target):
        response = client.get(f"/{sample_target['slug']}/v1/widgets/42", headers=session_headers)
        assert response.status_code == 404
        assert "unsupported operation" in response.json()["detail"].lower()

    def test_unknown_operation_requires_session(self, client, mock_get_target, sample_target):
        response = client.get(f"/{sample_target['slug']}/v1/widgets/42")
        assert response.status_code == 401
