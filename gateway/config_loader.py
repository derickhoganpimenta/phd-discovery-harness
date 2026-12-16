"""Load target configuration and generated API specs from PostgreSQL."""

from __future__ import annotations

import json
import os
from functools import lru_cache

from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://harness:harness@localhost:5432/harness_development"
).replace("postgres://", "postgresql://", 1)
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
engine = create_engine(DATABASE_URL)


@lru_cache(maxsize=128)
def get_target(slug: str) -> dict | None:
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT ts.slug, ts.normalized_url, ts.target_login_email, ts.target_login_password,
                       ts.target_login_url, ts.access_mode, ts.custom_api_host, ts.dns_verified_at, ts.status,
                       ts.browser_channel, ts.target_forward_headers_json, ts.ui_surface_hint,
                       ga.openapi_spec, ga.runtime_manifest
                FROM target_systems ts
                LEFT JOIN LATERAL (
                    SELECT openapi_spec, runtime_manifest FROM generated_apis
                    WHERE target_system_id = ts.id ORDER BY published_at DESC NULLS LAST, id DESC LIMIT 1
                ) ga ON true
                WHERE ts.slug = :slug
            """),
            {"slug": slug},
        ).mappings().first()
    if not row:
        return None
    data = dict(row)
    if isinstance(data.get("openapi_spec"), str):
        data["openapi_spec"] = json.loads(data["openapi_spec"])
    if isinstance(data.get("runtime_manifest"), str):
        data["runtime_manifest"] = json.loads(data["runtime_manifest"])
    return data


def invalidate_cache(slug: str | None = None):
    get_target.cache_clear()
