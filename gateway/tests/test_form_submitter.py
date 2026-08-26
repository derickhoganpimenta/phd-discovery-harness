"""Tests for Rails form submission helper."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from errors import TargetValidationError
from form_submitter import submit_rails_form


class TestSubmitRailsForm:
    def test_submits_patch_with_session_cookies(self):
        page = MagicMock()
        page.evaluate.return_value = {
            "action": "http://host.docker.internal:3000/members/52",
            "method": "patch",
            "data": {
                "authenticity_token": "token",
                "member[first_name]": "Bob",
            },
        }
        response = MagicMock()
        response.status = 302
        response.url = "http://host.docker.internal:3000/members/52"
        response.ok = False
        response.headers = {"location": "http://host.docker.internal:3000/members/52"}
        response.text.return_value = ""
        page.request.fetch.return_value = response

        result = submit_rails_form(page, expected_path="/members/52")

        page.request.fetch.assert_called_once_with(
            "http://host.docker.internal:3000/members/52",
            method="PATCH",
            form={"authenticity_token": "token", "member[first_name]": "Bob"},
            max_redirects=0,
        )
        assert result["submitted"] is True
        assert result["http_status"] == 302
        assert result["ok"] is True

    def test_raises_when_wrong_form_action(self):
        page = MagicMock()
        page.evaluate.return_value = {
            "action": "http://host.docker.internal:3000/session",
            "method": "post",
            "data": {"email": "x"},
        }

        with pytest.raises(TargetValidationError, match="POST /v1/session"):
            submit_rails_form(page, expected_path="/members/52")

    def test_falls_back_to_click_when_no_form(self):
        page = MagicMock()
        page.evaluate.return_value = None
        page.locator.return_value.first.click.return_value = None

        result = submit_rails_form(page)

        assert result["submitted"] is False
        page.locator.return_value.first.click.assert_called_once()
