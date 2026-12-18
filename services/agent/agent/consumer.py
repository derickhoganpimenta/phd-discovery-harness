"""Kafka consumer for discovery jobs."""

from __future__ import annotations

import json
import hashlib
import os
import time

from kafka import KafkaConsumer

from agent.config_resolver import resolve_discovery_config
from agent.kafka_bus import publish, publish_progress_status
from agent.logging_config import get_logger

from agent.access.detector import build_remediation
from agent.network import build_network_remediation
from agent.db import (
    fetch_discovery_run,
    fetch_run_observations,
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
from agent.semantic_alignment.engine import align_operational_model

BROKERS = os.environ.get("KAFKA_BROKERS", "localhost:9092").split(",")
GROUP = "discovery-worker"


def _json_sha256(value: dict) -> str:
    serialized = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def handle_discovery(run_id: int):
    logger = get_logger(discovery_run_id=run_id)
    with get_session() as session:
        run = fetch_discovery_run(session, run_id)
        if not run:
            return
        config = resolve_discovery_config(run)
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
            config = resolve_discovery_config(run)

        semantic_context_mode = os.environ.get("SASI_SEMANTIC_CONTEXT_MODE", "off").strip().lower()
        if semantic_context_mode not in {"off", "text", "mcp"}:
            raise ValueError("SASI_SEMANTIC_CONTEXT_MODE must be off, text, or mcp")
        composer_model = os.environ.get("SASI_COMPOSER_MODEL", "").strip()
        alignment_mode = os.environ.get("SASI_ALIGNMENT_MODE", "off").strip().lower()

        if semantic_context_mode in {"text", "mcp"}:
            if config.llm is None or not config.llm.api_key or config.discovery_mode not in {"llm", "agent"}:
                raise RuntimeError(
                    "the CMOMgen demonstration requires discovery_mode llm/agent and an available LLM config"
                )
            seed_model = infer_model(
                observations,
                run.get("context_prompt"),
                discovery_mode="heuristic",
            )
            seed_model_sha256 = _json_sha256(seed_model)
            with get_session() as session:
                persisted_observations = fetch_run_observations(session, run_id)
            alignments, alignment_run = align_operational_model(
                seed_model,
                persisted_observations or observations,
                transport=semantic_context_mode,
                corpus_path=os.environ.get("SASI_ALIGNMENT_CORPUS"),
                discovery_run_id=run_id,
            )
            if alignment_run.get("status") != "completed":
                raise RuntimeError(
                    f"SASI semantic-context retrieval did not complete: {alignment_run.get('error_category', 'unknown')}"
                )
            semantic_context = {
                "interpretation": "Retrieved mappings are candidate hypotheses; they are not ground truth.",
                "corpus_version": alignment_run.get("corpus_version"),
                "proposals": alignments,
            }
            semantic_context_sha256 = _json_sha256(semantic_context)
            seed_value = os.environ.get("SASI_SEED")
            model = infer_model(
                observations,
                run.get("context_prompt"),
                llm_config=config.llm,
                discovery_mode=config.discovery_mode,
                semantic_context=semantic_context,
                llm_seed=int(seed_value) if seed_value else None,
            )
            model["semantic_alignments"] = alignments
            model["semantic_alignment_run"] = alignment_run
            model["semantic_context_run"] = {
                "status": "applied",
                "transport": semantic_context_mode,
                "corpus_version": alignment_run.get("corpus_version"),
                "corpus_split": alignment_run.get("corpus_split"),
                "corpus_sha256": alignment_run.get("corpus_sha256"),
                "source_model_sha256": seed_model_sha256,
                "context_sha256": semantic_context_sha256,
                "llm_model": config.llm.model,
                "seed": int(seed_value) if seed_value else None,
            }
        else:
            model = infer_model(
                observations,
                run.get("context_prompt"),
                llm_config=config.llm,
                discovery_mode=config.discovery_mode,
            )
        model["discovery_mode"] = config.discovery_mode
        model["inference_source"] = config.inference_source
        model["browser_channel"] = config.browser_channel
        model["ui_profile"] = observations[0].get("state", {}).get("ui_surface") if observations else "server_html"
        if semantic_context_mode == "off" and alignment_mode == "mcp":
            with get_session() as session:
                persisted_observations = fetch_run_observations(session, run_id)
            alignments, alignment_run = align_operational_model(model, persisted_observations or observations)
            model["semantic_alignments"] = alignments
            model["semantic_alignment_run"] = alignment_run
        elif semantic_context_mode == "off":
            model["semantic_alignment_run"] = {"status": "disabled", "engine": alignment_mode}
        if config.llm:
            model["llm_model"] = config.llm.model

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
            log_event(
                session,
                run_id,
                "info",
                "completed",
                f"Discovery completed (source={config.inference_source}, model={model.get('llm_model') or 'heuristic'})",
            )

        publish("discovery.completed", {"discovery_run_id": run_id, "slug": run["slug"]})
        publish("gateway.reload", {"slug": run["slug"]})
        logger.info("Discovery completed", extra={"event": "completed", "slug": run["slug"]})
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
        logger.error(message, extra={"event": "failed"})


def main():
    configure = __import__("agent.logging_config", fromlist=["configure_logging"]).configure_logging
    configure()
    logger = get_logger()
    consumer = KafkaConsumer(
        "discovery.requested",
        bootstrap_servers=BROKERS,
        group_id=GROUP,
        auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
    )
    logger.info(f"Listening on discovery.requested @ {BROKERS}", extra={"event": "startup"})
    while True:
        for message in consumer:
            payload = message.value
            run_id = payload.get("discovery_run_id")
            if run_id:
                logger.info(f"Processing discovery run {run_id}", extra={"event": "process", "discovery_run_id": run_id})
                handle_discovery(run_id)
        time.sleep(0.1)


if __name__ == "__main__":
    main()
