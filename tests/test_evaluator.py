"""Unit tests for specificity diagnostics (pure analysis, no model calls)."""

from __future__ import annotations

from core.evaluator.diagnostics import diagnose
from core.models import EvaluationReport, ModelEvaluation, TierRun


def _run(tier: str, passed: bool, tests_passed: int, tests_failed: int) -> TierRun:
    return TierRun(
        model="m",
        tier=tier,  # type: ignore[arg-type]
        patch_generated=True,
        patch_applied=True,
        passed=passed,
        tests_passed=tests_passed,
        tests_failed=tests_failed,
        latency_s=1.5,
        token_usage={"prompt_tokens": 100, "completion_tokens": 20},
    )


def test_diagnostics_derives_rates_from_runs_only() -> None:
    report = EvaluationReport(
        task_id="GK-0002",
        executed_tiers=["tier1", "tier2", "tier3"],
        models=[
            ModelEvaluation(
                model="model-a",
                runs=[
                    _run("tier1", True, 5, 0),
                    _run("tier2", True, 4, 1),
                    _run("tier3", False, 2, 3),
                ],
                pass_rate={"tier1": 100.0, "tier2": 100.0, "tier3": 0.0},
            )
        ],
    )
    result = diagnose(report)
    entry = result["models"][0]
    assert entry["task_pass_rate"] == {"tier1": 100.0, "tier2": 100.0, "tier3": 0.0}
    assert entry["test_pass_rate"] == {"tier1": 100.0, "tier2": 80.0, "tier3": 40.0}
    assert entry["tier1_to_tier3_delta"] == -100.0
    assert entry["sensitivity"] == "degrades with stricter specifications"


def test_diagnostics_reports_robust_model() -> None:
    report = EvaluationReport(
        task_id="GK-0002",
        executed_tiers=["tier1", "tier2", "tier3"],
        models=[
            ModelEvaluation(
                model="model-b",
                runs=[
                    _run("tier1", True, 5, 0),
                    _run("tier2", True, 5, 0),
                    _run("tier3", True, 5, 0),
                ],
                pass_rate={"tier1": 100.0, "tier2": 100.0, "tier3": 100.0},
            )
        ],
    )
    entry = diagnose(report)["models"][0]
    assert entry["tier1_to_tier3_delta"] == 0.0
    assert entry["sensitivity"] == "robust to specification detail"


def test_missing_tier_yields_unknown_sensitivity() -> None:
    report = EvaluationReport(
        task_id="GK-0003",
        executed_tiers=["tier1"],
        models=[
            ModelEvaluation(
                model="model-c",
                runs=[_run("tier1", False, 0, 4)],
                pass_rate={"tier1": 0.0},
            )
        ],
    )
    entry = diagnose(report)["models"][0]
    assert entry["tier1_to_tier3_delta"] is None
    assert entry["sensitivity"] == "unknown"


def test_curve_contains_only_executed_tiers() -> None:
    report = EvaluationReport(
        task_id="GK-0004",
        executed_tiers=["tier1", "tier2"],
        models=[
            ModelEvaluation(
                model="model-d",
                runs=[_run("tier1", True, 2, 0), _run("tier2", False, 1, 1)],
                pass_rate={"tier1": 100.0, "tier2": 0.0},
            )
        ],
    )
    curve = diagnose(report)["curve"][0]["points"]
    assert [point["tier"] for point in curve] == ["tier1", "tier2"]
