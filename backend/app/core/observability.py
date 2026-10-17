"""Observability: structured logging, request tracing, in-process metrics.

- `setup_logging()` configures plain or JSON (LOG_JSON=1) log output.
- `request_context_middleware` assigns every request an ID, times it, logs a
  structured access line, and returns the ID in the X-Request-ID header
  (honouring an inbound X-Request-ID for distributed tracing).
- `metrics` keeps cheap counters/latency aggregates, exposed to admins at
  GET /api/platform/metrics.
"""

import json
import logging
import sys
import time
import uuid
from collections import defaultdict
from threading import Lock

from fastapi import Request

from app.core.config import settings

logger = logging.getLogger("talentos.http")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status", "duration_ms"):
            value = getattr(record, key, None)
            if value is not None:
                entry[key] = value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_logging() -> None:
    root = logging.getLogger()
    if any(getattr(h, "_talentos", False) for h in root.handlers):
        return  # idempotent (uvicorn reload, tests)
    handler = logging.StreamHandler(sys.stdout)
    handler._talentos = True
    if settings.LOG_JSON:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s", "%H:%M:%S"))
    root.addHandler(handler)
    root.setLevel(logging.INFO)


class Metrics:
    """Tiny thread-safe counters — enough for a single-node deployment;
    swap for Prometheus/OTel exporters when running multi-node."""

    def __init__(self) -> None:
        self._lock = Lock()
        self.started_at = time.time()
        self.requests_total = 0
        self.errors_total = 0
        self.by_status: dict[int, int] = defaultdict(int)
        self._latency_sum_ms = 0.0
        self._latency_max_ms = 0.0

    def observe(self, status: int, duration_ms: float) -> None:
        with self._lock:
            self.requests_total += 1
            self.by_status[status] += 1
            if status >= 500:
                self.errors_total += 1
            self._latency_sum_ms += duration_ms
            self._latency_max_ms = max(self._latency_max_ms, duration_ms)

    def snapshot(self) -> dict:
        with self._lock:
            avg = self._latency_sum_ms / self.requests_total if self.requests_total else 0.0
            return {
                "uptime_seconds": round(time.time() - self.started_at, 1),
                "requests_total": self.requests_total,
                "errors_total": self.errors_total,
                "by_status": {str(k): v for k, v in sorted(self.by_status.items())},
                "latency_avg_ms": round(avg, 2),
                "latency_max_ms": round(self._latency_max_ms, 2),
            }


metrics = Metrics()


async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
    request.state.request_id = request_id
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - start) * 1000
        metrics.observe(500, duration_ms)
        logger.error(
            "request failed",
            extra={"request_id": request_id, "method": request.method,
                   "path": request.url.path, "status": 500,
                   "duration_ms": round(duration_ms, 2)},
            exc_info=True,
        )
        raise
    duration_ms = (time.perf_counter() - start) * 1000
    metrics.observe(response.status_code, duration_ms)
    response.headers["X-Request-ID"] = request_id
    if request.url.path.startswith("/api"):
        logger.info(
            "%s %s %s %.1fms", request.method, request.url.path,
            response.status_code, duration_ms,
            extra={"request_id": request_id, "method": request.method,
                   "path": request.url.path, "status": response.status_code,
                   "duration_ms": round(duration_ms, 2)},
        )
    return response
