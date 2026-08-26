"""Probe create/update forms to discover payload shapes."""

from __future__ import annotations

import time
from urllib.parse import urljoin

from agent.db import get_session, log_event


def extract_form_fields(page) -> list[dict]:
    fields = []
    for selector, field_type in [
        ("input[name]:not([type=hidden])", "input"),
        ("textarea[name]", "textarea"),
        ("select[name]", "select"),
    ]:
        for element in page.locator(selector).all():
            name = element.get_attribute("name")
            if not name:
                continue
            fields.append(
                {
                    "name": name,
                    "type": field_type,
                    "input_type": element.get_attribute("type"),
                    "required": element.get_attribute("required") is not None,
                }
            )
    return fields


def _normalize_field_name(name: str) -> str:
    if "[" in name and "]" in name:
        return name.split("[")[-1].rstrip("]")
    return name


def probe_forms(page, run: dict, target_url: str, seq: int) -> tuple[list[dict], int]:
    if not run.get("allow_temp_record_probing"):
        return [], seq

    observations: list[dict] = []
    stamp = int(time.time())

    probes = [
        {
            "operation": "member.create",
            "path": "/members/new",
            "payload": {
                "member[first_name]": "Harness",
                "member[last_name]": f"Probe{stamp}",
                "member[email]": f"harness-probe-{stamp}@example.com",
                "member[phone]": "555-0100",
                "member[status]": "active",
            },
            "template": {
                "first_name": "Harness",
                "last_name": f"Probe{stamp}",
                "email": f"harness-probe-{stamp}@example.com",
                "phone": "555-0100",
                "status": "active",
            },
        },
        {
            "operation": "class_session.create",
            "path": "/class_sessions/new",
            "payload": {
                "class_session[title]": f"Harness Probe {stamp}",
                "class_session[description]": "Temporary discovery record",
                "class_session[starts_at]": "2030-01-15T10:00",
                "class_session[ends_at]": "2030-01-15T11:00",
                "class_session[capacity]": "5",
            },
            "template": {
                "title": f"Harness Probe {stamp}",
                "description": "Temporary discovery record",
                "starts_at": "2030-01-15T10:00:00",
                "ends_at": "2030-01-15T11:00:00",
                "capacity": 5,
            },
        },
    ]

    update_probes = [
        {
            "operation": "member.update",
            "path_pattern": "/members/",
            "list_path": "/members",
            "payload": {"member[phone]": "555-0199"},
            "template": {"phone": "555-0199"},
        },
        {
            "operation": "class_session.update",
            "path_pattern": "/class_sessions/",
            "list_path": "/class_sessions",
            "payload": {"class_session[description]": "Updated by harness probe"},
            "template": {"description": "Updated by harness probe"},
        },
    ]

    suspend_probe = {
        "operation": "membership.suspend",
        "path_pattern": "/memberships/",
        "list_path": "/memberships",
        "payload": {"reason": "Harness parameter probe"},
        "template": {"reason": "Harness parameter probe"},
        "requires_form": True,
    }

    cancel_probe = {
        "operation": "class_session.cancel",
        "path_pattern": "/class_sessions/",
        "list_path": "/class_sessions",
        "payload": {"cancellation_reason": "Harness probe", "notify_members": "0"},
        "template": {"cancellation_reason": "Harness probe", "notify_members": False},
        "requires_form": True,
    }

    for probe in probes:
        seq = _run_probe(page, run, target_url, probe, observations, seq)

    for probe in update_probes + [suspend_probe, cancel_probe]:
        seq = _run_detail_probe(page, run, target_url, probe, observations, seq)

    return observations, seq


def _run_probe(page, run, target_url, probe, observations, seq) -> int:
    url = urljoin(target_url, probe["path"])
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        fields = extract_form_fields(page)
        for field_name, value in probe["payload"].items():
            selector = f'[name="{field_name}"]'
            if page.locator(selector).count() == 0:
                continue
            locator = page.locator(selector)
            tag = locator.evaluate("el => el.tagName.toLowerCase()")
            if tag == "select":
                locator.select_option(value)
            else:
                locator.fill(str(value))

        page.locator('input[type="submit"], button[type="submit"]').first.click()
        page.wait_for_load_state("networkidle", timeout=15000)
        success = "error" not in page.inner_text("body").lower()[:2000]
        obs = _probe_observation(seq, page, probe, fields, success)
        observations.append(obs)
        _log_probe(run, probe, success, page.url)
        return seq + 1
    except Exception as exc:
        with get_session() as session:
            log_event(session, run["id"], "warn", "form_probe", f"Probe failed for {probe['operation']}: {exc}", page_url=url)
        return seq


def _run_detail_probe(page, run, target_url, probe, observations, seq) -> int:
    try:
        page.goto(urljoin(target_url, probe["list_path"]), wait_until="domcontentloaded", timeout=15000)
        link = page.locator(f'a[href*="{probe["path_pattern"]}"]').first
        if link.count() == 0:
            return seq
        link.click()
        page.wait_for_load_state("domcontentloaded", timeout=15000)

        if probe.get("requires_form"):
            action_link = page.locator('a[href*="suspend"], a[href*="cancel"], button:has-text("Suspend"), button:has-text("Cancel")').first
            if action_link.count():
                action_link.click()
                page.wait_for_load_state("domcontentloaded", timeout=10000)

        fields = extract_form_fields(page)
        for field_name, value in probe["payload"].items():
            for selector in (f'[name="{field_name}"]', f'[name*="{field_name}"]', f'textarea[name*="{field_name}"]'):
                if page.locator(selector).count():
                    page.locator(selector).first.fill(str(value))
                    break

        if page.locator('input[type="submit"], button[type="submit"]').count():
            page.locator('input[type="submit"], button[type="submit"]').first.click()
            page.wait_for_load_state("networkidle", timeout=15000)

        success = "error" not in page.inner_text("body").lower()[:2000]
        observations.append(_probe_observation(seq, page, probe, fields, success))
        _log_probe(run, probe, success, page.url)
        return seq + 1
    except Exception as exc:
        with get_session() as session:
            log_event(session, run["id"], "warn", "form_probe", f"Detail probe failed for {probe['operation']}: {exc}")
        return seq


def _probe_observation(seq, page, probe, fields, success) -> dict:
    normalized_fields = [
        {**f, "name": _normalize_field_name(f["name"])} for f in fields
    ]
    return {
        "schema_version": 2,
        "sequence": seq,
        "page_url": page.url,
        "action": {"type": "form_probe", "target": probe.get("path") or probe.get("list_path"), "operation": probe["operation"]},
        "state_before": {"fields": normalized_fields},
        "state_after": {"payload_template": probe["template"]},
        "result": {"success": success},
        "state": {
            "fields": normalized_fields,
            "payload_template": probe["template"],
            "success": success,
        },
    }


def _log_probe(run, probe, success, page_url) -> None:
    with get_session() as session:
        log_event(
            session,
            run["id"],
            "info" if success else "warn",
            "form_probe",
            f"Probed {probe['operation']} ({'success' if success else 'failed'})",
            page_url=page_url,
        )
