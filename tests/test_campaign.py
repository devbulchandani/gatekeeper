"""Unit tests for the certification campaign loop (no model or docker calls)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from core import campaign
from core.campaign import CampaignReport, campaign_id_for, run_campaign
from core.config import Settings
from core.models import (
    AuditReport,
    Gate1Result,
    Gate2Result,
    Gate3Result,
    Gate4Result,
    Gates,
)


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


def _accepted(task_id: str) -> AuditReport:
    return AuditReport(
        task_id=task_id,
        decision="accepted",
        gates=Gates(
            gate1_reference=Gate1Result(status="passed"),
            gate2_mutation=Gate2Result(status="passed"),
            gate3_saboteur=Gate3Result(status="passed"),
            gate4_alignment=Gate4Result(status="passed"),
        ),
    )


def _rejected(task_id: str) -> AuditReport:
    return AuditReport(
        task_id=task_id,
        decision="rejected",
        rejection_reasons=["gate2_mutation failed: score 50 < 85"],
        gates=Gates(gate1_reference=Gate1Result(status="passed")),
    )


def test_seed_stride_is_deterministic(monkeypatch, tmp_path) -> None:
    settings = _settings(tmp_path)
    seeds: list[int] = []

    def fake_generate(_settings, _repo, *, seed=None, **_kwargs):
        seeds.append(seed)
        return SimpleNamespace(task=SimpleNamespace(task_id=f"GK-{len(seeds):04d}", title="t"))

    monkeypatch.setattr(campaign, "generate_task", fake_generate)
    monkeypatch.setattr(campaign, "audit_task", lambda *a, **k: _rejected(a[1] if len(a) > 1 else "GK-0001"))

    run_campaign(settings, "https://example.com/repo", attempts=3, target=1, base_seed=100)
    assert seeds == [100, 107, 114]


def test_campaign_stops_at_target(monkeypatch, tmp_path) -> None:
    settings = _settings(tmp_path)
    calls = {"n": 0}

    def fake_generate(_settings, _repo, *, seed=None, **_kwargs):
        calls["n"] += 1
        return SimpleNamespace(task=SimpleNamespace(task_id=f"GK-{calls['n']:04d}", title="t"))

    def fake_audit(_settings, task_id, **_kwargs):
        return _accepted(task_id) if calls["n"] >= 2 else _rejected(task_id)

    monkeypatch.setattr(campaign, "generate_task", fake_generate)
    monkeypatch.setattr(campaign, "audit_task", fake_audit)

    report = run_campaign(settings, "https://example.com/repo", attempts=5, target=1, base_seed=1)
    assert report.accepted == 1
    assert report.rejected == 1
    assert len(report.attempts) == 2
    assert "target" in report.stopped_reason
    assert (settings.datasets_dir / "campaigns" / f"{report.campaign_id}.json").exists()
    restored = CampaignReport.model_validate_json(
        (settings.datasets_dir / "campaigns" / f"{report.campaign_id}.json").read_text()
    )
    assert restored.accepted == 1


def test_campaign_records_operational_errors(monkeypatch, tmp_path) -> None:
    settings = _settings(tmp_path)

    def boom(*_a, **_k):
        raise RuntimeError("provider exploded")

    monkeypatch.setattr(campaign, "generate_task", boom)

    report = run_campaign(settings, "https://example.com/repo", attempts=2, target=1)
    assert report.errors == 2
    assert all(attempt.decision == "error" for attempt in report.attempts)
    assert report.accepted == 0


def test_campaign_validates_arguments(tmp_path) -> None:
    settings = _settings(tmp_path)
    with pytest.raises(ValueError):
        run_campaign(settings, "https://example.com/repo", attempts=0)
    with pytest.raises(ValueError):
        run_campaign(settings, "https://example.com/repo", attempts=2, target=3)


def test_campaign_id_is_filesystem_safe() -> None:
    identifier = campaign_id_for("https://github.com/pytest-dev/iniconfig.git")
    assert identifier.endswith("-iniconfig")
    assert "/" not in identifier and ":" not in identifier


def test_campaign_report_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        CampaignReport(
            campaign_id="x", repository="r", started_at="t", attempts_requested=1,
            target_accepted=1, nonsense=True,
        )
