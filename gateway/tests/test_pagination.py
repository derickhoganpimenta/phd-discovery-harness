"""Tests for gateway pagination helpers."""

from pagination import build_paginated_url, pagination_response_meta


def test_build_paginated_url():
    url = build_paginated_url("/members", "http://example.com", 2)
    assert "page=2" in url


def test_pagination_response_meta():
    meta = pagination_response_meta([{"id": 1}], 2, 25, True)
    assert meta["page"] == 2
    assert meta["has_next"] is True
    assert meta["next_page"] == 3
