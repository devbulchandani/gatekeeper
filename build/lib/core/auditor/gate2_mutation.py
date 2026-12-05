"""Gate 2 — diff-scoped mutation testing.

Mutants are generated only on lines added by the reference patch, each mutant is executed
in its own container against the hidden test suite, and the mutation score is computed
from those executions. A mutant counts as killed only when the test suite fails *because*
the mutated program behaves differently; mutants that do not compile are excluded.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from core.auditor.harness import prepare_workspace, run_task_tests
from core.auditor.mutator import (
    generate_mutations,
    is_valid_program,
    render_mutant,
    select_mutations,
)
from core.config import Settings
from core.models import Gate2Result, MutantRecord, TaskSpec
from core.patch import parse_changed_lines
from core.repo.ingest import RepoWorkspace
from sandbox.docker_runner import DockerRunner


def _restore(workspace: Path, rel: str, original: str) -> None:
    result = subprocess.run(
        ["git", "-C", str(workspace), "checkout", "--", rel],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        (workspace / rel).write_text(original)


def run_gate2(
    settings: Settings,
    runner: DockerRunner,
    ws: RepoWorkspace,
    task: TaskSpec,
    patch_text: str,
    tests_text: str,
    log_dir: Path,
    *,
    threshold: float | None = None,
    max_mutants: int | None = None,
) -> Gate2Result:
    threshold = settings.mutation_threshold if threshold is None else threshold
    max_mutants = settings.mutation_max_mutants if max_mutants is None else max_mutants
    log_dir = Path(log_dir) / "gate2"
    log_dir.mkdir(parents=True, exist_ok=True)

    result = Gate2Result(threshold=threshold)
    changed_lines = parse_changed_lines(patch_text)
    result.changed_lines = changed_lines
    if not changed_lines:
        result.status = "inconclusive"
        result.reasons.append("reference patch adds no executable lines; nothing to mutate")
        return result

    prep = prepare_workspace(ws, f"{task.task_id}-gate2", patch_text=patch_text, tests_text=tests_text)

    sanity = run_task_tests(runner, ws, prep, label="gate2-sanity", log_dir=log_dir)
    if not sanity.passed:
        result.status = "inconclusive"
        result.reasons.append(
            "hidden tests do not pass against the reference solution, so mutants cannot be "
            f"classified: {sanity.execution.summary()}"
        )
        return result

    candidates: list[MutantRecord] = []
    pending: list[tuple[MutantRecord, object, str]] = []
    for rel, lines in changed_lines.items():
        path = prep.path / rel
        if not path.exists():
            result.excluded_mutants.append(
                MutantRecord(
                    mutant_id="",
                    file=rel,
                    line=0,
                    col=0,
                    operator="n/a",
                    original="",
                    mutated="",
                    status="excluded",
                    reason="changed file is missing after patch application",
                )
            )
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        mutations = generate_mutations(source, set(lines), file=rel)
        for index, mutation in enumerate(mutations):
            mutant_source = render_mutant(source, mutation)
            record = MutantRecord(
                mutant_id=f"M{len(candidates) + len(result.excluded_mutants) + 1:03d}",
                file=rel,
                line=mutation.lineno,
                col=mutation.col,
                operator=mutation.operator,
                original=mutation.original,
                mutated=mutation.mutated,
                status="survived",
            )
            if mutant_source == source:
                record.status = "excluded"
                record.reason = "mutation is a no-op"
                result.excluded_mutants.append(record)
                continue
            if not is_valid_program(mutant_source, rel):
                record.status = "excluded"
                record.reason = "mutant does not compile"
                result.excluded_mutants.append(record)
                continue
            candidates.append(record)
            pending.append((record, mutation, source))

    result.total_mutants = len(candidates) + len(result.excluded_mutants)
    selected = set(select_mutations([mutation for _, mutation, _ in pending], max_mutants, seed=task.seed))

    executed: list[MutantRecord] = []
    for record, mutation, original_source in pending:
        if mutation not in selected:
            continue
        workspace_file = prep.path / record.file
        mutant_source = render_mutant(original_source, mutation)
        workspace_file.write_text(mutant_source)
        try:
            run = run_task_tests(
                runner,
                ws,
                prep,
                label=f"gate2-{record.mutant_id}",
                log_dir=log_dir,
                timeout=min(settings.sandbox_timeout, 300),
            )
            record.exit_code = run.execution.exit_code
            record.duration_s = run.execution.duration_s
            record.log_file = run.execution.log_file
            if run.execution.timed_out:
                record.status = "error"
                record.reason = "mutant execution timed out"
            elif run.passed:
                record.status = "survived"
                record.reason = "hidden tests still pass with the mutant"
            else:
                record.status = "killed"
                record.killed_by = (
                    run.execution.failed_tests[0]
                    if run.execution.failed_tests
                    else "collection or import error"
                )
        finally:
            _restore(prep.path, record.file, original_source)
        executed.append(record)

    result.all_mutants = executed + result.excluded_mutants
    result.valid_mutants = len([m for m in executed if m.status in {"killed", "survived"}])
    result.killed_mutants = len([m for m in executed if m.status == "killed"])
    result.surviving_mutants = [m for m in executed if m.status == "survived"]
    result.mutation_score = (
        round(result.killed_mutants / result.valid_mutants * 100, 1) if result.valid_mutants else 0.0
    )

    if result.valid_mutants == 0:
        result.status = "inconclusive"
        result.reasons.append("no valid mutants could be generated from the changed lines")
        result.note = "mutation gate inconclusive; no fabricated score"
    elif result.mutation_score < threshold:
        result.status = "failed"
        result.reasons.append(
            f"mutation score {result.mutation_score}% is below the required {threshold}% "
            f"({result.killed_mutants}/{result.valid_mutants} valid mutants killed)"
        )
    else:
        result.status = "passed"
    if result.surviving_mutants:
        result.note = "surviving mutants: " + ", ".join(
            f"{m.file}:{m.line} {m.operator} {m.original!r}->{m.mutated!r}"
            for m in result.surviving_mutants[:8]
        )
    return result
