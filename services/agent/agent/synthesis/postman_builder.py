"""Build Postman Collection v2.1 from generated OpenAPI specs."""

from __future__ import annotations

import json

from agent.synthesis.auth_spec import session_path

POSTMAN_SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"


def build_postman_collection(
    slug: str,
    openapi: dict,
    base_url: str = "http://api.localhost:8080",
    *,
    requires_platform_key: bool = False,
    target_requires_login: bool = False,
) -> dict:
    title = openapi.get("info", {}).get("title", f"Generated API — {slug}")
    items = [_authentication_folder(slug, base_url, target_requires_login, requires_platform_key)]

    for path, methods in sorted(openapi.get("paths", {}).items()):
        if path == session_path(slug):
            continue
        for method, operation in sorted(methods.items()):
            if method.startswith("x-") or method == "parameters":
                continue

            headers = _authorized_headers(requires_platform_key)
            request: dict = {
                "method": method.upper(),
                "header": headers,
                "url": _build_url(base_url, path),
                "description": operation.get("summary") or operation.get("operationId") or path,
            }

            query = []
            path_vars = []
            for param in operation.get("parameters", []):
                if param.get("in") == "query":
                    query.append(
                        {
                            "key": param["name"],
                            "value": "",
                            "description": param.get("description", ""),
                            "disabled": not param.get("required", False),
                        }
                    )
                if param.get("in") == "path":
                    path_vars.append(
                        {
                            "key": param["name"],
                            "value": "1",
                            "description": param.get("description", ""),
                        }
                    )
            if query:
                request["url"]["query"] = query
            if path_vars:
                request["url"]["variable"] = path_vars

            body_schema = (
                operation.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema", {})
            )
            if body_schema:
                example = _example_from_schema(body_schema)
                request["header"].append({"key": "Content-Type", "value": "application/json"})
                request["body"] = {"mode": "raw", "raw": json.dumps(example, indent=2)}

            items.append(
                {
                    "name": operation.get("summary") or operation.get("operationId") or f"{method.upper()} {path}",
                    "request": request,
                }
            )

    return {
        "info": {
            "name": title,
            "description": (
                f"Postman collection for {slug}. Run 'Create session' first, then call the data endpoints."
            ),
            "schema": POSTMAN_SCHEMA,
        },
        "item": items,
        "variable": [
            {"key": "baseUrl", "value": base_url},
            {"key": "targetSessionToken", "value": ""},
            {"key": "platformApiKey", "value": ""},
        ],
        "auth": {
            "type": "bearer",
            "bearer": [{"key": "token", "value": "{{targetSessionToken}}", "type": "string"}],
        },
    }


def _authentication_folder(
    slug: str,
    base_url: str,
    target_requires_login: bool,
    requires_platform_key: bool,
) -> dict:
    path = session_path(slug)
    body = {"email": "user@example.com", "password": "secret"} if target_requires_login else {}

    headers = [{"key": "Content-Type", "value": "application/json"}]
    if requires_platform_key:
        headers.append({"key": "X-Platform-Api-Key", "value": "{{platformApiKey}}"})

    return {
        "name": "Authentication",
        "item": [
            {
                "name": "Create session",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "type": "text/javascript",
                            "exec": [
                                "const body = pm.response.json();",
                                "pm.collectionVariables.set('targetSessionToken', body.token);",
                                "pm.test('session token received', function () {",
                                "  pm.expect(body.token).to.be.a('string').and.not.empty;",
                                "});",
                            ],
                        },
                    }
                ],
                "request": {
                    "auth": {"type": "noauth"},
                    "method": "POST",
                    "header": headers,
                    "body": {"mode": "raw", "raw": json.dumps(body, indent=2)},
                    "url": _build_url(base_url, path),
                    "description": (
                        "Authenticate with credentials from the target system. "
                        "The returned token is saved to the targetSessionToken collection variable."
                    ),
                },
            }
        ],
    }


def _build_url(base_url: str, path: str) -> dict:
    normalized_base = base_url.rstrip("/")
    raw = f"{normalized_base}{path}"
    segments = [segment for segment in path.split("/") if segment]

    return {
        "raw": raw,
        "host": [normalized_base],
        "path": segments,
    }


def _authorized_headers(requires_platform_key: bool) -> list[dict]:
    headers = [{"key": "Authorization", "value": "Bearer {{targetSessionToken}}"}]
    if requires_platform_key:
        headers.append({"key": "X-Platform-Api-Key", "value": "{{platformApiKey}}"})
    return headers


def _example_from_schema(schema: dict) -> dict:
    example = {}
    for name, meta in schema.get("properties", {}).items():
        if meta.get("type") == "integer":
            example[name] = 1
        elif meta.get("type") == "boolean":
            example[name] = False
        elif meta.get("format") == "email":
            example[name] = "user@example.com"
        elif meta.get("format") == "date-time":
            example[name] = "2030-01-15T10:00:00"
        else:
            example[name] = name.replace("_", " ").title()
    return example
