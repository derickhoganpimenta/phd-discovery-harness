"""Rails/server-rendered HTML adapter."""

from __future__ import annotations

from agent.explorer.list_analyzer import analyze_list_page
from urllib.parse import urljoin


class RailsHtmlAdapter:
    def extract_list(self, page, path: str, *, base_url: str | None = None, max_pages: int = 2) -> dict:
        return analyze_list_page(page, path, base_url=base_url, max_pages=max_pages)

    def navigate_to(self, page, target: str, base_url: str) -> None:
        page.goto(urljoin(base_url, target), wait_until="domcontentloaded", timeout=15000)

    def perform_action(self, page, action: dict) -> dict:
        action_type = action.get("type")
        if action_type == "navigate":
            page.goto(action["url"], wait_until="domcontentloaded", timeout=15000)
            return {"url": page.url, "title": page.title()}
        return {"status": "unsupported", "action": action_type}
