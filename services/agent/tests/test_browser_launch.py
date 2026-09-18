"""Tests for browser launch helper."""

from unittest.mock import MagicMock

from agent.browser_launch import launch_browser, resolve_browser_channel


def test_resolve_browser_channel_from_int():
    assert resolve_browser_channel({"browser_channel": 1}) == "chrome"
    assert resolve_browser_channel({"browser_channel": 0}) == "chromium"


def test_resolve_browser_channel_from_string():
    assert resolve_browser_channel({"browser_channel": "chrome"}) == "chrome"
    assert resolve_browser_channel({"browser_channel": "chromium"}) == "chromium"


def test_resolve_browser_channel_env_fallback(monkeypatch):
    monkeypatch.delenv("BROWSER_CHANNEL", raising=False)
    assert resolve_browser_channel(None) == "chromium"
    monkeypatch.setenv("BROWSER_CHANNEL", "chrome")
    assert resolve_browser_channel(None) == "chrome"


def test_launch_browser_chromium():
    playwright = MagicMock()
    launch_browser(playwright, channel="chromium", headless=True)
    playwright.chromium.launch.assert_called_once_with(headless=True)


def test_launch_browser_chrome(monkeypatch):
    monkeypatch.setattr("agent.browser_launch._chrome_executable", lambda: None)
    playwright = MagicMock()
    launch_browser(playwright, channel="chrome", headless=True)
    playwright.chromium.launch.assert_called_once_with(channel="chrome", headless=True)


def test_launch_browser_chrome_uses_installed_binary(monkeypatch):
    monkeypatch.setattr("agent.browser_launch._chrome_executable", lambda: "/opt/google/chrome/chrome")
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
