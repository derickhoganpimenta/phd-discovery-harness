"""Database access for discovery worker."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://harness:harness@localhost:5432/harness_development"
).replace("postgres://", "postgresql://", 1)
if DATABASE_URL.startswith("postgresql://"):
    # Pin the driver installed in requirements.txt; SQLAlchemy 2.1 otherwise
    # may select psycopg (v3), which is not part of the worker image.
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def fetch_discovery_run(session: Session, run_id: int) -> dict | None:
    row = session.execute(
        text("""
            SELECT dr.id, dr.target_system_id, dr.exploration_level, dr.status,
                   ts.slug, ts.normalized_url, ts.target_login_email, ts.target_login_password,
                   ts.target_login_url, ts.access_mode, ts.context_prompt, ts.allow_temp_record_probing,
                   ts.name AS target_name, ts.browser_channel, ts.discovery_mode, ts.llm_inference_enabled,
                   ts.llm_model_override, ts.max_list_pages_override, ts.target_forward_headers_json,
                   ts.ui_surface_hint,
                   u.email AS owner_email,
                   ast.llm_provider AS agent_llm_provider,
                   ast.llm_model AS agent_llm_model,
                   ast.llm_api_key AS agent_llm_api_key,
                   ast.llm_api_base AS agent_llm_api_base,
                   ast.default_discovery_mode AS agent_default_discovery_mode,
                   ast.default_max_list_pages AS agent_default_max_list_pages,
                   ast.default_max_agent_steps AS agent_default_max_agent_steps
            FROM discovery_runs dr
            JOIN target_systems ts ON ts.id = dr.target_system_id
            JOIN users u ON u.id = ts.owner_id
            LEFT JOIN agent_settings ast ON ast.user_id = u.id
            WHERE dr.id = :id
        """),
        {"id": run_id},
    ).mappings().first()
    if not row:
        return None
    return overlay_platform_secrets(dict(row))


def fetch_run_observations(session: Session, run_id: int) -> list[dict]:
    rows = session.execute(
        text("""
            SELECT sequence, page_url, action_json, state_json, evidence_ref
            FROM observations WHERE discovery_run_id = :run_id ORDER BY sequence
        """),
        {"run_id": run_id},
    ).mappings().all()
    return [
        {
            "sequence": row["sequence"],
            "page_url": row["page_url"],
            "action": row["action_json"],
            "state": row["state_json"],
            "evidence_ref": row["evidence_ref"],
        }
        for row in rows
    ]


SECRET_OVERLAY_KEYS = (
    "target_login_email",
    "target_login_password",
    "target_login_url",
    "target_forward_headers_json",
    "agent_llm_api_key",
)


def overlay_platform_secrets(run: dict) -> dict:
    """Replace Rails-encrypted SQL values with decrypted fields from the platform."""
    platform = os.environ.get("PLATFORM_URL", "").rstrip("/")
    if not platform or not run.get("id"):
        return run

    url = f"{platform}/internal/discovery_runs/{run['id']}/config"
    token = os.environ.get("INTERNAL_API_TOKEN", "dev-internal-token")
    request = urllib.request.Request(
        url,
        headers={
            "X-Internal-Token": token,
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return run

    for key in SECRET_OVERLAY_KEYS:
        if payload.get(key) is not None:
            run[key] = payload[key]
    return run


def log_event(session: Session, run_id: int, level: str, event_type: str, message: str, **kwargs):
    level_map = {"info": 0, "warn": 1, "error": 2}
    now = datetime.now(timezone.utc)
    row = session.execute(
        text("""
            INSERT INTO discovery_run_logs
            (discovery_run_id, level, event_type, message, details_json, screenshot_ref, page_url, http_status, created_at, updated_at)
            VALUES (:run_id, :level, :event_type, :message, CAST(:details AS jsonb), :screenshot, :page_url, :http_status, :now, :now)
            RETURNING id, created_at
        """),
        {
            "run_id": run_id,
            "level": level_map.get(level, 0),
            "event_type": event_type,
            "message": message,
            "details": kwargs.get("details_json", "{}"),
            "screenshot": kwargs.get("screenshot_ref"),
            "page_url": kwargs.get("page_url"),
            "http_status": kwargs.get("http_status"),
            "now": now,
        },
    ).mappings().first()

    log_payload = {
        "id": row["id"],
        "level": level,
        "event_type": event_type,
        "message": message,
        "page_url": kwargs.get("page_url"),
        "http_status": kwargs.get("http_status"),
        "created_at": row["created_at"].isoformat(),
    }

    def _publish(_session):
        from agent.kafka_bus import publish_progress_log

        publish_progress_log(run_id, log_payload)

    event.listen(session, "after_commit", _publish, once=True)


def save_observation(session: Session, run_id: int, sequence: int, page_url: str, action: dict, state: dict, evidence: str | None):
    session.execute(
        text("""
            INSERT INTO observations
            (discovery_run_id, sequence, page_url, action_json, state_json, evidence_ref, created_at, updated_at)
            VALUES (:run_id, :seq, :url, CAST(:action AS jsonb), CAST(:state AS jsonb), :evidence, :now, :now)
        """),
        {
            "run_id": run_id,
            "seq": sequence,
            "url": page_url,
            "action": __import__("json").dumps(action),
            "state": __import__("json").dumps(state),
            "evidence": evidence,
            "now": datetime.now(timezone.utc),
        },
    )


def save_access_report(session: Session, run_id: int, target_id: int, report: dict):
    now = datetime.now(timezone.utc)
    session.execute(
        text("""
            INSERT INTO discovery_access_reports
            (discovery_run_id, target_system_id, block_type, detected_signals, evidence_refs,
             remediation_steps, owner_message, persisted_at, created_at, updated_at)
            VALUES (:run_id, :target_id, :block_type, CAST(:signals AS jsonb), CAST(:evidence AS jsonb),
                    :remediation, :owner_msg, :now, :now, :now)
        """),
        {
            "run_id": run_id,
            "target_id": target_id,
            "block_type": report["block_type"],
            "signals": __import__("json").dumps(report.get("detected_signals", {})),
            "evidence": __import__("json").dumps(report.get("evidence_refs", {})),
            "remediation": report["remediation_steps"],
            "owner_msg": report["owner_message"],
            "now": now,
        },
    )


def update_run_status(session: Session, run_id: int, status: str, failure_category: str | None = None, error: str | None = None):
    status_map = {"pending": 0, "running": 1, "completed": 2, "failed": 3, "blocked": 4}
    fc_map = {"access_blocked": 0, "auth_failed": 1, "timeout": 2, "internal": 3}
    now = datetime.now(timezone.utc)
    session.execute(
        text("""
            UPDATE discovery_runs SET status = :status, failure_category = :fc,
                   error_message = :error, finished_at = CASE WHEN :status IN (2,3,4) THEN :now ELSE finished_at END,
                   started_at = COALESCE(started_at, CASE WHEN :status = 1 THEN :now ELSE NULL END),
                   updated_at = :now
            WHERE id = :id
        """),
        {
            "id": run_id,
            "status": status_map[status],
            "fc": fc_map.get(failure_category) if failure_category else None,
            "error": error,
            "now": now,
        },
    )


def update_target_status(session: Session, target_id: int, status: str):
    status_map = {"pending": 0, "discovering": 1, "ready": 2, "failed": 3, "blocked": 4}
    session.execute(
        text("UPDATE target_systems SET status = :status, updated_at = :now WHERE id = :id"),
        {"id": target_id, "status": status_map[status], "now": datetime.now(timezone.utc)},
    )


def save_operational_model(session: Session, run_id: int, model: dict):
    session.execute(
        text("""
            INSERT INTO operational_models (discovery_run_id, model_json, version, created_at, updated_at)
            VALUES (:run_id, CAST(:model AS jsonb), 1, :now, :now)
        """),
        {"run_id": run_id, "model": __import__("json").dumps(model), "now": datetime.now(timezone.utc)},
    )


def save_generated_api(session: Session, target_id: int, run_id: int, openapi: dict, manifest: dict):
    now = datetime.now(timezone.utc)
    session.execute(
        text("""
            INSERT INTO generated_apis
            (target_system_id, discovery_run_id, openapi_spec, runtime_manifest, published_at, created_at, updated_at)
            VALUES (:target_id, :run_id, CAST(:openapi AS jsonb), CAST(:manifest AS jsonb), :now, :now, :now)
        """),
        {
            "target_id": target_id,
            "run_id": run_id,
            "openapi": __import__("json").dumps(openapi),
            "manifest": __import__("json").dumps(manifest),
            "now": now,
        },
    )
