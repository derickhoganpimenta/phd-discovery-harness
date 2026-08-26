"""Gateway adapter registry tests."""

from adapters.registry import get_adapter


def test_rails_html_adapter():
    adapter = get_adapter("server_html")
    assert adapter.list_row_selector() == "table tbody tr"


def test_spa_next_adapter():
    adapter = get_adapter("spa_next")
    assert "list-row" in adapter.list_row_selector()
