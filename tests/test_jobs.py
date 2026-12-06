"""Unit tests for the bounded in-process job registry (no Docker, no network, no LLM)."""

from __future__ import annotations

import threading
import time

import pytest

from core.jobs import (
    JobRegistry,
    JobRegistryFull,
    JobNotFound,
    _jsonable,
)


def _wait_until(predicate, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condition not met before timeout")


def test_job_succeeds_and_records_result_and_log() -> None:
    registry = JobRegistry()
    job = registry.submit(
        lambda j: (j.log("step one"), j.set_stage("working", "halfway"), {"answer": 42})[-1],
        kind="demo",
    )
    snapshot = registry.wait(job.id, timeout=5)
    assert snapshot["status"] == "succeeded"
    assert snapshot["result"] == {"answer": 42}
    assert snapshot["error"] is None
    assert snapshot["started_at"] and snapshot["finished_at"]
    assert "step one" in snapshot["log_tail"]
    assert "halfway" in snapshot["log_tail"]
    assert snapshot["elapsed_s"] >= 0


def test_failure_is_recorded_with_type_message_and_traceback() -> None:
    registry = JobRegistry()

    def boom(job):
        raise ValueError("the provider said no")

    snapshot = registry.wait(registry.submit(boom, kind="demo").id, timeout=5)
    assert snapshot["status"] == "failed"
    assert snapshot["error"] == "ValueError: the provider said no"
    # The traceback is evidence: the dashboard must be able to show where it failed.
    assert "Traceback (most recent call last)" in snapshot["log_tail"]
    assert "the provider said no" in snapshot["log_tail"]
    assert snapshot["result"] is None


def test_pydantic_and_path_results_are_jsonable() -> None:
    from pydantic import BaseModel
    from pathlib import Path

    class Payload(BaseModel):
        task_id: str

    assert _jsonable(Payload(task_id="GK-0001")) == {"task_id": "GK-0001"}
    assert _jsonable({"path": Path("/tmp/x"), "items": (1, 2)}) == {"path": "/tmp/x", "items": [1, 2]}


def test_owner_scoping_hides_other_peoples_jobs() -> None:
    registry = JobRegistry()
    job = registry.submit(lambda j: "done", kind="demo", owner="ada")
    registry.wait(job.id, timeout=5)
    assert registry.get(job.id, owner="ada")["status"] == "succeeded"
    with pytest.raises(JobNotFound):
        registry.get(job.id, owner="grace")
    assert [entry["job_id"] for entry in registry.list(owner="grace")] == []
    assert [entry["job_id"] for entry in registry.list(owner="ada")] == [job.id]


def test_single_worker_runs_jobs_in_order_on_one_thread() -> None:
    registry = JobRegistry()
    started = threading.Event()
    release = threading.Event()
    threads: list[int] = []

    def first(job):
        threads.append(threading.get_ident())
        started.set()
        assert release.wait(5)
        return "first"

    def second(job):
        threads.append(threading.get_ident())
        return "second"

    first_job = registry.submit(first, kind="demo")
    assert started.wait(5)
    second_job = registry.submit(second, kind="demo")
    assert registry.get(second_job.id)["status"] == "queued"
    release.set()
    assert registry.wait(first_job.id, timeout=5)["status"] == "succeeded"
    assert registry.wait(second_job.id, timeout=5)["status"] == "succeeded"
    assert len(threads) == 2 and threads[0] == threads[1]


def test_registry_is_bounded_and_evicts_finished_jobs() -> None:
    registry = JobRegistry(max_jobs=2)
    first = registry.submit(lambda j: 1, kind="demo")
    registry.wait(first.id, timeout=5)
    second = registry.submit(lambda j: 2, kind="demo")
    registry.wait(second.id, timeout=5)
    third = registry.submit(lambda j: 3, kind="demo")
    registry.wait(third.id, timeout=5)
    assert len(registry.list()) == 2
    with pytest.raises(JobNotFound):
        registry.get(first.id)
    assert registry.get(third.id)["status"] == "succeeded"


def test_full_registry_refuses_new_work_instead_of_growing() -> None:
    registry = JobRegistry(max_jobs=1)
    started = threading.Event()
    release = threading.Event()

    def blocking(job):
        started.set()
        assert release.wait(5)
        return "done"

    registry.submit(blocking, kind="demo")
    assert started.wait(5)
    try:
        with pytest.raises(JobRegistryFull):
            registry.submit(lambda j: "nope", kind="demo")
    finally:
        release.set()


def test_wait_returns_promptly_for_terminal_job_and_times_out_for_unknown() -> None:
    registry = JobRegistry()
    job = registry.submit(lambda j: "ok", kind="demo")
    registry.wait(job.id, timeout=5)
    assert registry.wait(job.id, timeout=0.5)["status"] == "succeeded"
    with pytest.raises(JobNotFound):
        registry.get("does-not-exist")


def test_log_tail_is_bounded() -> None:
    registry = JobRegistry()
    job = registry.submit(lambda j: [j.log(f"line {i}") for i in range(1000)], kind="demo")
    snapshot = registry.wait(job.id, timeout=5)
    lines = snapshot["log_tail"].splitlines()
    assert len(lines) <= 60
    assert lines[-1] == "line 999" or lines[-1] == "job finished"
