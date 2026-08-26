"""Legacy embedded UI adapter (Java applet, object/embed, CheerpJ).

Playwright cannot automate inside native Java applets (outside DOM). Strategy:
1. Capture HTTP/API traffic from the page (applets call backends over XHR).
2. Extract applet metadata from tags for documentation.
3. If CheerpJ (Java-in-WASM) is detected, fall back to HTML scraping on the canvas wrapper.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin

from agent.adapters.rails_html import RailsHtmlAdapter
from agent.explorer.network_api_inferencer import infer_operations_from_network
from agent.explorer.network_capture import NetworkCapture


class LegacyEmbeddedAdapter:
    def __init__(self):
        self.capture = NetworkCapture(max_entries=120)
        self._html_fallback = RailsHtmlAdapter()
        self._cheerpj = False

    def attach(self, page) -> None:
        self.capture.attach(page)

    def extract_list(self, page, path: str, *, base_url: str | None = None, max_pages: int = 2) -> dict:
        effective_base = base_url or page.url
        snapshot = self.capture.snapshot()
        network_ops = infer_operations_from_network(snapshot, effective_base)
        applet_meta = _extract_embedded_metadata(page)
        list_rows = _rows_from_network(snapshot)

        result = {
            "has_table": bool(list_rows),
            "path": path,
            "ui_surface": "legacy_embedded",
            "network": snapshot,
            "network_operations": network_ops,
            "applet_metadata": applet_meta,
            "cheerpj_detected": self._cheerpj,
            "discovery_source": "network" if network_ops else "metadata",
            "sample_records": list_rows[:6],
            "row_count": len(list_rows),
            "remediation": _remediation_message(applet_meta, network_ops, self._cheerpj),
        }

        if self._cheerpj:
            html = self._html_fallback.extract_list(page, path, base_url=base_url, max_pages=max_pages)
            result.update({k: v for k, v in html.items() if k not in result or result[k] in (False, None, [], {})})
            if html.get("has_table"):
                result["has_table"] = True
                result["discovery_source"] = "cheerpj_html"

        return result

    def navigate_to(self, page, target: str, base_url: str) -> None:
        url = urljoin(base_url, target)
        content = page.content().lower()
        self._cheerpj = "cheerpj" in content or "cheerpjruntime" in content

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2000)

        if self._cheerpj:
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass
        else:
            _wait_for_legacy_activity(page)

    def perform_action(self, page, action: dict) -> dict:
        if self._cheerpj:
            return self._html_fallback.perform_action(page, action)
        return {
            "status": "network_only",
            "action": action,
            "network": self.capture.snapshot(),
            "note": "Native Java applets are not DOM-automatable; use inferred network APIs.",
        }


def _extract_embedded_metadata(page) -> dict:
    try:
        return page.evaluate(
            """() => {
              const pick = (el) => ({
                tag: el.tagName.toLowerCase(),
                code: el.getAttribute('code') || el.getAttribute('data'),
                archive: el.getAttribute('archive'),
                src: el.getAttribute('src'),
                type: el.getAttribute('type'),
                params: [...el.querySelectorAll('param')].map(p => ({
                  name: p.getAttribute('name'),
                  value: p.getAttribute('value')
                }))
              });
              const el = document.querySelector('applet, object[type*="java"], embed[type*="java-applet"]');
              return el ? pick(el) : null;
            }"""
        )
    except Exception:
        return {}


def _wait_for_legacy_activity(page) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=12000)
    except Exception:
        pass


def _rows_from_network(snapshot: list[dict]) -> list[dict]:
    for entry in snapshot:
        body = entry.get("body_sample")
        if isinstance(body, list):
            return [item if isinstance(item, dict) else {"raw": str(item)} for item in body[:25]]
        if isinstance(body, dict):
            for value in body.values():
                if isinstance(value, list):
                    return [item if isinstance(item, dict) else {"raw": str(item)} for item in value[:25]]
    return []


def _remediation_message(applet_meta, network_ops, cheerpj: bool) -> str:
    if cheerpj:
        return "CheerpJ HTML5 runtime detected — DOM automation enabled alongside network API discovery."
    if network_ops:
        return "Native applet UI not automatable; API synthesized from captured backend HTTP traffic."
    if applet_meta:
        return "Java applet detected without captured APIs. Enable forward headers or ensure applet backend is reachable."
    return "Legacy embedded surface — configure authorized headers and verify backend endpoints."
