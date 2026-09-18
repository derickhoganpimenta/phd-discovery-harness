"""Tests for gateway browser launch helper."""

from __future__ import annotations

from unittest.mock import MagicMock

from browser_launch import launch_browser, resolve_browser_channel


def test_resolve_browser_channel_prefers_session():
    assert resolve_browser_channel(
        target={"browser_channel": 0},
        session={"browser_channel": "chrome"},
    ) == "chrome"


def test_resolve_browser_channel_from_target_int():
    assert resolve_browser_channel({"browser_channel": 1}) == "chrome"
    assert resolve_browser_channel({"browser_channel": 0}) == "chromium"


def test_launch_browser_chromium():
    playwright = MagicMock()
    launch_browser(playwright, channel="chromium", headless=True)
    playwright.chromium.launch.assert_called_once_with(headless=True)


def test_launch_browser_chrome(monkeypatch):
    monkeypatch.setattr("browser_launch._chrome_executable", lambda: None)
    playwright = MagicMock()
    launch_browser(playwright, channel="chrome", headless=True)
    playwright.chromium.launch.assert_called_once_with(channel="chrome", headless=True)


def test_launch_browser_chrome_uses_installed_binary(monkeypatch):
    monkeypatch.setattr("browser_launch._chrome_executable", lambda: "/opt/google/chrome/chrome")
    playwright = MagicMock()
    launch_browser(playwright, channel="chrome", headless=True)
    playwright.chromium.launch.assert_called_once_with(
        executable_path="/opt/google/chrome/chrome",
        headless=True,
    )


def test_launch_browser_adds_docker_flags(monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_DISABLE_DEV_SHM", "true")
    monkeypatch.setenv("PLAYWRIGHT_NO_SANDBOX", "true")
    playwright = MagicMock()
    launch_browser(playwright, channel="chromium", headless=True)
    playwright.chromium.launch.assert_called_once_with(
        headless=True,
        args=["--disable-dev-shm-usage", "--no-sandbox"],
    )
