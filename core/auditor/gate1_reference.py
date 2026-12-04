"""Gate 1 — baseline and reference validation.

Three independent checks, all backed by real container executions:

1. the repository baseline was recorded when the repo was ingested;
2. the hidden tests fail on the untouched starter repository (do-nothing control);
3. the reference patch makes the hidden tests pass without regressing existing tests.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from core.auditor.harness import (
    prepare_workspace,
    run_existing_tests,
    run_task_tests,
)
from core.config import Settings
from core.models import Gate1Result, TaskSpec
from core.repo.ingest import RepoWorkspace
from sandbox.docker_runner import DockerRunner


def run_gate1(
    settings: Settings,
    runner: DockerRunner,
    ws: RepoWorkspace,
    task: TaskSpec,
    patch_text: str,
    tests_text: str,
    log_dir: Path,
) -> Gate1Result:
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(log_dir / "work", ignore_errors=True)
    work = log_dir / "work"
    work.mkdir(parents=True, exist_ok=True)

    result = Gate1Result()
    existing_tests_present = bool(ws.analysis.test_files)
    result.existing_tests_present = existing_tests_present
    result.baseline_documented = True

    # -- Check 1: existing baseline ------------------------------------------
    baseline = ws.record.baseline
    if baseline is None and existing_tests_present:
        prep = prepare_workspace(ws, "baseline", with_plugin=False)
        baseline = run_existing_tests(
            runner, ws, prep, label="gate1-baseline", log_dir=log_dir
        ).execution
    result.baseline = baseline
    if existing_tests_present:
        result.baseline_passed = bool(baseline and baseline.passed)
        if baseline is None:
            result.reasons.append("existing tests are present but no baseline execution was recorded")
        elif not baseline.passed:
            result.reasons.append(
                f"existing repository tests fail at baseline: {baseline.summary()}"
            )
    else:
        result.baseline_passed = True
        result.reasons.append("repository has no existing tests; baseline recorded as empty")

    # -- Check 2: do-nothing control -----------------------------------------
    do_nothing_prep = prepare_workspace(ws, "do-nothing", tests_text=tests_text)
    do_nothing_run = run_task_tests(
        runner, ws, do_nothing_prep, label="gate1-do-nothing", log_dir=log_dir
    )
    result.do_nothing = do_nothing_run.execution
    result.do_nothing_failed_as_expected = (
        not do_nothing_run.passed and not do_nothing_run.execution.timed_out
    )
    if do_nothing_run.execution.timed_out:
        result.reasons.append("do-nothing control timed out instead of failing normally")
    elif do_nothing_run.passed:
        result.reasons.append(
            "hidden tests already pass on the untouched starter repository: the feature may exist "
            "already, or the tests do not exercise it"
        )

    # -- Check 3: reference solution -----------------------------------------
    reference_prep = prepare_workspace(ws, "reference", patch_text=patch_text, tests_text=tests_text)
    reference_new = run_task_tests(
        runner, ws, reference_prep, label="gate1-reference-new", log_dir=log_dir
    )
    result.reference_new = reference_new.execution
    result.reference_passed_new_tests = reference_new.passed
    if not reference_new.passed:
        result.reasons.append(
            f"reference solution does not pass the hidden tests: {reference_new.execution.summary()}"
        )

    if existing_tests_present:
        reference_existing = run_existing_tests(
            runner, ws, reference_prep, label="gate1-reference-existing", log_dir=log_dir
        )
        result.reference_existing = reference_existing.execution
        new_failures: list[str] = []
        if not reference_existing.passed:
            baseline_failures = set(baseline.failed_tests if baseline else [])
            new_failures = [t for t in reference_existing.execution.failed_tests if t not in baseline_failures]
            if not new_failures and baseline is not None and not baseline.passed:
                result.reasons.append(
                    "existing tests still fail exactly as at baseline (no regression introduced by the patch)"
                )
        result.reference_passed_existing_tests = reference_existing.passed or (
            bool(baseline) and not baseline.passed and not new_failures
        )
        if new_failures:
            result.reasons.append(
                "reference patch regresses existing tests: " + ", ".join(new_failures[:5])
            )
    else:
        result.reference_passed_existing_tests = True

    ok = (
        result.baseline_passed
        and result.do_nothing_failed_as_expected
        and result.reference_passed_new_tests
        and result.reference_passed_existing_tests
    )
    result.status = "passed" if ok else "failed"
    return result
