"""Shared browser launch helper for gateway runtime."""

from __future__ import annotations

import os


def resolve_browser_channel(target: dict | None = None, session: dict | None = None) -> str:
    if session and session.get("browser_channel"):
        return session["browser_channel"]
    if target and target.get("browser_channel"):
        channel = target["browser_channel"]
        if isinstance(channel, int):
            return "chrome" if channel == 1 else "chromium"
        return str(channel)
    return os.environ.get("BROWSER_CHANNEL", "chromium")


def launch_browser(playwright, *, channel: str = "chromium", headless: bool = True):
    if channel == "chrome":
        return playwright.chromium.launch(channel="chrome", headless=headless)
    return playwright.chromium.launch(headless=headless)
