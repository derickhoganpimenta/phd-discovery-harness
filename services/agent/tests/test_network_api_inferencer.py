"""Tests for network API inferencer."""

from agent.explorer.network_api_inferencer import infer_operations_from_network, merge_network_operations


def test_infer_list_operation_from_api_json():
    entries = [
        {
            "method": "GET",
            "url": "http://example.com/api/members.json",
            "status": 200,
            "body_sample": {"members": [{"id": 1, "name": "Alice"}]},
        }
    ]
    ops = infer_operations_from_network(entries, "http://example.com")
    assert len(ops) == 1
    assert ops[0]["name"] == "member.list"
    assert ops[0]["path"] == "/members"
    assert ops[0]["networkDiscovery"]["target_path"] == "/api/members.json"


def test_infer_legacy_applet_backend():
    entries = [
        {
            "method": "GET",
            "url": "http://legacy.local/api/legacy/members.json",
            "status": 200,
            "body_sample": {"members": [{"id": 101}]},
        }
    ]
    ops = infer_operations_from_network(entries, "http://legacy.local")
    assert ops[0]["path"] == "/members"
    assert ops[0]["networkDiscovery"]["source"] == "network_capture"


def test_merge_network_operations():
    existing = [{"name": "member.list", "method": "GET", "path": "/members"}]
    network = [
        {
            "name": "member.list",
            "method": "GET",
            "path": "/members",
            "networkDiscovery": {"target_path": "/api/members"},
        }
    ]
    merged = merge_network_operations(existing, network)
    assert merged[0]["networkDiscovery"]["target_path"] == "/api/members"
