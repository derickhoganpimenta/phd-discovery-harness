"""Tests for API access logging."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

import access_log


class TestExtractSlug:
    def test_extracts_slug_from_api_path(self):
        assert access_log.extract_slug("/pilot-app/v1/members") == "pilot-app"

    def test_skips_health(self):
        assert access_log.extract_slug("/health") is None


class TestBuildMessage:
    def test_includes_cache_marker(self):
        message = access_log.build_message("GET", "/pilot-app/v1/members", 200, 12, cache_hit=True)
        assert "(cached)" in message


class TestPublishAccessLog:
    def test_skips_when_disabled(self, monkeypatch):
        monkeypatch.setenv("API_ACCESS_LOG_ENABLED", "false")
        access_log.publish_access_log("pilot-app", {"message": "test"})


class TestLogAccessRequest:
    @pytest.mark.asyncio
    async def test_publishes_for_slugged_requests(self, monkeypatch):
        published = []
        monkeypatch.setenv("API_ACCESS_LOG_ENABLED", "true")
        monkeypatch.setattr(access_log, "publish_access_log", lambda slug, log: published.append((slug, log)))

        request = MagicMock()
        request.url.path = "/pilot-app/v1/members"
        request.method = "GET"
        request.headers = {"authorization": "Bearer pilot-app:admin@example.com"}
        request.client.host = "127.0.0.1"
        request.state = MagicMock(cache_hit=False)

        async def call_next(_request):
            response = MagicMock()
            response.status_code = 200
            return response

        await access_log.log_access_request(request, call_next)

        assert published
        assert published[0][0] == "pilot-app"
        assert published[0][1]["http_status"] == 200

    @pytest.mark.asyncio
    async def test_skips_health_requests(self, monkeypatch):
        published = []
        monkeypatch.setenv("API_ACCESS_LOG_ENABLED", "true")
        monkeypatch.setattr(access_log, "publish_access_log", lambda slug, log: published.append(slug))

        request = MagicMock()
        request.url.path = "/health"

        async def call_next(_request):
            response = MagicMock()
            response.status_code = 200
            return response

        await access_log.log_access_request(request, call_next)
        assert published == []
