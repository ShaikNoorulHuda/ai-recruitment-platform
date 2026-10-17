"""Background job runner.

Long-running work (bulk AI analysis, report generation, plugin webhooks,
future integration syncs) is submitted here instead of blocking the request.
In-process thread pool for the single-node deployment; the `submit()` contract
is deliberately queue-shaped so the executor can be swapped for
Celery/RQ/Arq without touching callers.

    from app.core.tasks import submit
    job = submit("reports.generate", generate_report, candidate_id=5)
    # → {"id": "...", "name": "reports.generate", "status": "queued"}

Job status is visible to admins at GET /api/platform/jobs.
"""

import logging
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Lock

logger = logging.getLogger("talentos.tasks")

_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="talentos-job")
_jobs: dict[str, dict] = {}
_lock = Lock()
_MAX_TRACKED = 500


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def submit(name: str, fn, *args, **kwargs) -> dict:
    job_id = uuid.uuid4().hex[:12]
    record = {
        "id": job_id, "name": name, "status": "queued",
        "queued_at": _now(), "started_at": None, "finished_at": None,
        "error": None,
    }
    with _lock:
        _jobs[job_id] = record
        if len(_jobs) > _MAX_TRACKED:  # drop oldest finished jobs
            for old_id in [k for k, v in list(_jobs.items())
                           if v["status"] in ("done", "failed")][: len(_jobs) - _MAX_TRACKED]:
                _jobs.pop(old_id, None)

    def _run():
        record["status"] = "running"
        record["started_at"] = _now()
        try:
            fn(*args, **kwargs)
            record["status"] = "done"
        except Exception:
            record["status"] = "failed"
            record["error"] = traceback.format_exc()[-2000:]
            logger.exception("Background job %s (%s) failed", job_id, name)
        finally:
            record["finished_at"] = _now()

    _executor.submit(_run)
    return {"id": job_id, "name": name, "status": "queued"}


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


def list_jobs(limit: int = 50) -> list[dict]:
    return sorted(_jobs.values(), key=lambda j: j["queued_at"], reverse=True)[:limit]
