"""Scan page scripts for hardcoded API paths (Next.js / SPA bundles)."""

from __future__ import annotations

import re

API_PATH_PATTERN = re.compile(
    r"""['"`]((?:/api/[^'"`\s]+|/_next/data/[^'"`\s]+))['"`]""",
    re.IGNORECASE,
)


def scan_api_paths(page) -> list[str]:
    """Extract API-like path strings from inline and external script content."""
    try:
        paths = page.evaluate(
            """() => {
              const found = new Set();
              const re = /['"`]((?:\\/api\\/[^'"`\\s]+|\\/_next\\/data\\/[^'"`\\s]+))['"`]/gi;
              document.querySelectorAll('script').forEach((script) => {
                const text = script.textContent || script.src || '';
                if (!text) return;
                let match;
                while ((match = re.exec(text)) !== null) {
                  found.add(match[1]);
                }
              });
              return [...found];
            }"""
        )
        return list(paths or [])
    except Exception:
        html = page.content()
        return list({m.group(1) for m in API_PATH_PATTERN.finditer(html)})
