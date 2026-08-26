"""Shared table extraction helpers for discovery observations."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlparse

TABLE_EXTRACT_JS = """
() => {
  const table = document.querySelector('table');
  if (!table) return null;
  const headers = [...table.querySelectorAll('thead th')].map((th) => th.innerText.trim());
  const rows = [...table.querySelectorAll('tbody tr')].map((tr) => {
    const cells = [...tr.querySelectorAll('td')].map((td) => ({
      text: td.innerText.trim(),
      links: [...td.querySelectorAll('a[href]')].map((a) => ({
        text: a.innerText.trim(),
        href: a.getAttribute('href') || '',
      })),
    }));
    const links = [...tr.querySelectorAll('a[href]')].map((a) => ({
      text: a.innerText.trim(),
      href: a.getAttribute('href') || '',
    }));
    return { cells, links };
  });
  return { headers, rows };
}
"""


def slugify_header(header: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_")
    return slug or "field"


def href_path(href: str) -> str:
    if href.startswith("http://") or href.startswith("https://"):
        return urlparse(href).path
    return href.split("#")[0].split("?")[0]


def extract_id_from_href(href: str, resource_prefix: str | None = None) -> int | None:
    if not href:
        return None
    path = href_path(href)
    if resource_prefix:
        prefix = resource_prefix.rstrip("/")
        match = re.search(rf"{re.escape(prefix)}/(\d+)(?:/|$)", path)
        if match:
            return int(match.group(1))
    match = re.search(r"/(\d+)(?:/|$)", path)
    return int(match.group(1)) if match else None


def pick_primary_link(links: list[dict], resource_prefix: str | None) -> dict | None:
    if not links:
        return None
    if resource_prefix:
        prefix = resource_prefix.rstrip("/")
        for link in links:
            path = href_path(link.get("href", ""))
            if re.search(rf"{re.escape(prefix)}/(\d+)(?:/|$)", path):
                return link
    for link in links:
        if extract_id_from_href(link.get("href", "")):
            return link
    return links[0]


def build_row_record(row: dict, headers: list[str], *, resource_prefix: str | None, page_url: str) -> dict[str, Any]:
    cells = row.get("cells", [])
    row_links = row.get("links", [])
    primary = pick_primary_link(row_links, resource_prefix)

    record: dict[str, Any] = {"raw": "\t".join(cell.get("text", "") for cell in cells if cell.get("text"))}
    for index, header in enumerate(headers):
        if index >= len(cells):
            break
        key = slugify_header(header)
        if key in record:
            key = f"{key}_{index + 1}"
        record[key] = cells[index].get("text", "")

    if primary:
        href = primary.get("href", "")
        record["url"] = urljoin(page_url, href) if href else None
        record["id"] = extract_id_from_href(href, resource_prefix)

    return record


def extract_table_structure(page) -> dict | None:
    data = page.evaluate(TABLE_EXTRACT_JS)
    if not data or not data.get("rows"):
        return None

    headers = data.get("headers") or []
    column_keys = [slugify_header(header) for header in headers]
    resource_prefix = urlparse(page.url).path.rstrip("/") or None
    sample_records = [
        build_row_record(row, headers, resource_prefix=resource_prefix, page_url=page.url)
        for row in data["rows"][:5]
    ]

    return {
        "headers": headers,
        "column_keys": column_keys,
        "row_count": len(data["rows"]),
        "sample_records": sample_records,
        "resource_prefix": resource_prefix,
    }
