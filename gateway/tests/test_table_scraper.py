"""Tests for structured HTML table extraction."""

from __future__ import annotations

from table_scraper import (
    build_row_record,
    extract_id_from_href,
    parse_table_data,
    pick_primary_link,
)


SAMPLE_TABLE = {
    "headers": ["Title", "Starts", "Status", "Enrollment"],
    "rows": [
        {
            "cells": [
                {
                    "text": "Boxing Basics",
                    "links": [{"text": "Boxing Basics", "href": "/class_sessions/10"}],
                },
                {"text": "September 06, 2025 11:00", "links": []},
                {"text": "Scheduled", "links": []},
                {"text": "2 / 10", "links": []},
            ],
            "links": [{"text": "Boxing Basics", "href": "/class_sessions/10"}],
        }
    ],
}


class TestExtractIdFromHref:
    def test_extracts_resource_id(self):
        assert extract_id_from_href("/class_sessions/10", "/class_sessions") == 10

    def test_extracts_without_prefix(self):
        assert extract_id_from_href("/members/42") == 42


class TestPickPrimaryLink:
    def test_prefers_resource_prefix_match(self):
        links = [
            {"text": "Alice", "href": "/members/3"},
            {"text": "Gold Plan", "href": "/memberships/8"},
        ]
        primary = pick_primary_link(links, "/memberships")
        assert primary["href"] == "/memberships/8"


class TestParseTableData:
    def test_builds_structured_records_with_id(self):
        records = parse_table_data(
            SAMPLE_TABLE,
            resource_prefix="/class_sessions",
            base_url="http://host.docker.internal:3000/class_sessions",
        )
        assert len(records) == 1
        record = records[0]
        assert record["id"] == 10
        assert record["title"] == "Boxing Basics"
        assert record["status"] == "Scheduled"
        assert record["url"].endswith("/class_sessions/10")
        assert "Boxing Basics" in record["raw"]

    def test_build_row_record_without_links(self):
        row = {
            "cells": [{"text": "Plain row", "links": []}],
            "links": [],
        }
        record = build_row_record(row, ["Name"], resource_prefix="/members")
        assert record["name"] == "Plain row"
        assert "id" not in record
