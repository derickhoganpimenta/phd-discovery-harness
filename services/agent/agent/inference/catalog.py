"""Full operational catalog aligned with pilot ground truth."""

from __future__ import annotations

ENTITIES = [
    {"name": "User", "attributes": ["name", "email", "role"]},
    {"name": "Member", "attributes": ["first_name", "last_name", "email", "phone", "status"]},
    {"name": "MembershipPlan", "attributes": ["name", "description", "monthly_price", "active"]},
    {"name": "Membership", "attributes": ["status", "starts_on", "ends_on", "suspension_reason"]},
    {"name": "ClassSession", "attributes": ["title", "description", "starts_at", "ends_at", "capacity", "status"]},
    {"name": "Enrollment", "attributes": ["member_id", "class_session_id", "status"]},
    {"name": "NotificationLog", "attributes": ["notification_type", "subject", "body", "status"]},
]

JSON_BODY = {"content": {"application/json": {"schema": {"type": "object"}}}}

LIST_LINKED_ITEM = {
    "type": "object",
    "properties": {
        "id": {"type": "integer", "description": "Resource id extracted from row link href when present"},
        "url": {"type": "string", "description": "Detail page URL for the row when a link is present"},
        "raw": {"type": "string", "description": "Tab-separated row text fallback"},
        "links": {
            "type": "array",
            "description": "Other links found in the row (related records)",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "href": {"type": "string"},
                    "id": {"type": "integer"},
                },
            },
        },
    },
}


def list_response_schema(resource_key: str, extra_properties: dict | None = None) -> dict:
    item_properties = {**LIST_LINKED_ITEM["properties"], **(extra_properties or {})}
    return {
        "type": "object",
        "properties": {
            resource_key: {"type": "array", "items": {"type": "object", "properties": item_properties}},
            "count": {"type": "integer"},
        },
    }


OPERATIONS = [
    {
        "name": "member.search",
        "method": "GET",
        "path": "/members",
        "parameters": [
            {"name": "q", "in": "query", "required": False, "schema": {"type": "string"}, "description": "Search query"},
        ],
        "responseSchema": list_response_schema(
            "members",
            {
                "name": {"type": "string"},
                "email": {"type": "string"},
            },
        ),
    },
    {
        "name": "member.list",
        "method": "GET",
        "path": "/members",
        "parameters": [
            {"name": "q", "in": "query", "required": False, "schema": {"type": "string"}, "description": "Search query"},
            {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1, "default": 1}},
            {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1}},
        ],
        "responseSchema": list_response_schema(
            "members",
            {
                "name": {"type": "string"},
                "email": {"type": "string"},
                "phone": {"type": "string"},
                "status": {"type": "string"},
            },
        ),
    },
    {
        "name": "member.view",
        "method": "GET",
        "path": "/members/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "member.create",
        "method": "POST",
        "path": "/members",
        "requestBody": {
            **JSON_BODY,
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["first_name", "last_name", "email"],
                        "properties": {
                            "first_name": {"type": "string"},
                            "last_name": {"type": "string"},
                            "email": {"type": "string", "format": "email"},
                            "phone": {"type": "string"},
                            "status": {"type": "string", "enum": ["active", "inactive"]},
                        },
                    }
                }
            },
        },
    },
    {
        "name": "member.update",
        "method": "PATCH",
        "path": "/members/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "first_name": {"type": "string"},
                            "last_name": {"type": "string"},
                            "email": {"type": "string", "format": "email"},
                            "phone": {"type": "string"},
                            "status": {"type": "string", "enum": ["active", "inactive"]},
                        },
                    }
                }
            },
        },
    },
    {
        "name": "membership.view",
        "method": "GET",
        "path": "/memberships/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "membership.suspend",
        "method": "PATCH",
        "path": "/memberships/{id}/suspend",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["reason"],
                        "properties": {"reason": {"type": "string"}},
                    }
                }
            },
        },
    },
    {
        "name": "membership.reactivate",
        "method": "PATCH",
        "path": "/memberships/{id}/reactivate",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "membership.cancel",
        "method": "PATCH",
        "path": "/memberships/{id}/cancel",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "class_session.list",
        "method": "GET",
        "path": "/class_sessions",
        "responseSchema": list_response_schema(
            "class_sessions",
            {
                "title": {"type": "string"},
                "starts": {"type": "string"},
                "status": {"type": "string"},
                "enrollment": {"type": "string"},
            },
        ),
    },
    {
        "name": "class_session.view",
        "method": "GET",
        "path": "/class_sessions/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "class_session.create",
        "method": "POST",
        "path": "/class_sessions",
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["title", "starts_at", "ends_at", "capacity"],
                        "properties": {
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "starts_at": {"type": "string", "format": "date-time"},
                            "ends_at": {"type": "string", "format": "date-time"},
                            "capacity": {"type": "integer", "minimum": 1},
                        },
                    }
                }
            },
        },
    },
    {
        "name": "class_session.update",
        "method": "PATCH",
        "path": "/class_sessions/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "starts_at": {"type": "string", "format": "date-time"},
                            "ends_at": {"type": "string", "format": "date-time"},
                            "capacity": {"type": "integer", "minimum": 1},
                        },
                    }
                }
            },
        },
    },
    {
        "name": "class_session.cancel",
        "method": "PATCH",
        "path": "/class_sessions/{id}/cancel",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["cancellation_reason"],
                        "properties": {
                            "cancellation_reason": {"type": "string"},
                            "notify_members": {"type": "boolean"},
                        },
                    }
                }
            },
        },
    },
    {
        "name": "enrollment.create",
        "method": "POST",
        "path": "/class_sessions/{id}/enrollments",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["member_id"],
                        "properties": {"member_id": {"type": "integer"}},
                    }
                }
            },
        },
    },
    {
        "name": "enrollment.cancel",
        "method": "DELETE",
        "path": "/enrollments/{id}",
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
    },
    {
        "name": "notification_log.list",
        "method": "GET",
        "path": "/notification_logs",
        "responseSchema": list_response_schema(
            "notification_logs",
            {
                "member": {"type": "string"},
                "type": {"type": "string"},
                "subject": {"type": "string"},
                "status": {"type": "string"},
                "created": {"type": "string"},
            },
        ),
    },
]
