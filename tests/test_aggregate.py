"""Unit tests for cross-task specificity aggregation."""

from __future__ import annotations

from core.config import Settings
from core.evaluator.aggregate import aggregate_evaluations
from core.models import (
    EvaluationReport,
    ModelEvaluation,
    RepositoryRef,
    Specifications,
    TaskSpec,
    TierRun,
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


def _seed_task(settings: Settings, task_id: str) -> None:
    bundle = settings.accepted_dir / task_id
    bundle.mkdir(parents=True, exist_ok=True)
    task = TaskSpec(
        task_id=task_id,
        seed=1,
        title="task",
        category="feature",
        difficulty="easy",
        repository=RepositoryRef(url="https://github.com/x/y", commit="abcdef1234567"),
        specifications=Specifications(tier1="a", tier2="bb", tier3="ccc"),
        target_files=["src/mod.py"],
    )
    (bundle / "task.json").write_text(task.model_dump_json())


def _seed_eval(settings: Settings, task_id: str, rates: dict, protocol: str = "single_shot") -> None:
    name = f"{task_id}.json" if protocol == "single_shot" else f"{task_id}.{protocol}.json"
    runs = [
        TierRun(model="m", tier=tier, patch_generated=True, passed=bool(rate), tests_passed=int(rate / 100))  # type: ignore[arg-type]
        for tier, rate in rates.items()
    ]
    report = EvaluationReport(
        task_id=task_id,
        protocol=protocol,
        executed_tiers=list(rates.keys()),  # type: ignore[arg-type]
        models=[ModelEvaluation(model="model-a", runs=runs, pass_rate=rates)],
    )
    (settings.evaluations_dir / name).write_text(report.model_dump_json())


def test_aggregate_means_across_tasks(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    for task_id in ("GK-0001", "GK-0002"):
        _seed_task(settings, task_id)
    _seed_eval(settings, "GK-0001", {"tier1": 100.0, "tier2": 100.0, "tier3": 100.0})
    _seed_eval(settings, "GK-0002", {"tier1": 100.0, "tier2": 50.0, "tier3": 0.0})

    curve = aggregate_evaluations(settings)
    assert curve.task_count == 2
    assert curve.task_ids == ["GK-0001", "GK-0002"]
    [model] = curve.models
    assert model.tiers["tier1"].mean_pass_rate == 100.0
    assert model.tiers["tier2"].mean_pass_rate == 75.0
    assert model.tiers["tier3"].mean_pass_rate == 50.0
    assert model.tiers["tier1"].run_tasks == 2
    assert model.delta_tier1_tier3 == -50.0
    assert {c.task_id for c in model.tasks} == {"GK-0001", "GK-0002"}


def test_aggregate_empty_is_explicit(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    curve = aggregate_evaluations(settings)
    assert curve.task_count == 0
    assert curve.models == []
    assert curve.notes and "no single_shot evaluations" in curve.notes[0]


def test_protocols_do_not_mix(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    _seed_task(settings, "GK-0001")
    _seed_eval(settings, "GK-0001", {"tier1": 0.0}, protocol="agent")
    assert aggregate_evaluations(settings, "single_shot").task_count == 0
    agent_curve = aggregate_evaluations(settings, "agent")
    assert agent_curve.task_count == 1
    assert agent_curve.models[0].tiers["tier1"].mean_pass_rate == 0.0


def test_missing_tier_is_omitted_not_zero(tmp_path) -> None:
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    _seed_task(settings, "GK-0001")
    _seed_eval(settings, "GK-0001", {"tier1": 100.0})
    curve = aggregate_evaluations(settings)
    tiers = curve.models[0].tiers
    assert "tier3" not in tiers
    assert curve.models[0].delta_tier1_tier3 is None


def test_rejected_task_evaluations_do_not_contribute(tmp_path) -> None:
    """A rejected bundle keeps its evaluation as evidence, but not as benchmark data."""
    settings = _settings(tmp_path)
    settings.ensure_dirs()
    _seed_task(settings, "GK-0001")
    _seed_eval(settings, "GK-0001", {"tier1": 100.0, "tier2": 100.0, "tier3": 100.0})

    rejected = settings.rejected_dir / "GK-0002"
    rejected.mkdir(parents=True, exist_ok=True)
    task = TaskSpec(
        task_id="GK-0002",
        seed=1,
        title="task",
        category="feature",
        difficulty="easy",
        repository=RepositoryRef(url="https://github.com/x/y", commit="abcdef1234567"),
        specifications=Specifications(tier1="a", tier2="bb", tier3="ccc"),
        target_files=["src/mod.py"],
    )
    (rejected / "task.json").write_text(task.model_dump_json())
    _seed_eval(settings, "GK-0002", {"tier1": 0.0, "tier2": 0.0, "tier3": 0.0})

    curve = aggregate_evaluations(settings, "single_shot")
    assert curve.task_count == 1
    assert curve.task_ids == ["GK-0001"]
    assert curve.models[0].tiers["tier1"].mean_pass_rate == 100.0
