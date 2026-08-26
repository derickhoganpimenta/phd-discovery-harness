"""Capture JSON network responses during exploration."""

from __future__ import annotations

import json
from typing import Any


class NetworkCapture:
    def __init__(self, max_entries: int = 50):
        self.max_entries = max_entries
        self.entries: list[dict[str, Any]] = []

    def attach(self, page) -> None:
        def on_response(response):
            try:
                content_type = response.headers.get("content-type", "")
                if "json" not in content_type and "/_next/data/" not in response.url:
                    return
                if response.request.resource_type not in ("fetch", "xhr", "document"):
                    return
                body = response.text()
                if len(body) > 8000:
                    body_sample = body[:8000]
                else:
                    body_sample = body
                try:
                    parsed = json.loads(body_sample)
                except json.JSONDecodeError:
                    parsed = {"raw": body_sample[:500]}
                self.entries.append(
                    {
                        "method": response.request.method,
                        "url": response.url,
                        "status": response.status,
                        "body_sample": parsed,
                    }
                )
                if len(self.entries) > self.max_entries:
                    self.entries = self.entries[-self.max_entries :]
            except Exception:
                return

        page.on("response", on_response)

    def snapshot(self) -> list[dict[str, Any]]:
        return list(self.entries)
