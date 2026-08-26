"""Kafka consumer for discovery jobs."""

from __future__ import annotations

import json
import os
import time

from kafka import KafkaConsumer

from agent.kafka_bus import publish, publish_progress_status

from agent.access.detector import build_remediation
from agent.network import build_network_remediation
from agent.db import (
    fetch_discovery_run,
    get_session,
    log_event,
    save_access_report,
    save_generated_api,
    save_operational_model,
    update_run_status,
    update_target_status,
)
from agent.explorer.runner import run_exploration
from agent.inference.model_builder import infer_model
from agent.synthesis.openapi_builder import synthesize

BROKERS = os.environ.get("KAFKA_BROKERS", "localhost:9092").split(",")
GROUP = "discovery-worker"


def handle_discovery(run_id: int):
    with get_session() as session:
        run = fetch_discovery_run(session, run_id)
        if not run:
            return
        update_run_status(session, run_id, "running")
        update_target_status(session, run["target_system_id"], "discovering")

    publish_progress_status(
        run_id,
        run_status="running",
        target_status="discovering",
    )

    try:
        observations, block = run_exploration(run_id)
        if block:
            with get_session() as session:
                run = fetch_discovery_run(session, run_id)
                if block.block_type == "network_unreachable":
                    remediation = build_network_remediation(
                        run["normalized_url"],
                        run["owner_email"],
                        block.signals,
                    )
                else:
                    remediation = build_remediation(
                        block.block_type,
                        run["normalized_url"],
                        run["owner_email"],
                        block.signals,
                    )
                report = {
                    "block_type": block.block_type,
                    "detected_signals": block.signals,
                    "evidence_refs": {},
                    "remediation_steps": remediation,
                    "owner_message": block.owner_message,
                }
                save_access_report(session, run_id, run["target_system_id"], report)
                update_run_status(session, run_id, "blocked", failure_category="access_blocked", error=block.owner_message)
                update_target_status(session, run["target_system_id"], "blocked")
            publish("discovery.blocked", {"discovery_run_id": run_id, "block_type": block.block_type})
            return

        with get_session() as session:
            run = fetch_discovery_run(session, run_id)

        model = infer_model(observations, run.get("context_prompt"))
        requires_platform_key = run.get("access_mode") in (1, 2)
        target_requires_login = bool(
            run.get("target_login_email")
            and run.get("target_login_password")
            and run.get("target_login_url")
        )
        openapi, manifest = synthesize(
            run["slug"],
            model,
            requires_platform_key=requires_platform_key,
            target_requires_login=target_requires_login,
        )

        with get_session() as session:
            save_operational_model(session, run_id, model)
            save_generated_api(session, run["target_system_id"], run_id, openapi, manifest)
            update_run_status(session, run_id, "completed")
            update_target_status(session, run["target_system_id"], "ready")
            log_event(session, run_id, "info", "completed", "Discovery completed successfully")

        publish("discovery.completed", {"discovery_run_id": run_id, "slug": run["slug"]})
        publish("gateway.reload", {"slug": run["slug"]})
    except Exception as exc:
        message = str(exc)
        failure_category = "internal"
        if "timeout" in message.lower() or "Timeout" in message:
            failure_category = "timeout"
        with get_session() as session:
            run = fetch_discovery_run(session, run_id)
            if run:
                update_run_status(session, run_id, "failed", failure_category=failure_category, error=message)
                update_target_status(session, run["target_system_id"], "failed")
                log_event(session, run_id, "error", failure_category, message)
        publish("discovery.failed", {"discovery_run_id": run_id, "error": str(exc)})


def main():
    consumer = KafkaConsumer(
        "discovery.requested",
        bootstrap_servers=BROKERS,
        group_id=GROUP,
        auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    print(f"[agent-worker] Listening on discovery.requested @ {BROKERS}")
    while True:
        for message in consumer:
            payload = message.value
            run_id = payload.get("discovery_run_id")
            if run_id:
                print(f"[agent-worker] Processing discovery run {run_id}")
                handle_discovery(run_id)
        time.sleep(0.1)


if __name__ == "__main__":
    main()
