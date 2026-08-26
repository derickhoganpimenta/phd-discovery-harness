"""Gateway network runtime tests."""

from __future__ import annotations

from network_runtime import find_manifest_operation


def test_find_manifest_operation_by_gateway_path():
    manifest = {
        "operations": {
            "member.list": {
                "method": "GET",
                "path": "/demo/v1/members",
                "target_path": "/members",
                "networkDiscovery": {"target_path": "/api/members.json"},
            }
        }
    }
    op = find_manifest_operation(manifest, "GET", "members")
    assert op is not None
    assert op["networkDiscovery"]["target_path"] == "/api/members.json"
