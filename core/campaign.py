"""Certification campaign: sample several generation seeds and audit each candidate.

A single generation attempt is cheap and often rejected — the auditor is deliberately hard to
satisfy. A campaign makes throughput a measurable property of the factory rather than a lucky
draw: it records every attempt, every decision and every rejection reason in one report.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from core.auditor.orchestrator import AuditError, audit_task
from core.config import Settings
from core.generator.pipeline import PipelineError, generate_task
from core.models import PIPELINE_VERSION

SEED_STRIDE = 7


class CampaignAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: int
    seed: int
    task_id: str = ""
    decision: str = "error"
    gates: dict[str, str] = Field(default_factory=dict)
    rejection_reasons: list[str] = Field(default_factory=list)
    duration_s: float = 0.0
    error: str = ""
    title: str = ""


class CampaignReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campaign_id: str
    repository: str
    started_at: str
    finished_at: str = ""
    attempts_requested: int
    target_accepted: int
    accepted: int = 0
    rejected: int = 0
    errors: int = 0
    attempts: list[CampaignAttempt] = Field(default_factory=list)
    stopped_reason: str = ""
    pipeline_version: str = PIPELINE_VERSION


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def campaign_id_for(repo_url: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tail = repo_url.rstrip("/").split("/")[-1].replace(".git", "") or "repo"
    return f"{stamp}-{tail}"


def run_campaign(
    settings: Settings,
    repo_url: str,
    *,
    attempts: int = 4,
    target: int = 1,
    base_seed: int | None = None,
    stop_on_error: bool = False,
    owner: str = "demo",
) -> CampaignReport:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    if target < 1 or target > attempts:
        raise ValueError("target must be between 1 and attempts")

    from core.store import TaskStore

    settings.ensure_dirs()
    store = TaskStore(settings, owner)
    store.ensure_dirs()
    base_seed = settings.seed if base_seed is None else base_seed
    report = CampaignReport(
        campaign_id=campaign_id_for(repo_url),
        repository=repo_url,
        started_at=_now(),
        attempts_requested=attempts,
        target_accepted=target,
    )

    for index in range(attempts):
        seed = base_seed + index * SEED_STRIDE
        started = time.monotonic()
        attempt = CampaignAttempt(index=index + 1, seed=seed)
        try:
            generated = generate_task(settings, repo_url, seed=seed, owner=owner)
            attempt.task_id = generated.task.task_id
            attempt.title = generated.task.title
            audit = audit_task(settings, attempt.task_id, owner=owner)
            attempt.decision = audit.decision
            attempt.gates = {
                name: gate["status"] for name, gate in audit.gates.model_dump().items()
            }
            attempt.rejection_reasons = audit.rejection_reasons
        except (PipelineError, AuditError) as exc:
            attempt.decision = "error"
            attempt.error = f"{type(exc).__name__}: {exc}"
            report.errors += 1
            report.attempts.append(attempt)
            if stop_on_error:
                report.stopped_reason = "stopped after an operational error"
                break
            continue
        except Exception as exc:  # noqa: BLE001 - recorded, campaign continues
            attempt.decision = "error"
            attempt.error = f"{type(exc).__name__}: {exc}"
            report.errors += 1
            report.attempts.append(attempt)
            if stop_on_error:
                report.stopped_reason = "stopped after an unexpected error"
                break
            continue

        attempt.duration_s = round(time.monotonic() - started, 1)
        report.attempts.append(attempt)
        if attempt.decision == "accepted":
            report.accepted += 1
            if report.accepted >= target:
                report.stopped_reason = f"reached target of {target} accepted task(s)"
                break
        elif attempt.decision == "rejected":
            report.rejected += 1

    report.finished_at = _now()
    if not report.stopped_reason:
        report.stopped_reason = "attempt budget exhausted"

    out_dir = store.campaigns_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{report.campaign_id}.json").write_text(report.model_dump_json(indent=2))
    return report


def load_campaigns(settings: Settings, owner: str = "demo") -> list[CampaignReport]:
    from core.store import TaskStore

    out_dir = TaskStore(settings, owner).campaigns_dir
    if not out_dir.exists():
        return []
    reports: list[CampaignReport] = []
    for path in sorted(out_dir.glob("*.json")):
        try:
            reports.append(CampaignReport.model_validate_json(path.read_text()))
        except ValueError:
            continue
    return reports


def campaign_path(settings: Settings, campaign_id: str, owner: str = "demo") -> Path:
    from core.store import TaskStore

    return TaskStore(settings, owner).campaigns_dir / f"{campaign_id}.json"


def read_campaign_json(path: Path) -> dict:
    return json.loads(path.read_text())
