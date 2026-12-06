"""Export a certified Gatekeeper bundle as a Harbor 0.25.x task package.

Harbor (https://harborframework.com) defines a five-part task folder:

    instruction.md          the only file the agent sees
    task.toml               package metadata (name, authors, timeouts, base_commit)
    environment/Dockerfile  builds the repository at the pinned commit
    solution/solve.sh       applies the reference implementation
    tests/                  hidden tests, test runner, fail_to_pass / pass_to_pass lists

The exporter is a *projection* of stored audit evidence, never a re-run: the instruction is the
task's strict (tier 3) specification, `fail_to_pass.json` is the exact node-id list Gate 1 recorded
when it ran the hidden suite against the unchanged starter repo, and `pass_to_pass.json` carries the
existing-suite counts from the recorded baseline. A bundle that was not certified cannot be exported.
"""

from __future__ import annotations

import json
import re
import shutil
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.config import Settings
from core.models import PIPELINE_VERSION, TaskSpec
from core.store import TaskBundle, TaskStore

HARBOR_SCHEMA_VERSION = "1.0"
PATCH_DELIMITER = "GATEKEEPER_SOLUTION_PATCH_EOF"
DEFAULT_AUTHORS = [{"name": "Gatekeeper Task Factory"}]


class HarborExportError(RuntimeError):
    """Raised when a bundle cannot be projected into a Harbor package."""


@dataclass
class HarborPackage:
    task_id: str
    path: Path
    files: list[str]
    fail_to_pass: list[str]
    pass_to_pass_count: int


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _toml_string(value: str) -> str:
    # JSON string escaping is a subset of TOML basic-string escaping for the characters we emit.
    return json.dumps(value, ensure_ascii=False)


def _repo_slug(url: str) -> str:
    tail = url.rstrip("/").split("/")[-1].removesuffix(".git")
    return re.sub(r"[^a-z0-9._-]+", "-", tail.lower()).strip("-") or "repo"


def _package_name(task: TaskSpec) -> str:
    return f"gatekeeper/{_repo_slug(task.repository.url)}__{task.task_id.lower()}"


def _audit_evidence(audit) -> dict[str, Any]:  # noqa: ANN001 - pydantic model, kept loose
    gate1 = audit.gates.gate1_reference
    gate2 = audit.gates.gate2_mutation
    return {
        "decision": audit.decision,
        "certified_at": audit.created_at,
        "duration_s": audit.duration_s,
        "mutation_score": gate2.mutation_score,
        "valid_mutants": gate2.valid_mutants,
        "killed_mutants": gate2.killed_mutants,
        "baseline_executed": (
            sum(
                int(gate1.baseline.totals.get(key, 0))
                for key in ("passed", "failed", "errors", "error", "skipped", "xfailed", "xpassed")
            )
            if gate1.baseline
            else 0
        ),
        "baseline_passed": (gate1.baseline.totals.get("passed", 0) if gate1.baseline else 0),
        "fail_to_pass": list(gate1.do_nothing.failed_tests if gate1.do_nothing else []),
    }


def _instruction(task: TaskSpec, repository_url: str) -> str:
    targets = ", ".join(f"`{path}`" for path in task.target_files)
    return f"""# {task.title}

You are working in `/testbed`, a checkout of `{repository_url}` at commit
`{task.repository.commit}`. Implement the feature described below.

## Requirement

{task.specifications.tier3}

## Constraints

- Implement the behaviour above; keep the existing public API and behaviour working.
- Do not modify anything under `tests/` and do not add network access.
- The task lives in {targets}; keep the change scoped to what is asked.
- The repository's existing test suite must still pass when you are done.
"""


