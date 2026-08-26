"""Execute generated API operations against the target portal via Playwright."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlencode, urljoin

from playwright.sync_api import sync_playwright

from browser_adapter import SESSIONS
from browser_launch import launch_browser, resolve_browser_channel
from config_loader import get_target
from errors import TargetValidationError
from form_submitter import submit_rails_form
from forward_headers import forward_headers_dict
from network_runtime import execute_network_operation, execute_spa_list, find_manifest_operation
from pagination import build_paginated_url, pagination_response_meta
from table_scraper import scrape_table

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


SPA_SURFACES = {"spa", "spa_next", "legacy_embedded", 2, 3, "2", "3"}
MUTATING_METHODS = {"POST", "PATCH", "PUT", "DELETE"}


def execute_operation(token: str, method: str, rel_path: str, *, query: dict | None = None, body: dict | None = None) -> dict:
    method = method.upper()
    rel_path = rel_path.strip("/")
    query = query or {}
    body = body or {}

    slug = token.split(":")[0]
    target = get_target(slug)
    manifest = (target or {}).get("runtime_manifest") or {}
    ui_profile = manifest.get("ui_profile") or (target or {}).get("ui_surface_hint")

    manifest_op = find_manifest_operation(manifest, method, rel_path)
    if manifest_op and manifest_op.get("networkDiscovery"):
        return execute_network_operation(
            token,
            manifest_op,
            query={**_path_params(rel_path), **query},
            body=body,
        )

    if ui_profile in SPA_SURFACES and method in MUTATING_METHODS:
        return execute_network_operation(
            token,
            _json_backend_operation(method, rel_path, manifest_op),
            query={**_path_params(rel_path), **query},
            body=body,
        )

    if manifest_op and ui_profile in SPA_SURFACES and method == "GET" and "/" not in rel_path:
        return execute_spa_list(token, rel_path, query=query)

    routes: list[tuple[str, str, Any]] = [
        ("GET", r"members$", _list_members),
        ("GET", r"members/(?P<id>\d+)$", _view_member),
        ("POST", r"members$", _create_member),
        ("PATCH", r"members/(?P<id>\d+)$", _update_member),
        ("GET", r"memberships/(?P<id>\d+)$", _view_membership),
        ("PATCH", r"memberships/(?P<id>\d+)/suspend$", _suspend_membership),
        ("PATCH", r"memberships/(?P<id>\d+)/reactivate$", _reactivate_membership),
        ("PATCH", r"memberships/(?P<id>\d+)/cancel$", _cancel_membership),
        ("GET", r"class_sessions$", _list_class_sessions),
        ("GET", r"class_sessions/(?P<id>\d+)$", _view_class_session),
        ("POST", r"class_sessions$", _create_class_session),
        ("PATCH", r"class_sessions/(?P<id>\d+)$", _update_class_session),
        ("PATCH", r"class_sessions/(?P<id>\d+)/cancel$", _cancel_class_session),
        ("POST", r"class_sessions/(?P<id>\d+)/enrollments$", _create_enrollment),
        ("DELETE", r"enrollments/(?P<id>\d+)$", _cancel_enrollment),
        ("GET", r"notification_logs$", _list_notification_logs),
    ]

    for route_method, pattern, handler in routes:
        if route_method != method:
            continue
        match = re.fullmatch(pattern, rel_path)
        if match:
            return handler(token, match.groupdict(), query=query, body=body)

    raise ValueError(f"Unsupported operation: {method} /{rel_path}")


def _path_params(rel_path: str) -> dict:
    parts = rel_path.strip("/").split("/")
    if len(parts) >= 2 and parts[1].isdigit():
        return {"id": parts[1]}
    return {}


def _json_backend_operation(method: str, rel_path: str, manifest_op: dict | None) -> dict:
    op = dict(manifest_op or {})
    network = dict(op.get("networkDiscovery") or {})
    network.setdefault("target_path", f"/api/{rel_path.strip('/')}")
    op["networkDiscovery"] = network
    op["method"] = method
    op.setdefault("name", rel_path.replace("/", "."))
    op.setdefault("path", rel_path)
    return op


def _with_page(token: str, callback):
    session = SESSIONS[token]
    base = session["base_url"]
    headers = session.get("forward_headers") or {}
    channel = resolve_browser_channel(session=session)
    with sync_playwright() as p:
        browser = launch_browser(p, channel=channel, headless=True)
        context = browser.new_context(user_agent=USER_AGENT, extra_http_headers=headers or None)
        if session.get("cookies"):
            context.add_cookies(session["cookies"])
        page = context.new_page()
        try:
            return callback(page, base)
        finally:
            browser.close()


def _scrape_table(page, url: str, *, resource_prefix: str | None = None) -> list[dict]:
    return scrape_table(page, url, resource_prefix=resource_prefix)


def _scrape_detail(page, url: str) -> dict:
    page.goto(url, wait_until="networkidle", timeout=20000)
    return {
        "url": page.url,
        "title": page.title(),
        "headings": page.locator("h1, h2").all_inner_texts(),
        "body": page.inner_text("main, .container, body")[:4000],
    }


def _fill_named_fields(page, mapping: dict[str, Any]) -> None:
    for name, value in mapping.items():
        selector = f'[name="{name}"]'
        if page.locator(selector).count() == 0:
            continue
        locator = page.locator(selector)
        tag = locator.evaluate("el => el.tagName.toLowerCase()")
        if tag == "select":
            _select_option(locator, str(value), name)
        elif locator.get_attribute("type") == "checkbox":
            if value:
                locator.check()
            else:
                locator.uncheck()
        else:
            locator.fill(str(value))


def _select_option(locator, value: str, field_name: str) -> None:
    options = locator.evaluate(
        "el => [...el.options].map(option => ({ value: option.value, label: option.label }))"
    )
    allowed = [option["value"] for option in options]
    if value in allowed:
        locator.select_option(value=value, timeout=3000)
        return

    normalized = value.lower()
    for option in options:
        if option["value"].lower() == normalized or option["label"].lower() == normalized:
            locator.select_option(value=option["value"], timeout=3000)
            return

    raise TargetValidationError(
        f"Invalid value {value!r} for {field_name}; allowed values: {allowed}"
    )


def _submit_form(page, *, expected_path: str | None = None) -> dict:
    return submit_rails_form(page, expected_path=expected_path)


def _member_field_map(body: dict) -> dict[str, Any]:
    return {f"member[{key}]": value for key, value in body.items()}


def _class_session_field_map(body: dict) -> dict[str, Any]:
    mapped = {}
    for key, value in body.items():
        if key in {"starts_at", "ends_at"} and isinstance(value, str) and "T" in value and len(value) == 19:
            value = value[:16]
        mapped[f"class_session[{key}]"] = value
    return mapped


def _list_members(token, _params, *, query, body):
    def run(page, base):
        page_num = int(query.get("page") or 1)
        per_page = int(query.get("per_page")) if query.get("per_page") else None
        path = "/members"
        params = {}
        if query.get("q"):
            params["q"] = query["q"]
        if page_num > 1:
            params["page"] = str(page_num)
        if params:
            path = f"{path}?{urlencode(params)}"
        else:
            path = build_paginated_url("/members", base, page_num) if page_num > 1 else "/members"
            if page_num > 1 and "?" not in path:
                path = f"/members?page={page_num}"

        url = urljoin(base, path) if path.startswith("/") else path
        rows = _scrape_table(page, url, resource_prefix="/members")
        has_next = len(rows) >= (per_page or 25)
        meta = pagination_response_meta(rows, page_num, per_page, has_next)
        return {"members": rows, **meta}

    return _with_page(token, run)


def _view_member(token, params, *, query, body):
    def run(page, base):
        detail = _scrape_detail(page, urljoin(base, f"/members/{params['id']}"))
        return {"member": detail}

    return _with_page(token, run)


def _create_member(token, _params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, "/members/new"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, _member_field_map(body))
        submit = _submit_form(page)
        return {"status": "created", **submit, "body_preview": submit.get("body_preview") or page.inner_text("body")[:1000]}

    return _with_page(token, run)


def _update_member(token, params, *, query, body):
    def run(page, base):
        member_id = params["id"]
        page.goto(urljoin(base, f"/members/{member_id}/edit"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, _member_field_map(body))
        submit = _submit_form(page, expected_path=f"/members/{member_id}")
        status = "updated" if submit.get("ok") else "failed"
        return {"status": status, "member_id": int(member_id), **submit}

    return _with_page(token, run)


def _view_membership(token, params, *, query, body):
    def run(page, base):
        detail = _scrape_detail(page, urljoin(base, f"/memberships/{params['id']}"))
        return {"membership": detail}

    return _with_page(token, run)


def _suspend_membership(token, params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, f"/memberships/{params['id']}/suspend"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, {"suspension_reason": body.get("reason", body.get("suspension_reason", ""))})
        _submit_form(page)
        return {"status": "suspended", "url": page.url}

    return _with_page(token, run)


def _reactivate_membership(token, params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, f"/memberships/{params['id']}/reactivate"), wait_until="networkidle", timeout=20000)
        _submit_form(page)
        return {"status": "reactivated", "url": page.url}

    return _with_page(token, run)


def _cancel_membership(token, params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, f"/memberships/{params['id']}/cancel"), wait_until="networkidle", timeout=20000)
        _submit_form(page)
        return {"status": "cancelled", "url": page.url}

    return _with_page(token, run)


def _list_class_sessions(token, _params, *, query, body):
    def run(page, base):
        rows = _scrape_table(page, urljoin(base, "/class_sessions"), resource_prefix="/class_sessions")
        return {"class_sessions": rows, "count": len(rows)}

    return _with_page(token, run)


def _view_class_session(token, params, *, query, body):
    def run(page, base):
        detail = _scrape_detail(page, urljoin(base, f"/class_sessions/{params['id']}"))
        return {"class_session": detail}

    return _with_page(token, run)


def _create_class_session(token, _params, *, query, body):
    payload = dict(body)
    if "starts_at" not in payload:
        start = datetime.utcnow() + timedelta(days=7)
        payload.setdefault("starts_at", start.strftime("%Y-%m-%dT%H:%M"))
        payload.setdefault("ends_at", (start + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
    payload.setdefault("capacity", 10)

    def run(page, base):
        page.goto(urljoin(base, "/class_sessions/new"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, _class_session_field_map(payload))
        _submit_form(page)
        return {"status": "created", "url": page.url}

    return _with_page(token, run)


def _update_class_session(token, params, *, query, body):
    def run(page, base):
        session_id = params["id"]
        page.goto(urljoin(base, f"/class_sessions/{session_id}/edit"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, _class_session_field_map(body))
        submit = _submit_form(page, expected_path=f"/class_sessions/{session_id}")
        status = "updated" if submit.get("ok") else "failed"
        return {"status": status, "class_session_id": int(session_id), **submit}

    return _with_page(token, run)


def _cancel_class_session(token, params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, f"/class_sessions/{params['id']}/cancel"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(
            page,
            {
                "cancellation_reason": body.get("cancellation_reason", body.get("reason", "")),
                "notify_members": "1" if body.get("notify_members") else "0",
            },
        )
        _submit_form(page)
        return {"status": "cancelled", "url": page.url}

    return _with_page(token, run)


def _create_enrollment(token, params, *, query, body):
    def run(page, base):
        page.goto(urljoin(base, f"/class_sessions/{params['id']}/enrollments/new"), wait_until="networkidle", timeout=20000)
        _fill_named_fields(page, {"enrollment[member_id]": body.get("member_id", "")})
        _submit_form(page)
        return {"status": "created", "url": page.url}

    return _with_page(token, run)


def _cancel_enrollment(token, params, *, query, body):
    def run(page, base):
        response = page.context.request.delete(urljoin(base, f"/enrollments/{params['id']}"))
        return {"status": "cancelled", "http_status": response.status, "url": response.url}

    return _with_page(token, run)


def _list_notification_logs(token, _params, *, query, body):
    def run(page, base):
        rows = _scrape_table(page, urljoin(base, "/notification_logs"), resource_prefix="/notification_logs")
        return {"notification_logs": rows, "count": len(rows)}

    return _with_page(token, run)
