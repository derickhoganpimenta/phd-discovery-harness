"""Browser exploration for discovery."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

from agent.access.detector import BlockDetection, classify
from agent.adapters.registry import get_adapter, resolve_surface
from agent.browser_launch import launch_browser, resolve_browser_channel
from agent.config_resolver import resolve_discovery_config
from agent.db import fetch_discovery_run, get_session, log_event, save_observation
from agent.explorer.network_capture import NetworkCapture
from agent.explorer.prober import probe_forms
from agent.explorer.workflows import run_detail_workflows, run_state_workflows, workflow_paths
from agent.http.forward_headers import forward_header_names, forward_headers_dict
from agent.inference.transition_builder import build_transitions
from agent.network import check_external_target_reachable, is_local_target


STORAGE = Path(os.environ.get("STORAGE_PATH", "/storage"))

UI_SURFACE_MAP = {0: "auto", 1: "server_html", 2: "spa_next", 3: "legacy_embedded"}

LOGIN_PATH_HINTS = ("/session/new", "/login", "/sign_in", "/users/sign_in")
LOGIN_BODY_HINTS = ("sign in", "log in", "invalid email or password", "password")


def allowed_host(url: str, target_url: str) -> bool:
    host = urlparse(url).hostname or ""
    target_host = urlparse(target_url).hostname or ""
    allowed = {target_host, "localhost", "host.docker.internal", "127.0.0.1"}
    return host in allowed or host.endswith(".localhost")


def rewrite_target_url(normalized_url: str) -> str:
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


def login_page_detected(page_url: str, body: str) -> bool:
    lower_url = page_url.lower()
    if any(hint in lower_url for hint in LOGIN_PATH_HINTS):
        return True
    lower_body = body.lower()[:3000]
    has_password = 'type="password"' in lower_body or "password" in lower_body
    has_login_hint = any(hint in lower_body for hint in LOGIN_BODY_HINTS)
    return has_password and has_login_hint


def still_on_login_page(url: str) -> bool:
    path = (urlparse(url).path or "").lower()
    return any(hint in path for hint in LOGIN_PATH_HINTS)


def submit_login_form(page, email: str, password: str) -> None:
    page.wait_for_selector('input[name="email"], input#email', timeout=15000)
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    page.fill('input[name="email"], input#email', email)
    page.fill('input[name="password"], input#password', password)
    page.click('input[type="submit"], button[type="submit"]')
    try:
        page.wait_for_url(lambda url: not still_on_login_page(url), timeout=15000)
    except Exception:
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass


def perform_login(page, run: dict, target_url: str) -> BlockDetection | None:
    login_url = resolve_login_url(target_url, run["target_login_url"])
    page.goto(login_url, wait_until="domcontentloaded")
    submit_login_form(page, run["target_login_email"], run["target_login_password"])

    after_login = page.inner_text("body")[:5000]
    if "invalid email or password" in after_login.lower():
        return BlockDetection(
            blocked=True,
            block_type="auth_failed",
            signals={"url": page.url},
            owner_message="Target credentials were rejected during login.",
        )

    return classify(page.url, None, page.title(), after_login)


def _observation(seq: int, page, path: str, list_state, ui_surface, capture, evidence_ref) -> dict:
    return {
        "schema_version": 2,
        "sequence": seq,
        "page_url": page.url,
        "action": {"type": "navigate", "target": path},
        "state_before": None,
        "state_after": {"list": list_state},
        "result": {"success": True},
        "state": {
            "title": page.title(),
            "headings": page.locator("h1, h2").all_inner_texts()[:5],
            "list": list_state,
            "ui_surface": ui_surface,
            "network": capture.snapshot(),
        },
        "evidence_ref": evidence_ref,
    }


def explore(run: dict, config=None) -> tuple[list[dict], BlockDetection | None]:
    config = config or resolve_discovery_config(run)
    target_url = rewrite_target_url(run["normalized_url"])
    headers = forward_headers_dict(run.get("target_forward_headers_json"))
    header_names = forward_header_names(run.get("target_forward_headers_json"))
    browser_channel = config.browser_channel
    exploration_level = int(run.get("exploration_level") or 2)

    network_block = check_external_target_reachable(run["normalized_url"])
    if network_block:
        return [], network_block

    observations: list[dict] = []
    evidence_dir = STORAGE / "discovery" / str(run["id"])
    evidence_dir.mkdir(parents=True, exist_ok=True)

    try:
        with sync_playwright() as p:
            browser = launch_browser(p, channel=browser_channel, headless=True)
            context = browser.new_context(user_agent=MODERN_UA, extra_http_headers=headers or None)
            page = context.new_page()
            capture = NetworkCapture()
            capture.attach(page)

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
                if "Executable doesn't exist" in str(exc) and browser_channel == "chrome":
                    raise RuntimeError(
                        "Google Chrome not installed in agent-worker; use Chromium or rebuild image with Chrome"
                    ) from exc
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

            if login_page_detected(page.url, body):
                if not target_auth_configured(run):
                    browser.close()
                    return observations, BlockDetection(
                        blocked=True,
                        block_type="auth_failed",
                        signals={"url": page.url, "reason": "login_required"},
                        owner_message="Target redirected to login but no credentials configured.",
                    )
            else:
                block = classify(page.url, status, title, body, dict(response.headers) if response else {})
                if block:
                    browser.close()
                    return observations, block

            surface_hint = UI_SURFACE_MAP.get(run.get("ui_surface_hint", 0), "auto")
            ui_surface = resolve_surface(page, surface_hint)
            adapter = get_adapter(ui_surface)
            if hasattr(adapter, "attach"):
                adapter.attach(page)

            with get_session() as session:
                log_event(
                    session,
                    run["id"],
                    "info",
                    "browser_launch",
                    f"Launching browser (channel={browser_channel})",
                    details_json=json.dumps({"browser_channel": browser_channel}),
                )
                if header_names:
                    log_event(
                        session,
                        run["id"],
                        "info",
                        "browser_launch",
                        f"Applied forward headers: {', '.join(header_names)}",
                        details_json=json.dumps({"browser_channel": browser_channel, "forward_header_names": header_names}),
                    )

            if target_auth_configured(run):
                block = perform_login(page, run, target_url)
                if block:
                    browser.close()
                    return observations, block
                if login_page_detected(page.url, page.inner_text("body")[:5000]):
                    browser.close()
                    return observations, BlockDetection(
                        blocked=True,
                        block_type="auth_failed",
                        signals={"url": page.url, "reason": "login_still_required"},
                        owner_message="Login did not establish a valid session.",
                    )
            elif login_page_detected(page.url, body):
                with get_session() as session:
                    log_event(session, run["id"], "warn", "login", "Login page detected without credentials")

            paths = workflow_paths(exploration_level=exploration_level)
            seq = 1
            for path in paths:
                try:
                    adapter.navigate_to(page, path, target_url)
                except Exception as exc:
                    with get_session() as session:
                        log_event(session, run["id"], "warn", "navigation", f"Failed to visit {path}: {exc}", page_url=urljoin(target_url, path))
                    continue

                shot = evidence_dir / f"{seq:03d}-{path.strip('/').replace('/', '-')}.png"
                page.screenshot(path=str(shot))
                list_state = adapter.extract_list(
                    page,
                    path,
                    base_url=target_url,
                    max_pages=config.max_list_pages,
                )
                obs = _observation(seq, page, path, list_state, ui_surface, capture, str(shot))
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

            for detail_obs in run_detail_workflows(page, adapter, target_url, exploration_level):
                detail_obs["schema_version"] = 2
                detail_obs["sequence"] = seq
                detail_obs.setdefault("result", {"success": True})
                detail_obs["state"].setdefault("ui_surface", ui_surface)
                observations.append(detail_obs)
                with get_session() as session:
                    save_observation(
                        session,
                        run["id"],
                        seq,
                        detail_obs["page_url"],
                        detail_obs["action"],
                        detail_obs["state"],
                        None,
                    )
                seq += 1

            for state_obs in run_state_workflows(
                page,
                target_url,
                exploration_level,
                allow_mutations=bool(run.get("allow_temp_record_probing")),
            ):
                state_obs["schema_version"] = 2
                state_obs["sequence"] = seq
                observations.append(state_obs)
                with get_session() as session:
                    save_observation(
                        session,
                        run["id"],
                        seq,
                        state_obs["page_url"],
                        state_obs["action"],
                        state_obs.get("state", {}),
                        None,
                    )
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

            if config.discovery_mode == "agent":
                from agent.explorer.agent_loop import run_agent_loop

                run["ui_surface"] = ui_surface
                trace = run_agent_loop(page, run, config, target_url)
                if trace:
                    with get_session() as session:
                        log_event(
                            session,
                            run["id"],
                            "info",
                            "agent_loop",
                            f"Agent loop completed with {len(trace)} tool steps",
                        )

            browser.close()
    except RuntimeError:
        raise
    except Exception as exc:
        if browser_channel == "chrome" and "chrome" in str(exc).lower():
            raise RuntimeError(
                "Google Chrome not installed in agent-worker; use Chromium or rebuild image with Chrome"
            ) from exc
        raise

    run["transitions"] = build_transitions(observations)
    return observations, None


def run_exploration(run_id: int) -> tuple[list[dict], BlockDetection | None]:
    with get_session() as session:
        run = fetch_discovery_run(session, run_id)
        if not run:
            raise ValueError(f"Discovery run {run_id} not found")
        config = resolve_discovery_config(run)
        log_event(
            session,
            run_id,
            "info",
            "login",
            f"Starting browser exploration (mode={config.discovery_mode}, browser={config.browser_channel}, level={run.get('exploration_level', 2)})",
            details_json=json.dumps(
                {
                    "discovery_mode": config.discovery_mode,
                    "inference_source": config.inference_source,
                    "llm_model": config.llm.model if config.llm else None,
                    "max_list_pages": config.max_list_pages,
                    "exploration_level": run.get("exploration_level", 2),
                }
            ),
        )

    observations, block = explore(run, config)
    return observations, block
