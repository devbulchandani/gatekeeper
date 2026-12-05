"""Audit lifecycle: already-audited bundles and explicit re-audit."""

from __future__ import annotations

import pytest

from core.auditor.orchestrator import AuditError, audit_task
from core.config import Settings
from core.models import (
    AuditReport,
    Gate1Result,
    Gate2Result,
    Gate3Result,
    Gate4Result,
    Gates,
    RepositoryRef,
    Specifications,
    TaskSpec,
)
from core.store import TaskStore


def _settings(tmp_path) -> Settings:
    base = Settings.from_env()
    return Settings(
        **{
            **base.__dict__,
            "datasets_dir": tmp_path / "datasets",
            "work_dir": tmp_path / "work",
            "cache_dir": tmp_path / "cache",
        }
    )


def _seed(settings: Settings, task_id: str = "GK-0001") -> None:
    bundle = settings.rejected_dir / task_id
    bundle.mkdir(parents=True, exist_ok=True)
    task = TaskSpec(
        task_id=task_id,
        seed=42,
        title="Add a method",
        category="feature",
        difficulty="easy",
        repository=RepositoryRef(url="https://github.com/x/y", commit="abcdef1234567"),
        specifications=Specifications(tier1="a", tier2="bb", tier3="ccc"),
        target_files=["src/mod.py"],
    )
    (bundle / "task.json").write_text(task.model_dump_json())
    audit = AuditReport(
        task_id=task_id,
        decision="rejected",
        rejection_reasons=["gate2_mutation failed"],
        gates=Gates(
            gate1_reference=Gate1Result(status="passed"),
            gate2_mutation=Gate2Result(status="failed"),
            gate3_saboteur=Gate3Result(status="passed"),
            gate4_alignment=Gate4Result(status="failed"),
        ),
    )
    (bundle / "audit.json").write_text(audit.model_dump_json())


def test_audit_refuses_already_audited_bundle_with_clear_message(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    _seed(settings)
    with pytest.raises(AuditError) as excinfo:
        audit_task(settings, "GK-0001")
    message = str(excinfo.value)
    assert "decision: rejected" in message
    assert "--reaudit" in message
    assert "certified" not in message


def test_move_to_staging_moves_bundle(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    _seed(settings)
    store = TaskStore(settings)
    bundle = store.find_bundle("GK-0001")
    assert bundle is not None
    moved = store.move_to_staging(bundle)
    assert moved.path == settings.staging_dir / "GK-0001"
    assert (settings.staging_dir / "GK-0001" / "audit.json").exists()
    assert not (settings.rejected_dir / "GK-0001").exists()
    assert store.find_bundle("GK-0001").path == moved.path
