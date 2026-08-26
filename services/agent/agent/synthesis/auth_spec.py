"""Gateway authentication metadata for generated OpenAPI specs."""

from __future__ import annotations

TARGET_SESSION_SCHEME = "TargetSession"
PLATFORM_API_KEY_SCHEME = "PlatformApiKey"


def security_schemes() -> dict:
    return {
        TARGET_SESSION_SCHEME: {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "target_session",
            "description": (
                "Target session token returned by POST /{slug}/v1/session. "
                "Use the email and password of a user on the target system."
            ),
        },
        PLATFORM_API_KEY_SCHEME: {
            "type": "apiKey",
            "in": "header",
            "name": "X-Platform-Api-Key",
            "description": "Platform API key. Required when the target access mode is restricted.",
        },
    }


def session_path(slug: str) -> str:
    return f"/{slug}/v1/session"


def inject_gateway_auth(
    slug: str,
    openapi: dict,
    *,
    requires_platform_key: bool = False,
    target_requires_login: bool = False,
) -> dict:
    """Add session endpoint, security schemes, and per-operation auth requirements."""
    paths = openapi.setdefault("paths", {})
    session = session_path(slug)

    session_security = [{PLATFORM_API_KEY_SCHEME: []}] if requires_platform_key else []
    paths[session] = {
        "post": {
            "operationId": "create_session",
            "summary": "Authenticate with target system credentials",
            "description": (
                "Exchange target-system login credentials for a session token. "
                "Use that token as `Authorization: Bearer <token>` on all other endpoints. "
                "For public targets, call with an empty body to obtain an anonymous session."
            ),
            "tags": ["Authentication"],
            "security": session_security,
            "requestBody": {
                "required": target_requires_login,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "email": {"type": "string", "format": "email"},
                                "password": {"type": "string", "format": "password"},
                            },
                        }
                    }
                },
            },
            "responses": {
                "200": {
                    "description": "Session created",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "token": {"type": "string"},
                                    "type": {"type": "string", "enum": ["target_session"]},
                                },
                                "required": ["token", "type"],
                            }
                        }
                    },
                },
                "400": {"description": "Missing target credentials"},
                "401": {"description": "Invalid credentials or missing platform API key"},
            },
        }
    }

    operation_security = _operation_security(requires_platform_key)
    for path, methods in paths.items():
        if path == session:
            continue
        for operation in methods.values():
            if not isinstance(operation, dict):
                continue
            operation["security"] = operation_security

    openapi["components"] = {"securitySchemes": security_schemes()}
    openapi.setdefault("tags", [])
    if not any(tag.get("name") == "Authentication" for tag in openapi["tags"]):
        openapi["tags"].append({"name": "Authentication", "description": "Target system login"})

    return openapi


def _operation_security(requires_platform_key: bool) -> list[dict]:
    requirement = {TARGET_SESSION_SCHEME: []}
    if requires_platform_key:
        requirement[PLATFORM_API_KEY_SCHEME] = []
    return [requirement]
