"""Shared browser launch helper for gateway runtime."""

from __future__ import annotations

import os

VALID_CHANNELS = {"chromium", "chrome"}


def normalize_browser_channel(value) -> str:
    if value is None or value == "":
        return os.environ.get("BROWSER_CHANNEL", "chromium")
    if isinstance(value, int):
        return "chrome" if value == 1 else "chromium"
    name = str(value).strip().lower()
    if name not in VALID_CHANNELS:
        raise ValueError("browser_channel must be chromium or chrome")
    return name


def resolve_browser_channel(target: dict | None = None, session: dict | None = None) -> str:
    if session and session.get("browser_channel"):
        return normalize_browser_channel(session["browser_channel"])
    if target and target.get("browser_channel") not in (None, ""):
        return normalize_browser_channel(target["browser_channel"])
    return normalize_browser_channel(None)


def _chrome_executable() -> str | None:
    candidates = [
        os.environ.get("CHROME_PATH"),
        "/opt/google/chrome/chrome",
        "/opt/chrome-for-testing/chrome",
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def _launch_kwargs(*, headless: bool) -> dict:
    kwargs = {"headless": headless}
    args = []
    if os.environ.get("PLAYWRIGHT_DISABLE_DEV_SHM", "").lower() in {"1", "true", "yes"}:
        args.append("--disable-dev-shm-usage")
    if os.environ.get("PLAYWRIGHT_NO_SANDBOX", "").lower() in {"1", "true", "yes"}:
        args.append("--no-sandbox")
    if args:
        kwargs["args"] = args
    return kwargs


def launch_browser(playwright, *, channel: str = "chromium", headless: bool = True):
    kwargs = _launch_kwargs(headless=headless)
    if channel == "chrome":
        executable = _chrome_executable()
        if executable:
            return playwright.chromium.launch(executable_path=executable, **kwargs)
        return playwright.chromium.launch(channel="chrome", **kwargs)
    return playwright.chromium.launch(**kwargs)
