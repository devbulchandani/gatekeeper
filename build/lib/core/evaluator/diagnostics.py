"""Post-hoc analysis of specificity evaluations.

Turns raw per-tier runs into a sensitivity statement without ever inventing a number:
every metric is derived from stored run results.
"""

from __future__ import annotations

from core.models import EvaluationReport

TIER_ORDER = ("tier1", "tier2", "tier3")


def _test_pass_rate(runs) -> dict[str, float | None]:
    rates: dict[str, float | None] = {}
    for tier in TIER_ORDER:
        tier_runs = [r for r in runs if r.tier == tier]
        if not tier_runs:
            rates[tier] = None
            continue
        attempted = sum(r.tests_passed + r.tests_failed + r.tests_errors for r in tier_runs)
        passed = sum(r.tests_passed for r in tier_runs)
        rates[tier] = round(passed / attempted * 100, 1) if attempted else 0.0
    return rates


def _classify(delta: float | None) -> str:
    if delta is None:
        return "unknown"
    if delta >= 25:
        return "highly sensitive to requirement clarity"
    if delta >= 10:
        return "moderately sensitive"
    if delta <= -10:
        return "degrades with stricter specifications"
    return "robust to specification detail"


def diagnose(report: EvaluationReport) -> dict:
    per_model: list[dict] = []
    notes: list[str] = []
    for evaluation in report.models:
        task_rates = {
            tier: evaluation.pass_rate.get(tier)
            for tier in TIER_ORDER
            if tier in report.executed_tiers
        }
        test_rates = _test_pass_rate([run for run in evaluation.runs if run.patch_generated])
        available = [task_rates[t] for t in TIER_ORDER if task_rates.get(t) is not None]
        errored = [run for run in evaluation.runs if not run.patch_generated]
        delta = round(available[-1] - available[0], 1) if len(available) >= 2 else None
        entry = {
            "model": evaluation.model,
            "task_pass_rate": task_rates,
            "test_pass_rate": {t: test_rates.get(t) for t in report.executed_tiers},
            "tier1_to_tier3_delta": delta,
            "sensitivity": _classify(delta),
            "errored_runs": [
                {"tier": run.tier, "errors": run.execution_errors} for run in errored
            ],
            "runs": [
                {
                    "tier": run.tier,
                    "passed": run.passed,
                    "tests_passed": run.tests_passed,
                    "tests_failed": run.tests_failed,
                    "tests_errors": run.tests_errors,
                    "latency_s": run.latency_s,
                    "token_usage": run.token_usage,
                    "errors": run.execution_errors,
                }
                for run in evaluation.runs
            ],
        }
        per_model.append(entry)
        if delta is not None:
            notes.append(
                f"{evaluation.model}: tier1->tier3 task pass-rate delta {delta:+.1f} points "
                f"({entry['sensitivity']})."
            )
    return {
        "task_id": report.task_id,
        "executed_tiers": report.executed_tiers,
        "models": per_model,
        "notes": notes,
        "curve": [
            {
                "model": entry["model"],
                "points": [
                    {"tier": tier, "pass_rate": entry["task_pass_rate"].get(tier)}
                    for tier in TIER_ORDER
                    if entry["task_pass_rate"].get(tier) is not None
                ],
            }
            for entry in per_model
        ],
    }
