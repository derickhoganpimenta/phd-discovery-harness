"""Tests for pagination detector."""

from agent.explorer.pagination_detector import detect_pagination


class FakePage:
    def __init__(self, url: str, html: str = ""):
        self.url = url
        self._html = html

    def evaluate(self, script: str):
        if "rel=\"next\"" in script or "rel='next'" in script:
            return "http://example.com/members?page=2"
        if "showing" in script.lower():
            return "Showing 1-25 of 120"
        if "page=" in script:
            return ["http://example.com/members?page=2"]
        return None


def test_detect_page_param_from_url():
    page = FakePage("http://example.com/members?page=2")
    result = detect_pagination(page, "/members", "http://example.com")
    assert result["has_pagination"] is True
    assert result["param_name"] == "page"
    assert result["current_page"] == 2


def test_detect_next_link():
    page = FakePage("http://example.com/members")
    result = detect_pagination(page, "/members", "http://example.com")
    assert result["has_pagination"] is True
    assert result["style"] == "next_link"
    assert result["next_url"] == "http://example.com/members?page=2"
