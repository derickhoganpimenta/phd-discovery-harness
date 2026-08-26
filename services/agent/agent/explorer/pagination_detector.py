"""Detect common pagination patterns on list pages."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urljoin, urlparse


def detect_pagination(page, path: str, base_url: str) -> dict:
    """Return normalized pagination metadata for the current page."""
    result = {
        "has_pagination": False,
        "style": None,
        "param_name": None,
        "current_page": 1,
        "next_url": None,
        "total_hint": None,
    }

    total_hint = page.evaluate(
        """() => {
          const text = document.body?.innerText || '';
          const match = text.match(/showing\\s+\\d+\\s*[-–]\\s*\\d+\\s+of\\s+\\d+/i);
          return match ? match[0] : null;
        }"""
    )
    if total_hint:
        result["total_hint"] = total_hint

    next_href = page.evaluate(
        """() => {
          const relNext = document.querySelector('a[rel="next"]');
          if (relNext?.href) return relNext.href;
          const nav = document.querySelector('nav[aria-label*="Pagination" i], .pagination, ul.pagination');
          if (!nav) return null;
          const links = Array.from(nav.querySelectorAll('a[href]'));
          for (const link of links) {
            const label = (link.getAttribute('aria-label') || link.textContent || '').trim().toLowerCase();
            if (label.includes('next') || label === '›' || label === '»') {
              return link.href;
            }
          }
          return null;
        }"""
    )

    current_url = page.url
    parsed = urlparse(current_url)
    query = parse_qs(parsed.query)
    for param in ("page", "page_num", "offset", "cursor"):
        if param in query:
            result["has_pagination"] = True
            result["style"] = "offset" if param == "offset" else "page_param"
            result["param_name"] = param
            try:
                result["current_page"] = int(query[param][0])
            except (TypeError, ValueError):
                result["current_page"] = 1
            break

    if next_href:
        result["has_pagination"] = True
        result["next_url"] = next_href
        if not result["style"]:
            result["style"] = "next_link"
        next_parsed = urlparse(next_href)
        next_query = parse_qs(next_parsed.query)
        for param in ("page", "page_num"):
            if param in next_query and not result["param_name"]:
                result["param_name"] = param
                if result["style"] != "next_link":
                    result["style"] = "page_param"
                try:
                    result["current_page"] = max(1, int(next_query[param][0]) - 1)
                except (TypeError, ValueError):
                    pass

    if not result["has_pagination"]:
        page_links = page.evaluate(
            """() => {
              return Array.from(document.querySelectorAll('a[href*="page="], a[href*="page_num="]'))
                .slice(0, 5)
                .map(a => a.href);
            }"""
        )
        if page_links:
            result["has_pagination"] = True
            result["style"] = "page_param"
            result["param_name"] = "page" if "page=" in page_links[0] else "page_num"
            result["next_url"] = page_links[0]

    if result["has_pagination"] and not result["next_url"] and result["param_name"]:
        next_page = (result["current_page"] or 1) + 1
        query_copy = dict(query)
        query_copy[result["param_name"]] = [str(next_page)]
        rebuilt = parsed._replace(query=urlencode_flat(query_copy))
        result["next_url"] = urljoin(base_url, rebuilt.path + "?" + rebuilt.query)

    return result


def urlencode_flat(query: dict) -> str:
    parts = []
    for key, values in query.items():
        for value in values:
            parts.append(f"{key}={value}")
    return "&".join(parts)
