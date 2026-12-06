"""Bounded in-process job registry for the long-running pipeline operations.

Gatekeeper deliberately avoids Redis/Celery/Postgres: the filesystem is the source of truth for
*artifacts*, and this module only holds the ephemeral state of a run that is still in flight.

Design:

* exactly one worker thread, so a second audit never races the first one for the Docker daemon or
  the shared scratch directory (a real failure mode documented in ``docs/VERIFICATION.md``);
* a bounded retention window (oldest finished jobs are evicted), so a long-running dashboard cannot
  grow the process without limit;
* every failure is recorded with its exception type, message and the tail of its traceback — a job
  never disappears and never reports success for work that raised;
* jobs are owner-scoped; another owner's job id is indistinguishable from a missing one.

Jobs are *not* durable across a process restart. The bundle a job produced (or its absence) is the
evidence; a restart loses only the in-flight run state, which is why the dashboard always re-reads
the task list instead of trusting a job's ``result``.
"""

from __future__ import annotations

import queue
import threading
import time
import traceback
import uuid
from collections import OrderedDict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

TERMINAL_STATUSES = frozenset({"succeeded", "failed"})

MAX_RETAINED_JOBS = 100
MAX_LOG_LINES = 400
LOG_TAIL_LINES = 60
TRACEBACK_TAIL_LINES = 40


class JobNotFound(LookupError):
    """Unknown job id, or a job owned by another account (existence is not disclosed)."""


