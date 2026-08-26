"""Publish API access events for real-time monitoring."""

from __future__ import annotations

import json
import os
import time

from kafka import KafkaProducer

BROKERS = os.environ.get("KAFKA_BROKERS", "redpanda:9092").split(",")
TOPIC = "api.access"


def access_logging_enabled() -> bool:
    return os.environ.get("API_ACCESS_LOG_ENABLED", "true").lower() not in ("0", "false", "no")


def extract_slug(path: str) -> str | None:
    if not path or path == "/health":
        return None
    segment = path.lstrip("/").split("/", 1)[0]
    return segment or None


def log_level(status_code: int) -> str:
    if status_code >= 500:
        return "error"
    if status_code >= 400:
        return "warn"
    return "info"


def build_message(method: str, path: str, status_code: int, duration_ms: int, *, cache_hit: bool = False) -> str:
    suffix = " (cached)" if cache_hit else ""
    return f"{method} {path} → {status_code} ({duration_ms}ms){suffix}"


def session_subject(authorization: str | None) -> str | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    return token or None


def platform_key_prefix(x_platform_api_key: str | None) -> str | None:
    if not x_platform_api_key:
        return None
    return x_platform_api_key[:8]


def publish_access_log(slug: str, log: dict) -> None:
    if not access_logging_enabled():
        return

    producer = KafkaProducer(
        bootstrap_servers=BROKERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )
    try:
        producer.send(TOPIC, {"target_system_slug": slug, "event": "log", "log": log})
        producer.flush()
    finally:
        producer.close()


async def log_access_request(request, call_next):
    if not access_logging_enabled():
        return await call_next(request)

    slug = extract_slug(request.url.path)
    if not slug:
        return await call_next(request)

    started = time.perf_counter()
    cache_hit = False
    status_code = 500

    try:
        if not hasattr(request.state, "cache_hit"):
            request.state.cache_hit = False
        response = await call_next(request)
        status_code = response.status_code
        cache_hit = bool(getattr(request.state, "cache_hit", False))
        return response
    except Exception:
        status_code = 500
        raise
    finally:
        duration_ms = max(int((time.perf_counter() - started) * 1000), 0)
        try:
            publish_access_log(
                slug,
                {
                    "level": log_level(status_code),
                    "event_type": "api.request",
                    "message": build_message(
                        request.method,
                        request.url.path,
                        status_code,
                        duration_ms,
                        cache_hit=cache_hit,
                    ),
                    "method": request.method,
                    "path": request.url.path,
                    "http_status": status_code,
                    "duration_ms": duration_ms,
                    "cache_hit": cache_hit,
                    "session_subject": session_subject(request.headers.get("authorization")),
                    "platform_key_prefix": platform_key_prefix(request.headers.get("x-platform-api-key")),
                    "client_ip": request.client.host if request.client else None,
                },
            )
        except Exception:
            pass
