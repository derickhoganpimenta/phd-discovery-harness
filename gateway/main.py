"""FastAPI gateway for generated APIs per slug."""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Any

import redis
from fastapi import Body, FastAPI, Header, HTTPException, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, PlainTextResponse
from kafka import KafkaConsumer

from access_log import log_access_request
from browser_adapter import SESSIONS, login_target, resolve_target_session
from config_loader import get_target, invalidate_cache
from errors import InvalidTargetCredentials, TargetValidationError
from logging_config import configure_logging
from metrics import record_request, render_metrics
from operation_executor import execute_operation

configure_logging()

app = FastAPI(title="PhD Discovery API Gateway", docs_url=None)
redis_client = redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/1"))


@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    started = time.time()
    response = await log_access_request(request, call_next)
    record_request(status_code=response.status_code, duration_seconds=time.time() - started)
    return response


def rate_limit(key: str, limit: int = 60, window: int = 60):
    now = int(time.time())
    bucket = f"rl:{key}:{now // window}"
    count = redis_client.incr(bucket)
    if count == 1:
        redis_client.expire(bucket, window)
    if count > limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")


def verify_platform_key(target: dict, x_platform_api_key: str | None):
    if target.get("access_mode") in (1, 2):
        if not x_platform_api_key:
            raise HTTPException(status_code=401, detail="Platform API key required (X-Platform-Api-Key)")


def require_target_session(slug: str, authorization: str | None) -> str:
    try:
        return resolve_target_session(slug, authorization)
    except ValueError as exc:
        message = str(exc)
        if message == "target session required":
            detail = f"Target session required. Call POST /{slug}/v1/session first."
        else:
            detail = message
        raise HTTPException(status_code=401, detail=detail) from exc


def kafka_reload_listener():
    brokers = os.environ.get("KAFKA_BROKERS", "redpanda:9092").split(",")
    while True:
        try:
            consumer = KafkaConsumer(
                "gateway.reload",
                bootstrap_servers=brokers,
                group_id="gateway-reload",
                auto_offset_reset="latest",
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            )
            for msg in consumer:
                invalidate_cache(msg.value.get("slug"))
        except Exception:
            time.sleep(5)


if os.environ.get("KAFKA_RELOAD_ENABLED", "true").lower() not in ("0", "false", "no"):
    threading.Thread(target=kafka_reload_listener, daemon=True).start()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return PlainTextResponse(render_metrics(), media_type="text/plain; version=0.0.4")


@app.get("/{slug}/docs")
def swagger_docs(slug: str):
    target = get_target(slug)
    if not target or not target.get("openapi_spec"):
        raise HTTPException(status_code=404, detail="API not found")
    return get_swagger_ui_html(openapi_url=f"/{slug}/openapi.json", title=f"{slug} API")


@app.get("/{slug}/openapi.json")
def openapi_json(slug: str):
    target = get_target(slug)
    if not target or not target.get("openapi_spec"):
        raise HTTPException(status_code=404, detail="API not found")
    return target["openapi_spec"]


@app.get("/{slug}/postman.json")
def postman_json(slug: str):
    target = get_target(slug)
    manifest = (target or {}).get("runtime_manifest") or {}
    collection = manifest.get("postman_collection")
    if not target or not collection:
        raise HTTPException(status_code=404, detail="Postman collection not found")
    return collection


@app.post("/{slug}/v1/session")
def create_session(
    slug: str,
    payload: dict[str, Any] = Body(default_factory=dict),
    x_platform_api_key: str | None = Header(default=None, alias="X-Platform-Api-Key"),
):
    target = get_target(slug)
    if not target:
        raise HTTPException(status_code=404, detail="Unknown target")
    verify_platform_key(target, x_platform_api_key)
    try:
        token = login_target(
            slug,
            target,
            payload.get("email"),
            payload.get("password"),
            browser_channel=payload.get("browser_channel"),
        )
    except InvalidTargetCredentials as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Target login failed: {exc}") from exc
    session = SESSIONS.get(token) or {}
    return {
        "token": token,
        "type": "target_session",
        "browser_channel": session.get("browser_channel", "chromium"),
    }


@app.api_route("/{slug}/v1/{path:path}", methods=["GET", "POST", "PATCH", "PUT", "DELETE"])
def execute_api_operation(
    slug: str,
    path: str,
    request: Request,
    authorization: str | None = Header(default=None),
    x_platform_api_key: str | None = Header(default=None, alias="X-Platform-Api-Key"),
    payload: dict[str, Any] | None = Body(default=None),
):
    if path == "session" and request.method.upper() == "POST":
        raise HTTPException(status_code=405, detail="Use dedicated session route")

    rate_limit(f"{slug}:{path}:{request.method}")
    target = get_target(slug)
    if not target:
        raise HTTPException(status_code=404, detail="Unknown target")
    verify_platform_key(target, x_platform_api_key)
    token = require_target_session(slug, authorization)

    query = dict(request.query_params)
    body = payload or {}

    cache_key = f"cache:{slug}:{request.method}:{path}:{token}:{json.dumps(query, sort_keys=True)}:{json.dumps(body, sort_keys=True)}"
    if request.method.upper() == "GET":
        cached = redis_client.get(cache_key)
        if cached:
            request.state.cache_hit = True
            return JSONResponse(content=json.loads(cached))

    try:
        payload = execute_operation(token, request.method, path, query=query, body=body)
    except ValueError as exc:
        if "Unsupported operation" in str(exc):
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except TargetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Target request failed: {exc}") from exc

    if request.method.upper() == "GET":
        redis_client.setex(cache_key, 30, json.dumps(payload))
    return payload
