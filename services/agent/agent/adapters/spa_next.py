"""Next.js / SPA adapter — network-first discovery with DOM fallback."""

from __future__ import annotations

from urllib.parse import urljoin

from agent.adapters.rails_html import RailsHtmlAdapter
from agent.explorer.js_route_scanner import scan_api_paths
from agent.explorer.network_capture import NetworkCapture
from agent.explorer.network_api_inferencer import infer_operations_from_network


class SpaNextAdapter:
    def __init__(self):
        self.capture = NetworkCapture(max_entries=100)
        self._fallback = RailsHtmlAdapter()
        self._discovered_paths: list[str] = []

    def attach(self, page) -> None:
        self.capture.attach(page)

    def extract_list(self, page, path: str, *, base_url: str | None = None, max_pages: int = 2) -> dict:
        effective_base = base_url or page.url
        snapshot = self.capture.snapshot()

        network_ops = infer_operations_from_network(snapshot, effective_base)
        list_rows = _rows_from_network(snapshot, path)

        dom_result = self._fallback.extract_list(page, path, base_url=base_url, max_pages=max_pages)
        dom_result["ui_surface"] = "spa_next"
        dom_result["network"] = snapshot
        dom_result["network_operations"] = network_ops
        dom_result["js_api_paths"] = self._discovered_paths

        if list_rows:
            dom_result["has_table"] = True
            dom_result["sample_records"] = list_rows[:6]
            dom_result["row_count"] = len(list_rows)
            dom_result["discovery_source"] = "network"
        elif dom_result.get("has_table"):
            dom_result["discovery_source"] = "dom"
        else:
            dom_result["discovery_source"] = "network" if network_ops else "none"

        return dom_result

    def navigate_to(self, page, target: str, base_url: str) -> None:
        url = urljoin(base_url, target)
        page.goto(url, wait_until="networkidle", timeout=25000)
        page.wait_for_timeout(500)
        self._discovered_paths = scan_api_paths(page)
        for api_path in self._discovered_paths[:5]:
            try:
                page.goto(urljoin(base_url, api_path), wait_until="networkidle", timeout=15000)
            except Exception:
                continue

    def perform_action(self, page, action: dict) -> dict:
        action_type = action.get("type")
        if action_type == "click":
            page.get_by_role("link", name=action.get("target")).click(timeout=10000)
            page.wait_for_load_state("networkidle", timeout=15000)
            return {"url": page.url, "network": self.capture.snapshot()}
        return self._fallback.perform_action(page, action)


def _rows_from_network(snapshot: list[dict], path: str) -> list[dict]:
    path_hint = path.strip("/").split("/")[-1]
    for entry in snapshot:
        if (entry.get("method") or "GET").upper() != "GET":
            continue
        body = entry.get("body_sample")
        if isinstance(body, list):
            return [_normalize_row(item) for item in body[:25]]
        if isinstance(body, dict):
            for key, value in body.items():
                if isinstance(value, list) and (key == path_hint or key.rstrip("s") == path_hint.rstrip("s")):
                    return [_normalize_row(item) for item in value[:25]]
    return []


def _normalize_row(item) -> dict:
    if isinstance(item, dict):
        return item
    return {"raw": str(item)}
