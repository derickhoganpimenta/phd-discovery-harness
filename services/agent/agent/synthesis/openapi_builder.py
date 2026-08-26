"""OpenAPI synthesis from operational model."""

from __future__ import annotations

import copy
import os

from agent.synthesis.auth_spec import inject_gateway_auth
from agent.synthesis.postman_builder import build_postman_collection


def synthesize(
    slug: str,
    model: dict,
    *,
    api_base_url: str | None = None,
    requires_platform_key: bool = False,
    target_requires_login: bool = False,
) -> tuple[dict, dict]:
    paths = {}
    manifest = {"adapter": "browser", "operations": {}}
    base_url = api_base_url or default_api_base_url(slug)

    for op in model.get("operations", []):
        name = op["name"]
        path = f"/{slug}/v1{op['path']}"
        method = op.get("method", "GET").lower()
        operation = {
            "operationId": name.replace(".", "_"),
            "summary": name,
            "tags": [name.split(".")[0]],
            "responses": {
                "200": {"description": "Success"},
                "201": {"description": "Created"},
                "422": {"description": "Validation error"},
            },
        }
        if op.get("parameters"):
            operation["parameters"] = copy.deepcopy(op["parameters"])
        if op.get("requestBody"):
            operation["requestBody"] = copy.deepcopy(op["requestBody"])
        if op.get("responseSchema"):
            operation["responses"]["200"]["content"] = {
                "application/json": {"schema": copy.deepcopy(op["responseSchema"])},
            }

        paths.setdefault(path, {})[method] = operation
        manifest["operations"][name] = {
            "path": path,
            "method": method.upper(),
            "target_path": op["path"],
            "parameters": op.get("parameters", []),
            "requestBody": op.get("requestBody"),
            "responseSchema": op.get("responseSchema"),
            "listDiscovery": op.get("listDiscovery"),
            "networkDiscovery": op.get("networkDiscovery"),
        }

    transitions = [t for t in model.get("transitions", []) if t.get("entity")]
    manifest["ui_profile"] = model.get("ui_profile")
    openapi = {
        "openapi": "3.1.0",
        "info": {
            "title": f"Generated API — {slug}",
            "version": "1.0.0",
            "description": (
                "Authenticate first via POST /{slug}/v1/session, then pass the returned token "
                "as Authorization: Bearer <token> on all data endpoints."
            ).format(slug=slug),
            "x-state-transitions": transitions,
        },
        "paths": paths,
    }
    inject_gateway_auth(
        slug,
        openapi,
        requires_platform_key=requires_platform_key,
        target_requires_login=target_requires_login,
    )
    manifest["postman_collection"] = build_postman_collection(
        slug,
        openapi,
        base_url=base_url,
        requires_platform_key=requires_platform_key,
        target_requires_login=target_requires_login,
    )
    return openapi, manifest


def default_api_base_url(slug: str) -> str:
    host = os.environ.get("API_HOST", "api.localhost")
    port = os.environ.get("CADDY_PORT", "8080")
    if "localhost" in host:
        return f"http://{host}:{port}"
    return f"https://{host}"
