"""Multi-page workflow definitions for reliable exploration."""

from __future__ import annotations

import re
from urllib.parse import urljoin

DEFAULT_WORKFLOW_PATHS = [
    "/members",
    "/class_sessions",
    "/memberships",
    "/notification_logs",
]

DETAIL_WORKFLOWS = [
    {"list": "/members", "detail_pattern": "/members/{id}", "max_details": 1},
    {"list": "/class_sessions", "detail_pattern": "/class_sessions/{id}", "max_details": 1},
]

STATE_WORKFLOWS = [
    {
        "name": "membership_suspend",
        "operation": "membership.suspend",
        "entity": "Membership",
        "steps": [
            {"type": "list_detail", "list": "/memberships", "link_pattern": r"/memberships/\d+"},
            {"type": "click", "selector": 'a[href*="suspend"], button:has-text("Suspend")'},
            {"type": "fill", "fields": {"reason": "Harness discovery probe"}},
            {"type": "submit"},
        ],
    },
    {
        "name": "class_session_cancel",
        "operation": "class_session.cancel",
        "entity": "ClassSession",
        "steps": [
            {"type": "list_detail", "list": "/class_sessions", "link_pattern": r"/class_sessions/\d+"},
            {"type": "click", "selector": 'a[href*="cancel"], button:has-text("Cancel")'},
            {"type": "fill", "fields": {"cancellation_reason": "Harness probe", "notify_members": "1"}},
            {"type": "submit"},
        ],
    },
]

CROSS_NAV_WORKFLOWS = [
    {
        "name": "member_search_via_list",
        "operation": "member.search",
        "paths": ["/members?q=harness", "/members"],
    },
]


def workflow_paths(custom: list[str] | None = None, exploration_level: int = 2) -> list[str]:
    paths = list(custom or DEFAULT_WORKFLOW_PATHS)
    if exploration_level >= 5:
        for wf in CROSS_NAV_WORKFLOWS:
            paths.extend(wf["paths"])
    return paths


def extract_detail_links(page, list_path: str, link_pattern: str, max_details: int = 1) -> list[str]:
    page.goto(urljoin(page.url, list_path), wait_until="domcontentloaded", timeout=15000)
    links = page.locator(f'a[href*="{list_path.strip("/")}/"]').all()
    detail_urls = []
    pattern = re.compile(link_pattern)
    for link in links:
        href = link.get_attribute("href")
        if not href or not pattern.search(href):
            continue
        detail_urls.append(href if href.startswith("http") else urljoin(page.url, href))
        if len(detail_urls) >= max_details:
            break
    return detail_urls


def read_entity_status(page) -> str | None:
    body = page.inner_text("body")[:3000].lower()
    for status in ("active", "suspended", "cancelled", "scheduled", "confirmed", "inactive"):
        if status in body:
            return status
    badge = page.locator(".badge, [class*='status']").first
    if badge.count():
        return badge.inner_text().strip().lower() or None
    return None


def run_detail_workflows(page, adapter, target_url: str, exploration_level: int) -> list[dict]:
    if exploration_level < 2:
        return []

    observations = []
    for wf in DETAIL_WORKFLOWS:
        try:
            adapter.navigate_to(page, wf["list"], target_url)
            links = extract_detail_links(page, wf["list"], wf["detail_pattern"], wf["max_details"])
            for href in links:
                page.goto(href, wait_until="domcontentloaded", timeout=15000)
                observations.append(
                    {
                        "action": {"type": "navigate", "target": href.replace(target_url, "")},
                        "page_url": page.url,
                        "state_before": None,
                        "state_after": {"entity_status": read_entity_status(page)},
                        "state": {
                            "title": page.title(),
                            "entity_status": read_entity_status(page),
                        },
                    }
                )
        except Exception:
            continue
    return observations


def run_state_workflows(page, target_url: str, exploration_level: int, allow_mutations: bool = False) -> list[dict]:
    if exploration_level < 3 or not allow_mutations:
        return []

    observations = []
    for wf in STATE_WORKFLOWS:
        try:
            state_before = None
            for step in wf["steps"]:
                if step["type"] == "list_detail":
                    page.goto(urljoin(target_url, step["list"]), wait_until="domcontentloaded", timeout=15000)
                    list_segment = step["list"].strip("/").split("/")[-1]
                    link = page.locator(f'a[href*="/{list_segment}/"]').first
                    if link.count() == 0:
                        break
                    state_before = read_entity_status(page)
                    link.click()
                    page.wait_for_load_state("networkidle", timeout=10000)
                elif step["type"] == "click":
                    btn = page.locator(step["selector"]).first
                    if btn.count():
                        btn.click()
                        page.wait_for_load_state("domcontentloaded", timeout=10000)
                elif step["type"] == "fill":
                    for name, value in step["fields"].items():
                        for selector in (f'[name="{name}"]', f'[name*="{name}"]', f'textarea[name*="{name}"]'):
                            if page.locator(selector).count():
                                loc = page.locator(selector).first
                                tag = loc.evaluate("el => el.tagName.toLowerCase()")
                                if tag == "select":
                                    loc.select_option(value)
                                elif loc.get_attribute("type") == "checkbox":
                                    if value in ("1", "true", True):
                                        loc.check()
                                else:
                                    loc.fill(str(value))
                                break
                elif step["type"] == "submit":
                    page.locator('input[type="submit"], button[type="submit"]').first.click()
                    page.wait_for_load_state("networkidle", timeout=15000)

            state_after = read_entity_status(page)
            side_effects = []
            if exploration_level >= 4 and wf["operation"] == "class_session.cancel":
                page.goto(urljoin(target_url, "/notification_logs"), wait_until="domcontentloaded", timeout=15000)
                has_logs = page.locator("table tbody tr").count() > 0
                side_effects.append({"type": "notification_log", "present": has_logs})

            observations.append(
                {
                    "action": {"type": "workflow", "target": wf["name"], "operation": wf["operation"]},
                    "page_url": page.url,
                    "state_before": {"entity_status": state_before, "entity": wf["entity"]},
                    "state_after": {"entity_status": state_after, "entity": wf["entity"]},
                    "result": {"success": state_before != state_after, "side_effects": side_effects},
                    "state": {"entity_status": state_after},
                }
            )
        except Exception:
            continue
    return observations
