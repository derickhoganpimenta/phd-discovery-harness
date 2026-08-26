"""Shared browser launch helper for agent discovery."""

from __future__ import annotations

import os


def resolve_browser_channel(target: dict | None = None) -> str:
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
