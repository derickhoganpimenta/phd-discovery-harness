"""Tests for login page detection."""

from agent.explorer.runner import login_page_detected, still_on_login_page


def test_login_page_detected_by_url():
    assert login_page_detected("http://localhost:3000/session/new", "Welcome")


def test_login_page_detected_by_body():
    body = "Sign in\nEmail\nPassword\nLog in"
    assert login_page_detected("http://localhost:3000/", body)


def test_login_page_not_detected_on_dashboard():
    assert not login_page_detected("http://localhost:3000/members", "Members list")


def test_still_on_login_page_by_path():
    assert still_on_login_page("http://host.docker.internal:3001/session/new")
    assert still_on_login_page("http://host.docker.internal:3001/login")
    assert not still_on_login_page("http://host.docker.internal:3001/members")
