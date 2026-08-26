"""Tests for Redis-backed rate limiting."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

import main


class TestRateLimit:
    def test_allows_requests_under_limit(self, fake_redis):
        for _ in range(3):
            main.rate_limit("test-key", limit=3, window=60)

    def test_blocks_requests_over_limit(self, fake_redis):
        for _ in range(3):
            main.rate_limit("overflow-key", limit=3, window=60)

        with pytest.raises(HTTPException) as exc:
            main.rate_limit("overflow-key", limit=3, window=60)
        assert exc.value.status_code == 429
        assert exc.value.detail == "Rate limit exceeded"

    def test_uses_separate_buckets_per_key(self, fake_redis):
        main.rate_limit("key-a", limit=1, window=60)
        main.rate_limit("key-b", limit=1, window=60)

        with pytest.raises(HTTPException):
            main.rate_limit("key-a", limit=1, window=60)
