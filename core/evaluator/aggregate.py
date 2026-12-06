"""Cross-task specificity aggregation.

A single certified task produces a flat curve. The research question — does requirement clarity
change agent performance — needs a *portfolio*: the same model on every certified task, per tier.
This module only averages numbers that were already produced by graded runs; it never invents a
value and it reports how many tasks contributed to each point.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from core.config import Settings
from core.evaluator.runner import report_filename
from core.models import EvaluationReport
from core.store import TaskStore

TIER_ORDER = ("tier1", "tier2", "tier3")


class TierPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mean_pass_rate: float | None = None
    run_tasks: int = 0


class TaskContribution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    pass_rate: dict[str, float] = Field(default_factory=dict)


class ModelCurve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    tiers: dict[str, TierPoint] = Field(default_factory=dict)
    delta_tier1_tier3: float | None = None
    tasks: list[TaskContribution] = Field(default_factory=list)


class AggregateCurve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protocol: str
    task_count: int
    task_ids: list[str] = Field(default_factory=list)
    models: list[ModelCurve] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


def load_reports(
    settings: Settings, protocol: str = "single_shot", owner: str = "demo"
) -> list[tuple[str, EvaluationReport]]:
    store = TaskStore(settings, owner)
    found: list[tuple[str, EvaluationReport]] = []
    for bundle in store.all_bundles():
        # Only certified tasks contribute to the portfolio. A rejected bundle keeps its evaluation
        # as evidence, but averaging it into the curve would present a task the auditor refused as
        # benchmark data.
        if bundle.path.parent != store.accepted_dir:
            continue
        path = store.evaluations_dir / report_filename(bundle.task.task_id, protocol)
        if not path.exists():
            continue
        try:
            found.append((bundle.task.task_id, EvaluationReport.model_validate_json(path.read_text())))
        except ValueError:
            continue
    return sorted(found, key=lambda item: item[0])


def aggregate_evaluations(
    settings: Settings, protocol: str = "single_shot", owner: str = "demo"
) -> AggregateCurve:
    reports = load_reports(settings, protocol, owner)
    curve = AggregateCurve(protocol=protocol, task_count=len(reports), task_ids=[tid for tid, _ in reports])
    if not reports:
        curve.notes.append(
            f"no {protocol} evaluations exist yet; run `cli.py evaluate --task GK-XXXX "
            f"--models <model>{' --protocol agent' if protocol != 'single_shot' else ''}`"
        )
        return curve

    curve.notes.append(
        "only certified (accepted) tasks contribute; rejected evaluations stay stored as evidence"
    )
    per_model: dict[str, dict[str, list[float]]] = {}
    per_model_tasks: dict[str, list[TaskContribution]] = {}
    for task_id, report in reports:
        for evaluation in report.models:
            contribution = TaskContribution(task_id=task_id, pass_rate=dict(evaluation.pass_rate))
            per_model_tasks.setdefault(evaluation.model, []).append(contribution)
            for tier, rate in evaluation.pass_rate.items():
                per_model.setdefault(evaluation.model, {}).setdefault(tier, []).append(rate)

    for model in sorted(per_model):
        tiers: dict[str, TierPoint] = {}
        for tier in TIER_ORDER:
            values = per_model[model].get(tier, [])
            if not values:
                continue
            tiers[tier] = TierPoint(
                mean_pass_rate=round(sum(values) / len(values), 1),
                run_tasks=len(values),
            )
        available = [tiers[t].mean_pass_rate for t in TIER_ORDER if t in tiers and tiers[t].mean_pass_rate is not None]
        delta = round(available[-1] - available[0], 1) if len(available) >= 2 else None
        curve.models.append(
            ModelCurve(
                model=model,
                tiers=tiers,
                delta_tier1_tier3=delta,
                tasks=sorted(per_model_tasks.get(model, []), key=lambda c: c.task_id),
            )
        )

    curve.notes.append(
        f"aggregated {len(reports)} certified task(s); each point is the mean task pass rate over the "
        "tasks that were actually evaluated for that model and tier"
    )
    return curve
