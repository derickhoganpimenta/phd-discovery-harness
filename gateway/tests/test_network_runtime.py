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


def test_find_manifest_operation_does_not_confuse_members_and_memberships():
    manifest = {
        "operations": {
            "member.list": {
                "method": "GET",
                "path": "/demo/v1/members",
                "networkDiscovery": {"target_path": "/api/members"},
            },
            "membership.list": {
                "method": "GET",
                "path": "/demo/v1/memberships",
                "networkDiscovery": {"target_path": "/api/memberships"},
            },
            "member.view": {
                "method": "GET",
                "path": "/demo/v1/members/{id}",
                "networkDiscovery": {"target_path": "/api/members/{id}"},
            },
        }
    }
    members = find_manifest_operation(manifest, "GET", "members")
    memberships = find_manifest_operation(manifest, "GET", "memberships")
    member = find_manifest_operation(manifest, "GET", "members/10")
    assert members["networkDiscovery"]["target_path"] == "/api/members"
    assert memberships["networkDiscovery"]["target_path"] == "/api/memberships"
    assert member["networkDiscovery"]["target_path"] == "/api/members/{id}"


def test_flatten_nested_resource_body():
    from network_runtime import _flatten_json_body

    assert _flatten_json_body({"member": {"first_name": "Ada"}, "member[email]": "ada@example.com"}) == {
        "first_name": "Ada",
        "email": "ada@example.com",
    }
