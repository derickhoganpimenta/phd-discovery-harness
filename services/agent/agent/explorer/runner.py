"""Browser exploration for discovery."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

from agent.access.detector import BlockDetection, classify
from agent.db import get_session, log_event, save_observation
from agent.explorer.list_analyzer import analyze_list_page
from agent.explorer.prober import probe_forms
from agent.network import check_external_target_reachable, is_local_target


STORAGE = Path(os.environ.get("STORAGE_PATH", "/storage"))


def allowed_host(url: str, target_url: str) -> bool:
    host = urlparse(url).hostname or ""
    target_host = urlparse(target_url).hostname or ""
    allowed = {target_host, "localhost", "host.docker.internal", "127.0.0.1"}
    return host in allowed or host.endswith(".localhost")


def rewrite_target_url(normalized_url: str) -> str:
    """Map localhost targets to host.docker.internal when running in Docker."""
    parsed = urlparse(normalized_url)
    if parsed.hostname in ("localhost", "127.0.0.1"):
        netloc = f"host.docker.internal:{parsed.port or 80}"
        return parsed._replace(netloc=netloc).geturl()
    return normalized_url


MODERN_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def target_auth_configured(run: dict) -> bool:
    return bool(run.get("target_login_email") and run.get("target_login_password") and run.get("target_login_url"))


def resolve_login_url(target_url: str, login_url: str) -> str:
    if login_url.startswith("http://") or login_url.startswith("https://"):
        return rewrite_target_url(login_url)
    return urljoin(target_url, login_url)


def perform_login(page, run: dict, target_url: str) -> BlockDetection | None:
    login_url = resolve_login_url(target_url, run["target_login_url"])
    page.goto(login_url, wait_until="domcontentloaded")
    page.fill('input[name="email"], input#email', run["target_login_email"])
    page.fill('input[name="password"], input#password', run["target_login_password"])
    page.click('input[type="submit"], button[type="submit"]')
    page.wait_for_load_state("networkidle", timeout=15000)

    after_login = page.inner_text("body")[:5000]
    if "invalid email or password" in after_login.lower():
        return BlockDetection(
            blocked=True,
            block_type="auth_failed",
            signals={"url": page.url},
            owner_message="Target credentials were rejected during login.",
        )

    return classify(page.url, None, page.title(), after_login)


def explore(run: dict) -> tuple[list[dict], BlockDetection | None]:
    target_url = rewrite_target_url(run["normalized_url"])

    network_block = check_external_target_reachable(run["normalized_url"])
    if network_block:
        return [], network_block

    observations: list[dict] = []
    evidence_dir = STORAGE / "discovery" / str(run["id"])
    evidence_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=MODERN_UA)
        page = context.new_page()

        def route_handler(route):
            if not allowed_host(route.request.url, target_url):
                route.abort()
            else:
                route.continue_()

        page.route("**/*", route_handler)

        try:
            response = page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
        except Exception as exc:
            browser.close()
            if is_local_target(run["normalized_url"]):
                raise
            return [], BlockDetection(
                blocked=True,
                block_type="timeout",
                signals={"url": target_url, "error": str(exc)},
                owner_message=(
                    f"Timed out opening {target_url}. "
                    "External sites may block headless browsers (Cloudflare) or load slowly."
                ),
            )

        status = response.status if response else None
        title = page.title()
        body = page.inner_text("body")[:5000]
        screenshot = evidence_dir / "001-landing.png"
        page.screenshot(path=str(screenshot))

        block = classify(page.url, status, title, body, dict(response.headers) if response else {})
        if block:
            browser.close()
            return observations, block

        if target_auth_configured(run):
            block = perform_login(page, run, target_url)
            if block:
                browser.close()
                return observations, block
        else:
            with get_session() as session:
                log_event(session, run["id"], "info", "login", "Skipping login (no target credentials configured)")

        paths = ["/members", "/class_sessions", "/memberships", "/notification_logs"]
        seq = 1
        for path in paths:
            url = urljoin(target_url, path)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=15000)
            except Exception as exc:
                with get_session() as session:
                    log_event(session, run["id"], "warn", "navigation", f"Failed to visit {path}: {exc}", page_url=url)
                continue

            shot = evidence_dir / f"{seq:03d}-{path.strip('/').replace('/', '-')}.png"
            page.screenshot(path=str(shot))
            obs = {
                "sequence": seq,
                "page_url": page.url,
                "action": {"type": "navigate", "target": path},
                "state": {
                    "title": page.title(),
                    "headings": page.locator("h1, h2").all_inner_texts()[:5],
                    "list": analyze_list_page(page, path),
                },
                "evidence_ref": str(shot),
            }
            observations.append(obs)
            with get_session() as session:
                save_observation(
                    session,
                    run["id"],
                    seq,
                    obs["page_url"],
                    obs["action"],
                    obs["state"],
                    obs["evidence_ref"],
                )
                log_event(session, run["id"], "info", "navigation", f"Visited {path}", page_url=page.url)
            seq += 1

        probe_observations, seq = probe_forms(page, run, target_url, seq)
        for obs in probe_observations:
            observations.append(obs)
            with get_session() as session:
                save_observation(
                    session,
                    run["id"],
                    obs["sequence"],
                    obs["page_url"],
                    obs["action"],
                    obs["state"],
                    None,
                )

        browser.close()

    return observations, None


def run_exploration(run_id: int) -> tuple[list[dict], BlockDetection | None]:
    with get_session() as session:
        from agent.db import fetch_discovery_run

        run = fetch_discovery_run(session, run_id)
        if not run:
            raise ValueError(f"Discovery run {run_id} not found")
        log_event(session, run_id, "info", "login", "Starting browser exploration")

    observations, block = explore(run)
    return observations, block
