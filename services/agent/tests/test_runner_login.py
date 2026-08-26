"""Tests for login page detection."""

from agent.explorer.runner import login_page_detected


def test_login_page_detected_by_url():
    assert login_page_detected("http://localhost:3000/session/new", "Welcome")


def test_login_page_detected_by_body():
    body = "Sign in\nEmail\nPassword\nLog in"
    assert login_page_detected("http://localhost:3000/", body)


def test_login_page_not_detected_on_dashboard():
    assert not login_page_detected("http://localhost:3000/members", "Members list")
