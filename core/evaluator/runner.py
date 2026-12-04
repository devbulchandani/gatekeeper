"""Specificity evaluator — run coding models at tier1 / tier2 / tier3 and grade the result.

Each (model, tier) pair starts from a *fresh* copy of the starter repository, produces a
candidate patch, and is graded in another fresh container that also receives the hidden
tests read-only. No workspace is ever reused across runs.

The agent protocol is intentionally simple and auditable: the model receives the starter
source of the task's target files plus the tier specification and returns complete file
contents. That output is turned into ``candidate.patch`` and graded exactly like an
agent-produced patch would be.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from core.config import Settings
from core.evaluator.diagnostics import diagnose
from core.generator.context import file_block, import_hints, repository_tree
from core.generator.schemas import FileEdit
from core.llm import LLMClient, LLMError, client_for
from core.models import (
    EvaluationReport,
    ModelEvaluation,
    TaskSpec,
    TierRun,
    Tier,
    utcnow,
)
from core.patch import PatchError, apply_patch, build_patch
from core.repo.ingest import IngestError, RepoIngestor, fresh_copy
from core.store import TaskStore
from core.testing import (
    TEST_FILE_REL,
    TIER_PLUGIN_NAME,
    install_test_file,
    install_tier_plugin,
    marker_expression,
)
from pydantic import BaseModel, ConfigDict, Field
from sandbox.docker_runner import DockerRunner

TIERS: tuple[Tier, ...] = ("tier1", "tier2", "tier3")

AGENT_SYSTEM = (
    "You are an AI coding agent working on a real repository. You implement the requested "
    "change and return complete replacement file contents. You never modify tests."
)

AGENT_PROMPT = """\
Implement the following task in the repository. Return the COMPLETE new content of every
file you change (not a diff).

=== TASK (specificity tier: {tier}) ===
{spec}

=== REPOSITORY FILES ===
{tree}

=== CURRENT CONTENTS OF THE RELEVANT FILES ===
{files}

=== IMPORT CONTEXT ===
{imports}

=== RULES ===
- Only modify Python source files that already exist in the repository.
- Do not modify or create tests.
- Do not add third-party dependencies or network calls.
- Keep all other behaviour intact.

