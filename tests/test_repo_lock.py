"""The per-repository lock must serialise ingestion across processes."""

from __future__ import annotations

import multiprocessing as mp
import time
from pathlib import Path

from core.repo.ingest import repo_lock


def _worker(workbench: str, hold_s: float, queue) -> None:
    started = time.monotonic()
    with repo_lock(Path(workbench)):
        waited = time.monotonic() - started
        time.sleep(hold_s)
    queue.put(waited)


def test_repo_lock_serialises_two_processes(tmp_path) -> None:
    queue: mp.Queue = mp.Queue()
    first = mp.Process(target=_worker, args=(str(tmp_path), 0.8, queue))
    first.start()
    time.sleep(0.2)
    second = mp.Process(target=_worker, args=(str(tmp_path), 0.0, queue))
    second.start()
    first.join(timeout=10)
    second.join(timeout=10)
    waits = sorted([queue.get(timeout=5), queue.get(timeout=5)])
    # The second process must have waited for the first to release the lock.
    assert waits[-1] >= 0.5, waits
    assert (tmp_path / ".lock").exists()


def test_repo_lock_creates_workbench(tmp_path) -> None:
    target = tmp_path / "nested" / "workbench"
    with repo_lock(target):
        assert target.exists()
        assert (target / ".lock").exists()
