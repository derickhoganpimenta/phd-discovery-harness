"""Tests for browser_adapter module."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

import browser_adapter
from browser_adapter import login_target, rewrite_url


class TestRewriteUrl:
    def test_rewrites_localhost(self):
        assert rewrite_url("http://localhost:3000/path") == "http://host.docker.internal:3000/path"

    def test_rewrites_127_0_0_1(self):
        assert rewrite_url("http://127.0.0.1:8080") == "http://host.docker.internal:8080"

    def test_leaves_other_hosts_unchanged(self):
        url = "https://example.com/app"
        assert rewrite_url(url) == url


class TestLoginTarget:
    def test_stores_session_and_returns_token(self, monkeypatch):
        browser_adapter.SESSIONS.clear()
        page = MagicMock()
        context = MagicMock()
        context.cookies.return_value = [{"name": "session", "value": "abc"}]
        context.new_page.return_value = page
        browser = MagicMock()
        browser.new_context.return_value = context
        playwright = MagicMock()
        playwright_cm = MagicMock()
        playwright_cm.__enter__.return_value = playwright
        monkeypatch.setattr(browser_adapter, "sync_playwright", lambda: playwright_cm)
        monkeypatch.setattr(
            browser_adapter,
            "launch_browser",
            lambda _p, channel="chromium", headless=True: browser,
        )

        target = {
            "normalized_url": "http://localhost:3000",
            "target_login_email": "admin@example.com",
            "target_login_password": "secret",
            "target_login_url": "http://localhost:3000/session/new",
            "browser_channel": 0,
        }
        token = login_target("pilot", target, email="admin@example.com", password="secret")
        assert token == "pilot:admin@example.com"
        assert browser_adapter.SESSIONS[token]["base_url"] == "http://host.docker.internal:3000"
        assert browser_adapter.SESSIONS[token]["browser_channel"] == "chromium"
        page.fill.assert_any_call('input[name="email"], input#email', "admin@example.com")
        page.click.assert_called_once()

    def test_stores_chrome_channel_in_session(self, monkeypatch):
        browser_adapter.SESSIONS.clear()
        page = MagicMock()
        context = MagicMock()
        context.cookies.return_value = []
        context.new_page.return_value = page
        browser = MagicMock()
        browser.new_context.return_value = context
        playwright = MagicMock()
        playwright_cm = MagicMock()
        playwright_cm.__enter__.return_value = playwright
        launched = {}

        def fake_launch(_p, channel="chromium", headless=True):
            launched["channel"] = channel
            return browser

        monkeypatch.setattr(browser_adapter, "sync_playwright", lambda: playwright_cm)
        monkeypatch.setattr(browser_adapter, "launch_browser", fake_launch)

        target = {
            "normalized_url": "http://localhost:3000",
            "target_login_email": "admin@example.com",
            "target_login_password": "secret",
            "target_login_url": "http://localhost:3000/session/new",
            "browser_channel": 1,
        }
        token = login_target("pilot", target, email="admin@example.com", password="secret")
        assert launched["channel"] == "chrome"
        assert browser_adapter.SESSIONS[token]["browser_channel"] == "chrome"

    def test_runtime_browser_channel_overrides_target(self, monkeypatch):
        browser_adapter.SESSIONS.clear()
        page = MagicMock()
        context = MagicMock()
        context.cookies.return_value = []
        context.new_page.return_value = page
        browser = MagicMock()
        browser.new_context.return_value = context
        playwright = MagicMock()
        playwright_cm = MagicMock()
        playwright_cm.__enter__.return_value = playwright
        launched = {}

        def fake_launch(_p, channel="chromium", headless=True):
            launched["channel"] = channel
            return browser

        monkeypatch.setattr(browser_adapter, "sync_playwright", lambda: playwright_cm)
        monkeypatch.setattr(browser_adapter, "launch_browser", fake_launch)

        target = {
            "normalized_url": "http://localhost:3000",
            "target_login_email": "admin@example.com",
            "target_login_password": "secret",
            "target_login_url": "http://localhost:3000/session/new",
            "browser_channel": 0,
        }
        token = login_target(
            "pilot",
            target,
            email="admin@example.com",
            password="secret",
            browser_channel="chrome",
        )
        assert token == "pilot:admin@example.com:chrome"
        assert launched["channel"] == "chrome"
        assert browser_adapter.SESSIONS[token]["browser_channel"] == "chrome"

    def test_raises_without_runtime_credentials(self):
        browser_adapter.SESSIONS.clear()
        target = {
            "normalized_url": "http://localhost:3000",
            "target_login_email": "admin@example.com",
            "target_login_password": "secret",
            "target_login_url": "http://localhost:3000/session/new",
        }
        with pytest.raises(ValueError, match="email and password"):
            login_target("pilot", target)

    def test_uses_anonymous_session_without_credentials(self, monkeypatch):
        browser_adapter.SESSIONS.clear()
        target = {"normalized_url": "http://localhost:3000"}
        token = login_target("pilot", target)
        assert token == "pilot:anonymous"
        assert browser_adapter.SESSIONS[token]["anonymous"] is True