def _task_toml(task: TaskSpec, audit, *, license_id: str, base_tag: str) -> str:  # noqa: ANN001
    evidence = _audit_evidence(audit)
    lines = [
        'schema_version = "1.0"',
        "",
        "[task]",
        f"name = {_toml_string(_package_name(task))}",
        f"version = {_toml_string('1.0.0')}",
        f"description = {_toml_string(task.title)}",
        "authors = [" + ", ".join(f"{{ name = {_toml_string(a['name'])} }}" for a in DEFAULT_AUTHORS) + "]",
        "keywords = " + json.dumps(["feature", "python", "gatekeeper", _repo_slug(task.repository.url)]),
        "",
        "[metadata]",
        f"task_id = {_toml_string(task.task_id)}",
        f"base_commit = {_toml_string(task.repository.commit)}",
        f"repository = {_toml_string(task.repository.url)}",
        f"base_tag = {_toml_string(base_tag)}",
        f"difficulty = {_toml_string(task.difficulty)}",
        f"category = {_toml_string(task.category)}",
        f"license = {_toml_string(license_id)}",
        f"pipeline = {_toml_string('gatekeeper ' + PIPELINE_VERSION)}",
        "",
        "[metadata.gatekeeper]",
        f"decision = {_toml_string(evidence['decision'])}",
        f"certified_at = {_toml_string(evidence['certified_at'])}",
        f"mutation_score = {float(evidence['mutation_score'] or 0.0)}",
        f"valid_mutants = {int(evidence['valid_mutants'] or 0)}",
        f"killed_mutants = {int(evidence['killed_mutants'] or 0)}",
        f"baseline_executed = {int(evidence['baseline_executed'])}",
        f"baseline_passed = {int(evidence['baseline_passed'])}",
        f"fail_to_pass_count = {len(evidence['fail_to_pass'])}",
        "",
        "[verifier]",
        "timeout_sec = 600.0",
        "",
        "[agent]",
        "timeout_sec = 900.0",
        "",
        "[environment]",
        "build_timeout_sec = 1800.0",
        "cpus = 2",
        "memory_mb = 4096",
        "storage_mb = 10240",
        "",
    ]
    return "\n".join(lines)


def _dockerfile(task: TaskSpec, install_lines: list[str]) -> str:
    url = task.repository.url.removesuffix(".git")
    repo_install = "\n".join(install_lines)
    return f"""# Gatekeeper task environment: {task.repository.url} @ {task.repository.commit}
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \\
    PIP_NO_CACHE_DIR=1 \\
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git ca-certificates less \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /testbed

# The task starts from the recorded commit; nothing from the solution is present here.
RUN git clone --quiet {url}.git /testbed \\
    && git -C /testbed checkout --quiet {task.repository.commit}

# Same dependency install the auditor used for this repository (test extras + editable install).
{repo_install}
# Pin the exact test toolchain the task was certified with (pytest 8.x, as in the auditor image):
# click's own extras pull pytest 9, whose new deprecation warnings are errors under its config.
RUN pip install --no-cache-dir "pytest>=8,<9" "pytest-json-report>=1.5,<2" "pytest-timeout>=2.3,<3"

RUN mkdir -p /logs/verifier
"""


def _solve_sh(patch_text: str) -> str:
    if PATCH_DELIMITER in patch_text:
        raise HarborExportError("reference patch contains the heredoc delimiter; refusing to embed it")
    return f"""#!/bin/bash
set -euo pipefail

cd /testbed

cat > /tmp/gatekeeper_solution.patch <<'{PATCH_DELIMITER}'
{patch_text.rstrip()}
{PATCH_DELIMITER}

git apply --whitespace=nowarn /tmp/gatekeeper_solution.patch
echo "reference solution applied"
"""


TEST_SH = r"""#!/bin/bash
# Harbor verifier for a Gatekeeper task.
#
# 1. install the hidden suite (the agent never saw it), 2. run the fail-to-pass feature tests,
# 3. run the existing suite as the regression guard, 4. score per the validation matrix and write
# the reward to /logs/verifier/reward.txt.
set -uo pipefail

mkdir -p /logs/verifier /tmp/verifier

cp -f /tests/test_gatekeeper.py /testbed/tests/test_gatekeeper.py

cd /testbed

python -m pytest tests/test_gatekeeper.py -q -p no:cacheprovider \
    -W ignore::pytest.PytestUnknownMarkWarning \
    --json-report --json-report-file=/tmp/verifier/feature.json
echo $? > /tmp/verifier/feature.exit

# Bare `pytest` mirrors the repository's own configuration, exactly as the recorded baseline ran.
python -m pytest -q -p no:cacheprovider --ignore=tests/test_gatekeeper.py \
    --json-report --json-report-file=/tmp/verifier/regression.json
echo $? > /tmp/verifier/regression.exit

cp -f /tmp/verifier/feature.json /logs/verifier/feature.json 2>/dev/null || true
cp -f /tmp/verifier/regression.json /logs/verifier/regression.json 2>/dev/null || true

python /tests/score.py
"""

