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

    for probe in probes:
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
            obs = {
                "sequence": seq,
                "page_url": page.url,
                "action": {"type": "form_probe", "target": probe["path"], "operation": probe["operation"]},
                "state": {
                    "fields": fields,
                    "payload_template": probe["template"],
                    "success": success,
                },
            }
            observations.append(obs)
            with get_session() as session:
                log_event(
                    session,
                    run["id"],
                    "info" if success else "warn",
                    "form_probe",
                    f"Probed {probe['operation']} ({'success' if success else 'failed'})",
                    page_url=page.url,
                )
            seq += 1
        except Exception as exc:
            with get_session() as session:
                log_event(
                    session,
                    run["id"],
                    "warn",
                    "form_probe",
                    f"Probe failed for {probe['operation']}: {exc}",
                    page_url=url,
                )

    return observations, seq
