"""Prometheus metrics for gateway."""

from __future__ import annotations

import threading
import time

_lock = threading.Lock()
_request_total = 0
_request_errors = 0
_duration_sum = 0.0
_duration_count = 0


def record_request(*, status_code: int, duration_seconds: float) -> None:
    global _request_total, _request_errors, _duration_sum, _duration_count
    with _lock:
        _request_total += 1
        if status_code >= 400:
            _request_errors += 1
        _duration_sum += duration_seconds
        _duration_count += 1


def render_metrics() -> str:
    with _lock:
        avg = _duration_sum / _duration_count if _duration_count else 0
        return "\n".join(
            [
                "# HELP gateway_requests_total Total HTTP requests",
                "# TYPE gateway_requests_total counter",
                f"gateway_requests_total {_request_total}",
                "# HELP gateway_request_errors_total HTTP 4xx/5xx responses",
                "# TYPE gateway_request_errors_total counter",
                f"gateway_request_errors_total {_request_errors}",
                "# HELP gateway_request_duration_seconds_avg Average request duration",
                "# TYPE gateway_request_duration_seconds_avg gauge",
                f"gateway_request_duration_seconds_avg {avg:.6f}",
                "",
            ]
        )
