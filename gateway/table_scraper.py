"""Structured extraction from HTML tables (text, links, resource ids)."""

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


def normalize_href(href: str) -> str:
    return href.split("#")[0].split("?")[0]


def href_path(href: str) -> str:
    if href.startswith("http://") or href.startswith("https://"):
        return urlparse(href).path
    return normalize_href(href)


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


def build_row_record(
    row: dict,
    headers: list[str],
    *,
    resource_prefix: str | None = None,
    base_url: str | None = None,
) -> dict[str, Any]:
    cells = row.get("cells", [])
    row_links = row.get("links", [])
    primary = pick_primary_link(row_links, resource_prefix)

    record: dict[str, Any] = {}
    cell_texts = [cell.get("text", "") for cell in cells]
    record["raw"] = "\t".join(text for text in cell_texts if text)

    for index, header in enumerate(headers):
        if index >= len(cells):
            break
        key = slugify_header(header)
        if key in record and key != "field":
            key = f"{key}_{index + 1}"
        record[key] = cells[index].get("text", "")

    if primary:
        href = primary.get("href", "")
        record["url"] = urljoin(base_url, href) if base_url and href else href
        record["id"] = extract_id_from_href(href, resource_prefix)

    related_links = []
    for link in row_links:
        href = link.get("href", "")
        if primary and href == primary.get("href"):
            continue
        related_links.append(
            {
                "text": link.get("text", ""),
                "href": urljoin(base_url, href) if base_url and href else href,
                "id": extract_id_from_href(href),
            }
        )
    if related_links:
        record["links"] = related_links

    return record


def parse_table_data(
    data: dict | None,
    *,
    resource_prefix: str | None = None,
    base_url: str | None = None,
) -> list[dict[str, Any]]:
    if not data or not data.get("rows"):
        return []

    headers = data.get("headers") or []
    records = []
    for row in data["rows"]:
        if not row.get("cells"):
            continue
        records.append(
            build_row_record(row, headers, resource_prefix=resource_prefix, base_url=base_url)
        )
    return records


def scrape_table(page, url: str, *, resource_prefix: str | None = None) -> list[dict[str, Any]]:
    page.goto(url, wait_until="networkidle", timeout=20000)
    data = page.evaluate(TABLE_EXTRACT_JS)
    records = parse_table_data(data, resource_prefix=resource_prefix, base_url=url)
    if records:
        return records

    rows = page.locator("table tbody tr").all_inner_texts()
    if rows:
        return [{"raw": row} for row in rows]

    body = page.inner_text("body")
    return [{"raw": line} for line in body.split("\n") if line.strip()]
