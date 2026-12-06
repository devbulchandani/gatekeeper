"""Export a certified bundle into a portable JSON / JSONL record.

The export is a *projection* of the stored evidence, never a re-generation: the task
specification, the three prompt tiers, the hidden test module, the reference patch and the audit
summary are read from the bundle exactly as the gates recorded them. A task that was not certified
is refused — certifying is the product, and exporting a rejected bundle as if it were a benchmark
task would launder a failure into a dataset entry.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.models import PIPELINE_VERSION, AuditReport
from core.store import TaskStore

EXPORT_SCHEMA_VERSION = 1
EXPORT_FORMATS = ("json", "jsonl")


class ExportError(RuntimeError):
    """Raised when a bundle cannot be exported (unknown, not certified, or unreadable)."""


def _gate_summary(audit: AuditReport) -> dict[str, Any]:
    gates = audit.gates.model_dump()
    return {
        "decision": audit.decision,
        "gates": {
            name: {
                "status": gate.get("status"),
                "reasons": gate.get("reasons", []),
            }
            for name, gate in gates.items()
        },
        "mutation": {
            "score": audit.gates.gate2_mutation.mutation_score,
            "threshold": audit.gates.gate2_mutation.threshold,
            "valid_mutants": audit.gates.gate2_mutation.valid_mutants,
            "killed_mutants": audit.gates.gate2_mutation.killed_mutants,
        },
        "alignment": {
            "summary": audit.gates.gate4_alignment.summary,
            "judge_model": audit.gates.gate4_alignment.judge_model,
            "tier_coverage": audit.gates.gate4_alignment.tier_coverage,
        },
        "duration_s": audit.duration_s,
        "created_at": audit.created_at,
        "pipeline_version": audit.pipeline_version,
    }


def build_export(store: TaskStore, task_id: str) -> dict[str, Any]:
    """Read one certified bundle and return the portable record."""
    try:
        bundle = store.find_bundle(task_id)
    except Exception as exc:  # noqa: BLE001 - invalid ids surface as StoreError
        raise ExportError(str(exc)) from exc
    if bundle is None:
        raise ExportError(f"task {task_id} not found for owner {store.owner}")
    if bundle.path.parent != store.accepted_dir:
        audit = store.read_audit(bundle)
        decision = audit.decision if audit else "unaudited"
        raise ExportError(
            f"{task_id} is not certified (decision: {decision}); "
            "only tasks in datasets/accepted can be exported"
        )
    audit = store.read_audit(bundle)
    if audit is None:
        raise ExportError(f"{task_id} has no audit.json — refusing to export an unverified bundle")
    if audit.decision != "accepted":
        raise ExportError(f"{task_id} audit decision is {audit.decision!r}, not accepted")
    if not bundle.tests_path.exists() or not bundle.patch_path.exists():
        raise ExportError(f"{task_id} is missing its hidden tests or reference patch")

    metadata = store.read_metadata(bundle)
    return {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "pipeline_version": PIPELINE_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "task_id": bundle.task.task_id,
        "title": bundle.task.title,
        "category": bundle.task.category,
        "difficulty": bundle.task.difficulty,
        "repository": bundle.task.repository.model_dump(),
        "target_files": list(bundle.task.target_files),
        "prompts": {
            "tier1": bundle.task.specifications.tier1,
            "tier2": bundle.task.specifications.tier2,
            "tier3": bundle.task.specifications.tier3,
        },
        "tests": bundle.tests_path.read_text(),
        "patch": bundle.patch_path.read_text(),
        "audit": _gate_summary(audit),
        "metadata": json.loads(metadata.model_dump_json()) if metadata else None,
        "source": {
            "bundle": str(bundle.path),
            "owner": store.owner,
        },
    }


def write_export(
    store: TaskStore,
    record: dict[str, Any],
    *,
    fmt: str = "json",
    out: Path | None = None,
) -> Path:
    if fmt not in EXPORT_FORMATS:
        raise ExportError(f"unknown format {fmt!r}; choose json or jsonl")
    target = out
    if target is None:
        store.exports_dir.mkdir(parents=True, exist_ok=True)
        target = store.exports_dir / f"{record['task_id']}.{fmt}"
    target.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "json":
        text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    else:
        text = json.dumps(record, ensure_ascii=False) + "\n"
    target.write_text(text)
    return target
