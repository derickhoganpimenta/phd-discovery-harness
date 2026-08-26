"""Kafka publishing helpers for the discovery agent."""

from __future__ import annotations

import json
import os

from kafka import KafkaProducer

BROKERS = os.environ.get("KAFKA_BROKERS", "localhost:9092").split(",")


def publish(topic: str, payload: dict) -> None:
    producer = KafkaProducer(
        bootstrap_servers=BROKERS,
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
    )
    producer.send(topic, payload)
    producer.flush()
    producer.close()


def publish_progress_log(run_id: int, log: dict) -> None:
    publish(
        "discovery.progress",
        {
            "discovery_run_id": run_id,
            "event": "log",
            "log": log,
        },
    )


def publish_progress_status(
    run_id: int,
    *,
    run_status: str,
    target_status: str,
    error_message: str | None = None,
) -> None:
    publish(
        "discovery.progress",
        {
            "discovery_run_id": run_id,
            "event": "status",
            "run_status": run_status,
            "target_status": target_status,
            "error_message": error_message,
        },
    )