class JobRegistryFull(RuntimeError):
    """The retention bound is reached and every retained job is still active."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _jsonable(value: Any) -> Any:
    """Coerce a job result into something the API can serialise without a custom encoder."""
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        return model_dump(mode="json")
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


class Job:
    """One unit of in-flight work plus the evidence of how it ended."""

    def __init__(
        self,
        job_id: str,
        kind: str,
        owner: str,
        *,
        log_capacity: int = MAX_LOG_LINES,
    ) -> None:
        self.id = job_id
        self.kind = kind
        self.owner = owner
        self.status = "queued"
        self.stage = "queued"
        self.created_at = _now()
        self.started_at: str | None = None
        self.finished_at: str | None = None
        self.result: Any = None
        self.error: str | None = None
        self._log: deque[str] = deque(maxlen=log_capacity)
        self._lock = threading.Lock()
        self._started_monotonic: float | None = None
        self._finished_monotonic: float | None = None

    # -- updates (called by the worker or the job body) ----------------------
    def log(self, message: str) -> None:
        line = str(message).rstrip()
        with self._lock:
            self._log.append(line)

    def set_stage(self, stage: str, message: str = "") -> None:
        with self._lock:
            self.stage = stage
        if message:
            self.log(message)

    def _start(self) -> None:
        with self._lock:
            self.status = "running"
            self.stage = "running"
            self.started_at = _now()
            self._started_monotonic = time.monotonic()
        self.log(f"job {self.id} started ({self.kind})")

    def _finish(self, result: Any) -> None:
        payload = _jsonable(result)
        with self._lock:
            self.status = "succeeded"
            self.stage = "done"
            self.result = payload
            self.finished_at = _now()
            self._finished_monotonic = time.monotonic()
        self.log("job finished")

    def _fail(self, exc: BaseException) -> None:
        message = f"{type(exc).__name__}: {exc}"
        tail = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)).strip()
        lines = tail.splitlines()[-TRACEBACK_TAIL_LINES:]
        with self._lock:
            self.status = "failed"
            self.stage = "failed"
            self.error = message
            self.finished_at = _now()
            self._finished_monotonic = time.monotonic()
        self.log(f"job failed: {message}")
        for line in lines:
            self.log(line)

    # -- reads ---------------------------------------------------------------
    def elapsed(self) -> float:
        with self._lock:
            if self._started_monotonic is None:
                return 0.0
            end = self._finished_monotonic or time.monotonic()
            return round(end - self._started_monotonic, 1)

    def snapshot(self, *, include_log: bool = True) -> dict[str, Any]:
        with self._lock:
            lines = list(self._log)
            if self._started_monotonic is None:
                elapsed = 0.0
            else:
                end = self._finished_monotonic or time.monotonic()
                elapsed = round(end - self._started_monotonic, 1)
            payload: dict[str, Any] = {
                "job_id": self.id,
                "kind": self.kind,
                "owner": self.owner,
                "status": self.status,
                "stage": self.stage,
                "created_at": self.created_at,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
                "elapsed_s": elapsed,
                "result": self.result,
                "error": self.error,
            }
        if include_log:
            payload["log_tail"] = "\n".join(lines[-LOG_TAIL_LINES:])
        return payload


class JobRegistry:
    """Single-worker, bounded, owner-scoped job registry."""

    def __init__(self, *, max_jobs: int = MAX_RETAINED_JOBS) -> None:
        if max_jobs < 1:
            raise ValueError("max_jobs must be >= 1")
        self.max_jobs = max_jobs
        self._jobs: OrderedDict[str, Job] = OrderedDict()
        self._lock = threading.Lock()
        self._queue: queue.Queue[tuple[Job, Callable[[Job], Any]]] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._worker_lock = threading.Lock()

    # -- submission ----------------------------------------------------------
    def submit(self, fn: Callable[[Job], Any], *, kind: str, owner: str = "demo") -> Job:
        """Queue ``fn(job)`` on the single worker. Returns the queued job immediately."""
        job = Job(uuid.uuid4().hex, kind, owner)
        with self._lock:
            self._evict_finished_locked()
            if len(self._jobs) >= self.max_jobs:
                raise JobRegistryFull(
                    f"job registry is full ({self.max_jobs} retained jobs, all still running); "
                    "wait for a job to finish and retry"
                )
            self._jobs[job.id] = job
        self._ensure_worker()
        self._queue.put((job, fn))
        return job

    def _evict_finished_locked(self) -> None:
        # Only reclaim space when the retention window is actually full: finished jobs are what the
        # dashboard shows after a reload, so they must survive as long as there is room for them.
        while len(self._jobs) >= self.max_jobs:
            for job_id, job in self._jobs.items():
                if job.status in TERMINAL_STATUSES:
                    del self._jobs[job_id]
                    break
            else:
                return

    def _ensure_worker(self) -> None:
        with self._worker_lock:
            if self._worker is not None and self._worker.is_alive():
                return
            self._worker = threading.Thread(target=self._loop, name="gatekeeper-jobs", daemon=True)
            self._worker.start()

    def _loop(self) -> None:
        while True:
            job, fn = self._queue.get()
            try:
                job._start()
                try:
                    result = fn(job)
                except BaseException as exc:  # noqa: BLE001 - every failure becomes evidence
                    job._fail(exc)
                    if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                        raise
                else:
                    job._finish(result)
            finally:
                self._queue.task_done()

    # -- reads ---------------------------------------------------------------
    def _find(self, job_id: str, owner: str | None) -> Job:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None or (owner is not None and job.owner != owner):
            raise JobNotFound(job_id)
        return job

    def get(self, job_id: str, *, owner: str | None = None) -> dict[str, Any]:
        return self._find(job_id, owner).snapshot()

    def list(self, *, owner: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            jobs = [job for job in self._jobs.values() if owner is None or job.owner == owner]
        return [job.snapshot(include_log=False) for job in jobs[-limit:]][::-1]

    def wait(self, job_id: str, *, timeout: float = 30.0, owner: str | None = None) -> dict[str, Any]:
        """Poll until the job is terminal or ``timeout`` elapses (tests and CLI helpers)."""
        deadline = time.monotonic() + timeout
        while True:
            snapshot = self.get(job_id, owner=owner)
            if snapshot["status"] in TERMINAL_STATUSES or time.monotonic() >= deadline:
                return snapshot
            time.sleep(0.02)

    # -- test helpers --------------------------------------------------------
    def clear(self) -> None:
        """Drop finished jobs. Never called by the API; used to isolate unit tests."""
        with self._lock:
            for job_id in [jid for jid, job in self._jobs.items() if job.status in TERMINAL_STATUSES]:
                del self._jobs[job_id]


registry = JobRegistry()
