"""Tests for form field filling."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from errors import TargetValidationError
from operation_executor import _fill_named_fields


class TestFillNamedFields:
    def test_invalid_select_raises_fast(self):
        page = MagicMock()
        locator = MagicMock()
        page.locator.return_value.count.return_value = 1
        page.locator.return_value = locator
        locator.get_attribute.return_value = None
        locator.evaluate.side_effect = [
            "select",
            [{"value": "active", "label": "Active"}, {"value": "inactive", "label": "Inactive"}],
        ]

        with pytest.raises(TargetValidationError, match="member\\[status\\]"):
            _fill_named_fields(page, {"member[status]": "Status"})