Return JSON with keys: files (list of {{"path": <repository-relative path>, "content":
<complete file content>}}), notes (short summary).
"""


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    files: list[FileEdit] = Field(min_length=1)
    notes: str = ""


def _slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def _grade(
    settings: Settings,
    runner: DockerRunner,
    ws,
    task: TaskSpec,
    tests_text: str,
    candidate_patch: str,
    tier: Tier,
    log_dir: Path,
    label: str,
):
    """Apply the candidate patch in a fresh container and run the cumulative tier tests."""
    workspace = fresh_copy(ws.prepared_dir, ws.root / "runs" / f"eval-{label}")
    applied = True
    error = ""
    try:
        apply_patch(workspace, candidate_patch)
    except PatchError as exc:
        applied = False
        error = str(exc)
    install_test_file(workspace, tests_text)
    install_tier_plugin(workspace)
    run = runner.run_pytest(
        workspace,
        image=ws.image,
        label=label,
        suite="task_tests",
        log_dir=log_dir,
        marker=marker_expression(tier),
        pythonpath=["/workspace", *[f"/workspace/{r}" for r in ws.analysis.package_roots]],
        test_paths=[TEST_FILE_REL],
        extra_env={"PYTEST_PLUGINS": TIER_PLUGIN_NAME},
    )
    return run, applied, error


def evaluate_task(
    settings: Settings,
    task_id: str,
    *,
    models: list[str],
    tiers: list[str] | None = None,
    max_tokens: int = 8192,
) -> EvaluationReport:
    settings.ensure_dirs()
    store = TaskStore(settings)
    bundle = store.find_bundle(task_id)
    if bundle is None:
        raise FileNotFoundError(f"task {task_id} not found")
    if bundle.path.parent != settings.accepted_dir:
        raise ValueError(
            f"task {task_id} is not certified (expected datasets/accepted/{task_id}); "
            "run `cli.py audit --task ...` and certify it first"
        )
    task = bundle.task
    selected_tiers: list[Tier] = [t for t in (tiers or list(TIERS)) if t in TIERS]
    if not selected_tiers:
        raise ValueError("no valid tiers selected")
    tests_text = bundle.tests_path.read_text()

    runner = DockerRunner(settings)
    runner.require_available()
    try:
        ws = RepoIngestor(settings, runner).reopen(task.repository.url)
    except IngestError:
        raise ValueError(
            f"repository {task.repository.url} is no longer available locally; re-run "
            f"`cli.py ingest --repo {task.repository.url}`"
        )
    if ws.record.repository.commit != task.repository.commit:
        raise ValueError("repository commit drifted; cannot evaluate against the certified commit")

    artifacts_root = settings.evaluations_dir / task_id
    artifacts_root.mkdir(parents=True, exist_ok=True)
    report = EvaluationReport(task_id=task_id, executed_tiers=selected_tiers)

    for model in models:
        try:
            client = client_for(settings, model, use_cache=False)
        except LLMError as exc:
            report.notes.append(f"{model}: client unavailable ({exc})")
            continue
        if not client.available():
            report.notes.append(f"{model}: no API key configured for provider {client.provider}")
            continue
        evaluation = ModelEvaluation(model=model)
        for tier in selected_tiers:
            tier_dir = artifacts_root / _slug(model) / tier
            tier_dir.mkdir(parents=True, exist_ok=True)
            run = TierRun(model=model, tier=tier)
            started = time.monotonic()
            prompt = AGENT_PROMPT.format(
                tier=tier,
                spec=getattr(task.specifications, tier),
                tree=repository_tree(ws.prepared_dir, limit=70),
                files=file_block(ws.prepared_dir, task.target_files, budget=60000),
                imports=import_hints(ws.analysis, ws.prepared_dir),
            )
            (tier_dir / "prompt.md").write_text(prompt)
            try:
                response, llm = client.complete_json(
                    prompt, AgentResponse, system=AGENT_SYSTEM, temperature=0.0,
                    max_tokens=max_tokens, repair_attempts=1,
                )
                run.token_usage = {
                    "prompt_tokens": llm.usage.get("prompt_tokens", 0),
                    "completion_tokens": llm.usage.get("completion_tokens", 0),
                }
                run.latency_s = round(time.monotonic() - started, 2)
                (tier_dir / "response.json").write_text(response.model_dump_json(indent=2))
                changes = {edit.path: edit.content for edit in response.files}
                try:
                    candidate_patch = build_patch(ws.prepared_dir, changes, ws.root / "generation")
                    run.patch_generated = True
                except PatchError as exc:
                    run.execution_errors.append(f"patch build failed: {exc}")
                    candidate_patch = ""
                run.candidate_patch = candidate_patch
                (tier_dir / "candidate.patch").write_text(candidate_patch)
            except LLMError as exc:
                run.execution_errors.append(f"model call failed: {exc}")
                run.latency_s = round(time.monotonic() - started, 2)
                evaluation.runs.append(run)
                (tier_dir / "error.txt").write_text(str(exc))
                continue

            if not candidate_patch.strip():
                evaluation.runs.append(run)
                continue

            grade, applied, error = _grade(
                settings,
                runner,
                ws,
                task,
                tests_text,
                candidate_patch,
                tier,
                tier_dir,
                label=f"{task_id}-{_slug(model)}-{tier}",
            )
            run.patch_applied = applied
            if error:
                run.execution_errors.append(f"patch apply failed: {error}")
            run.grading = grade.execution
            run.tests_passed = grade.execution.totals.get("passed", 0)
            run.tests_failed = grade.execution.totals.get("failed", 0)
            run.tests_errors = grade.execution.totals.get("error", 0)
            run.passed = bool(applied and grade.passed)
            run.log_file = grade.execution.log_file
            (tier_dir / "grading.json").write_text(
                json.dumps(
                    {
                        "passed": run.passed,
                        "exit_code": grade.execution.exit_code,
                        "totals": grade.execution.totals,
                        "failed_tests": grade.execution.failed_tests,
                        "patch_applied": applied,
                    },
                    indent=2,
                )
            )
            evaluation.runs.append(run)

        if evaluation.runs:
            gradable = [run for run in evaluation.runs if run.patch_generated]
            evaluation.pass_rate = {
                tier: (100.0 if any(r.tier == tier and r.passed for r in gradable) else 0.0)
                for tier in selected_tiers
                if any(r.tier == tier for r in gradable)
            }
            errored = [run for run in evaluation.runs if not run.patch_generated]
            if errored:
                report.notes.append(
                    f"{model}: {len(errored)} tier run(s) produced no candidate patch (provider or "
                    "format failure) and are excluded from the pass rate; see execution_errors"
                )
        report.models.append(evaluation)

    diagnosis = diagnose(report)
    report.notes.extend(diagnosis.get("notes", []))
    (settings.evaluations_dir / f"{task_id}.json").write_text(report.model_dump_json(indent=2))
    (artifacts_root / "diagnostics.json").write_text(json.dumps(diagnosis, indent=2))
    return report
