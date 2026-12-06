"""Auditor orchestrator: run Gates 1-4 and certify or reject a staged task.

Policy:

* Gate 1 always runs. If it fails, the task is rejected on that evidence.
* Gate 2 runs only when the reference solution is known to work (otherwise it cannot
  classify mutants) and is recorded as inconclusive with a reason.
* Gate 3 always runs: isolation evidence is independent of task correctness.
* Gate 4 runs only when Gates 1-2 passed; a task rejected earlier does not need a paid
  alignment judgment.

A gate that is inconclusive, errored, or missing evidence never counts as passed.
"""

from __future__ import annotations

import time
from pathlib import Path

from core.auditor.gate1_reference import run_gate1
from core.auditor.gate2_mutation import run_gate2
from core.auditor.gate3_saboteur import run_gate3
from core.auditor.gate4_alignment import run_gate4
from core.config import Settings
from core.models import AuditReport, Gates, TaskSpec, utcnow
from core.patch import validate_patch
from core.repo.ingest import IngestError, RepoIngestor
from core.store import TaskBundle, TaskStore
from sandbox.docker_runner import DockerRunner


class AuditError(RuntimeError):
    pass


def certify(gates: Gates) -> tuple[str, list[str]]:
    """Certification rule: every gate must be explicitly passed; anything else rejects."""
    reasons: list[str] = []
    for name in ("gate1_reference", "gate2_mutation", "gate3_saboteur", "gate4_alignment"):
        reason = _gate_reason(name, getattr(gates, name))
        if reason:
            reasons.append(reason)
    return ("accepted" if gates.all_passed() else "rejected"), reasons


def _gate_reason(name: str, gate) -> str | None:
    if gate.status == "passed":
        return None
    prefix = f"{name} {gate.status}"
    if gate.reasons:
        return f"{prefix}: " + "; ".join(gate.reasons[:3])
    return prefix


def audit_task(
    settings: Settings,
    task_id: str,
    *,
    mutation_threshold: float | None = None,
    max_mutants: int | None = None,
    reaudit: bool = False,
    owner: str = "demo",
) -> AuditReport:
    settings.ensure_dirs()
    store = TaskStore(settings, owner)
    bundle = store.find_bundle(task_id)
    if bundle is None:
        raise AuditError(f"task {task_id} not found in datasets/")
    if bundle.path.parent != store.staging_dir:
        if not reaudit:
            audit = store.read_audit(bundle)
            decision = audit.decision if audit else "unknown"
            raise AuditError(
                f"task {task_id} has already been audited (decision: {decision}, bundle: {bundle.path}). "
                f"Re-run the gates with `cli.py audit --task {task_id} --reaudit`, or inspect the stored "
                f"evidence with `cli.py inspect --task {task_id}`."
            )
        bundle = store.move_to_staging(bundle)
    task = bundle.task

    patch_text = bundle.patch_path.read_text() if bundle.patch_path.exists() else ""
    tests_text = bundle.tests_path.read_text() if bundle.tests_path.exists() else ""
    if not patch_text.strip():
        raise AuditError(f"task {task_id} has no reference patch")
    if not tests_text.strip():
        raise AuditError(f"task {task_id} has no hidden test module")

    runner = DockerRunner(settings)
    runner.require_available()
    ingestor = RepoIngestor(settings, runner)
    try:
        ws = ingestor.reopen(task.repository.url)
    except IngestError:
        ws = ingestor.ingest(task.repository.url)
    if ws.record.repository.commit != task.repository.commit:
        raise AuditError(
            "repository HEAD moved since generation: "
            f"task pinned {task.repository.commit}, workspace has {ws.record.repository.commit}"
        )

    log_dir = bundle.logs_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    gates = Gates()
    events: list[str] = [f"audit {task_id} started {utcnow()}"]

    policy_problems = validate_patch(patch_text, allowed_files=task.target_files)
    if policy_problems:
        gates.gate1_reference.status = "failed"
        gates.gate1_reference.reasons = [f"patch policy violation: {p}" for p in policy_problems]
        gates.gate2_mutation.status = "inconclusive"
        gates.gate2_mutation.reasons = ["not run: reference patch violates the task policy"]
        events.append("gate1 pre-check failed: patch policy violation")
    else:
        events.append("running gate1 (baseline / do-nothing / reference)")
        gates.gate1_reference = run_gate1(
            settings, runner, ws, task, patch_text, tests_text, log_dir
        )
        events.append(f"gate1 {gates.gate1_reference.status}")

        if gates.gate1_reference.status == "passed":
            events.append("running gate2 (diff-scoped mutation testing)")
            gates.gate2_mutation = run_gate2(
                settings,
                runner,
                ws,
                task,
                patch_text,
                tests_text,
                log_dir,
                threshold=mutation_threshold,
                max_mutants=max_mutants,
            )
            events.append(
                f"gate2 {gates.gate2_mutation.status} "
                f"(score={gates.gate2_mutation.mutation_score}% "
                f"{gates.gate2_mutation.killed_mutants}/{gates.gate2_mutation.valid_mutants})"
            )
        else:
            gates.gate2_mutation.status = "inconclusive"
            gates.gate2_mutation.reasons = ["not run: gate1 did not pass, mutants cannot be classified"]

    events.append("running gate3 (deterministic sandbox saboteur)")
    gates.gate3_saboteur = run_gate3(
        settings, runner, ws, task, tests_text, bundle.patch_path, log_dir
    )
    events.append(f"gate3 {gates.gate3_saboteur.status}")

    if gates.gate1_reference.status in {"passed", "failed"}:
        # Alignment evidence is cheap and explains why a rejected task failed: a contradictory
        # hidden test is a specification/test defect, not an implementation defect.
        events.append("running gate4 (prompt/test alignment)")
        starter_text = ""
        for relative in task.target_files:
            candidate = ws.prepared_dir / relative
            if candidate.exists():
                starter_text += candidate.read_text(errors="replace") + "\n"
        gates.gate4_alignment = run_gate4(
            settings, task, tests_text, log_dir, starter_text=starter_text
        )
        events.append(f"gate4 {gates.gate4_alignment.status}")
    else:
        gates.gate4_alignment.status = "inconclusive"
        gates.gate4_alignment.reasons = [
            "not run: the reference patch violated the task policy, so there is no test suite to align"
        ]

    decision, rejection_reasons = certify(gates)
    duration = round(time.monotonic() - started, 1)
    report = AuditReport(
        task_id=task_id,
        decision=decision,
        rejection_reasons=rejection_reasons,
        gates=gates,
        created_at=utcnow(),
        duration_s=duration,
        run_log=str(log_dir / "audit.log"),
    )
    log_path = log_dir / "audit.log"
    log_path.write_text(
        "\n".join([*events, f"decision: {decision} ({duration}s)", *[f" - {r}" for r in rejection_reasons]]) + "\n"
    )
    store.write_audit(bundle, report)
    store.promote(bundle, decision)
    return report