SCORE_PY = r'''"""Score a Gatekeeper Harbor task.

Reward rule (Innodata validation matrix):

* any existing (regression) test fails or disappears  -> 0.0
* every fail-to-pass feature test passes              -> 1.0
* otherwise                                           -> share of feature tests passing

The feature list is the exact node-id list Gate 1 recorded when it ran the hidden suite against the
unchanged starter repository, so a nop run scores 0.0 by construction and an oracle run scores 1.0.
"""

from __future__ import annotations

import json
from pathlib import Path

VERIFIER = Path("/logs/verifier")
FEATURE_REPORT = Path("/tmp/verifier/feature.json")
REGRESSION_REPORT = Path("/tmp/verifier/regression.json")
TESTS = Path("/tests")


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001 - a missing report is a failed run, not a crash
        return {}


def _outcomes(report: dict) -> dict[str, str]:
    return {entry["nodeid"]: entry.get("outcome", "") for entry in report.get("tests", [])}


def score() -> tuple[float, dict]:
    fail_to_pass = json.loads((TESTS / "fail_to_pass.json").read_text())
    pass_to_pass = json.loads((TESTS / "pass_to_pass.json").read_text())
    expected_executed = int(pass_to_pass.get("expected_executed", 0))

    feature = _outcomes(_load(FEATURE_REPORT))
    regression = _outcomes(_load(REGRESSION_REPORT))

    regressions = sorted(
        node
        for node, outcome in regression.items()
        if outcome not in {"passed", "skipped", "xfailed", "xpassed"}
    )
    missing = max(0, expected_executed - len(regression))
    total = len(fail_to_pass)
    passed = sum(1 for node in fail_to_pass if feature.get(node) == "passed")

    detail = {
        "fail_to_pass_total": total,
        "fail_to_pass_passed": passed,
        "regression_collected": len(regression),
        "regression_expected": expected_executed,
        "regression_failures": regressions[:20],
        "regression_missing": missing,
    }

    if regressions or (expected_executed and missing):
        return 0.0, detail
    if total == 0:
        return 0.0, detail
    if passed == total:
        return 1.0, detail
    return round(passed / total, 4), detail


def main() -> int:
    reward, detail = score()
    VERIFIER.mkdir(parents=True, exist_ok=True)
    (VERIFIER / "reward.txt").write_text(f"{reward}\n")
    (VERIFIER / "result.json").write_text(json.dumps({"reward": reward, **detail}, indent=2) + "\n")
    print(json.dumps({"reward": reward, **detail}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

PACKAGE_README = """# Harbor task package

Generated by Gatekeeper from a certified audit bundle.

```bash
# baseline: the reference is NOT applied, the feature tests must fail
harbor run -p . -a nop -k 1 -o ../../datasets/harbor-runs --no-delete -y

# oracle: the reference patch is applied, everything must pass
harbor run -p . -a oracle -k 1 -o ../../datasets/harbor-runs --no-delete -y
```

Expected rewards: `nop = 0.0`, `oracle = 1.0`.

`tests/fail_to_pass.json` is the exact pytest node-id list that failed on the unchanged starter
repository (recorded by Gate 1). `tests/pass_to_pass.json` lists the existing test files and the
collected/passed counts from the recorded baseline; the verifier fails the task if any existing test
fails or if tests disappear.
"""


def _test_module(files: list[str]) -> None:
    for relative in files:
        (Path(relative)).chmod(0o755)


def _repo_record(settings: Settings, task: TaskSpec):  # noqa: ANN201 - IngestRecord
    """The ingestion record for the task's repository (no Docker needed)."""
    from core.repo.ingest import RepoIngestor

    try:
        record = RepoIngestor(settings).load(task.repository.url)
    except Exception as exc:  # noqa: BLE001
        raise HarborExportError(f"repository record unavailable: {exc}") from exc
    if record is None:
        raise HarborExportError(f"repository {task.repository.url} has not been ingested")
    return record


def _existing_test_files(settings: Settings, task: TaskSpec) -> list[str]:
    record = _repo_record(settings, task)
    files = [path for path in record.analysis.test_files if path.endswith(".py")]
    if not files:
        raise HarborExportError("ingestion recorded no test files; cannot build pass_to_pass.json")
    return sorted(files)


def _repo_install_lines(settings: Settings, task: TaskSpec) -> list[str]:
    """Dockerfile RUN lines that install the repository's test dependencies (audited environment)."""
    from core.repo.ingest import install_lines

    record = _repo_record(settings, task)
    prepared = Path(record.prepared_dir)
    if not prepared.is_dir():
        raise HarborExportError(
            f"prepared repository snapshot is missing at {prepared}; re-ingest before exporting"
        )
    lines, _ = install_lines(prepared)
    return lines


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------
def build_harbor_package(
    store: TaskStore,
    task_id: str,
    *,
    out_root: Path | None = None,
    license_id: str = "",
    base_tag: str = "",
) -> HarborPackage:
    try:
        bundle = store.find_bundle(task_id)
    except Exception as exc:  # noqa: BLE001
        raise HarborExportError(str(exc)) from exc
    if bundle is None:
        raise HarborExportError(f"task {task_id} not found for owner {store.owner}")
    if bundle.path.parent != store.accepted_dir:
        raise HarborExportError(f"{task_id} is not certified; only accepted bundles can be exported")
    audit = store.read_audit(bundle)
    if audit is None or audit.decision != "accepted":
        raise HarborExportError(f"{task_id} has no accepted audit evidence")
    task = bundle.task

    gate1 = audit.gates.gate1_reference
    fail_to_pass = list(gate1.do_nothing.failed_tests) if gate1.do_nothing else []
    if not fail_to_pass:
        raise HarborExportError(
            f"{task_id} has no recorded fail-to-pass node ids; re-audit to refresh Gate 1 evidence"
        )
    baseline = gate1.baseline
    if baseline is None or not baseline.totals.get("collected"):
        raise HarborExportError(f"{task_id} has no recorded baseline counts")
    if not bundle.tests_path.exists() or not bundle.patch_path.exists():
        raise HarborExportError(f"{task_id} is missing its hidden tests or reference patch")

    existing = _existing_test_files(store.settings, task)
    install = _repo_install_lines(store.settings, task)
    target = (out_root or (store.root / "harbor")) / task.task_id

    if target.exists():
        shutil.rmtree(target)
    (target / "environment").mkdir(parents=True)
    (target / "solution").mkdir(parents=True)
    (target / "tests").mkdir(parents=True)

    instruction = _instruction(task, task.repository.url)
    (target / "instruction.md").write_text(instruction)
    (target / "task.toml").write_text(
        _task_toml(task, audit, license_id=license_id or "BSD-3-Clause", base_tag=base_tag)
    )
    (target / "environment" / "Dockerfile").write_text(_dockerfile(task, install))
    (target / "solution" / "solve.sh").write_text(_solve_sh(bundle.patch_path.read_text()))
    (target / "solution" / "solution.patch").write_text(bundle.patch_path.read_text())
    (target / "tests" / "test.sh").write_text(TEST_SH)
    (target / "tests" / "score.py").write_text(SCORE_PY)
    (target / "tests" / "test_gatekeeper.py").write_text(bundle.tests_path.read_text())
    (target / "tests" / "fail_to_pass.json").write_text(json.dumps(fail_to_pass, indent=2) + "\n")
    (target / "tests" / "pass_to_pass.json").write_text(
        json.dumps(
            {
                "tests": existing,
                "expected_executed": int(
                    sum(
                        int(baseline.totals.get(key, 0))
                        for key in ("passed", "failed", "errors", "error", "skipped", "xfailed", "xpassed")
                    )
                ),
                "expected_passed": int(baseline.totals.get("passed", 0)),
                "note": "existing repository suite; any failure or missing test fails the task",
            },
            indent=2,
        )
        + "\n"
    )
    (target / "README.md").write_text(PACKAGE_README)

    produced = sorted(str(path.relative_to(target)) for path in target.rglob("*") if path.is_file())
    _test_module(
        [
            str(target / "solution" / "solve.sh"),
            str(target / "tests" / "test.sh"),
        ]
    )
    return HarborPackage(
        task_id=task.task_id,
        path=target,
        files=produced,
        fail_to_pass=fail_to_pass,
        pass_to_pass_count=len(existing),
    )


def package_metadata(path: Path) -> dict[str, Any]:
    """Parse a generated package's task.toml (used by the CLI and the tests)."""
    return tomllib.loads((Path(path) / "task.toml").read_text())
