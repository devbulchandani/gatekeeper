"""Harbor 0.25.x package export: layout, metadata, and the verifier reward rule."""

from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path

import pytest

from core.config import Settings
from core.harbor import SCORE_PY, HarborExportError, build_harbor_package
from core.models import (
    AuditReport,
    Gate1Result,
    Gate2Result,
    Gate3Result,
    Gate4Result,
    Gates,
    RepositoryRef,
    Specifications,
    TaskSpec,
    TestExecution,
)
from core.store import TaskStore

TASK = TaskSpec(
    task_id="GK-0023",
    seed=7,
    title="Add a custom separator argument to natural_list",
    category="feature",
    difficulty="easy",
    repository=RepositoryRef(url="https://github.com/pallets/click", commit="b2e30a175449cfda909ee4fbf4a29a6a071cad53"),
    specifications=Specifications(
        tier1="Add a separator option.",
        tier2="Add `separator: str = '; '` to `echo`.",
        tier3="Add `separator: str = '; '` to `click.echo`; it joins list arguments with the separator.",
    ),
    target_files=["src/click/utils.py"],
)

F2P = [
    "tests/test_gatekeeper.py::test_separator_basic",
    "tests/test_gatekeeper.py::test_separator_default[1]",
]


def _execution(label: str, totals: dict, failed: list[str]) -> TestExecution:
    return TestExecution(
        label=label,
        suite="new",
        command=["pytest"],
        exit_code=0 if not failed else 1,
        passed=not failed,
        totals=totals,
        failed_tests=failed,
    )


def _audit() -> AuditReport:
    return AuditReport(
        task_id="GK-0023",
        decision="accepted",
        gates=Gates(
            gate1_reference=Gate1Result(
                status="passed",
                baseline=_execution("baseline", {"passed": 1637, "skipped": 24, "collected": 1661}, []),
                do_nothing=_execution("do_nothing", {"passed": 0, "failed": 2, "collected": 2}, F2P),
                reference_new=_execution("reference_new", {"passed": 2, "collected": 2}, []),
            ),
            gate2_mutation=Gate2Result(status="passed", mutation_score=100.0, valid_mutants=11, killed_mutants=11),
            gate3_saboteur=Gate3Result(status="passed"),
            gate4_alignment=Gate4Result(status="passed", summary="aligned"),
        ),
        duration_s=23.0,
    )


def _store(tmp_path) -> TaskStore:
    base = Settings.from_env()
    settings = Settings(
        **{
            **base.__dict__,
            "datasets_dir": tmp_path / "datasets",
            "work_dir": tmp_path / "work",
            "cache_dir": tmp_path / "cache",
            "users_root": tmp_path / "datasets" / "users",
            "auth_file": tmp_path / "var" / "auth.json",
        }
    )
    settings.ensure_dirs()
    return TaskStore(settings)


def _certify(store: TaskStore) -> None:
    bundle = store.accepted_dir / TASK.task_id
    (bundle / "tests").mkdir(parents=True)
    (bundle / "reference").mkdir(parents=True)
    (bundle / "task.json").write_text(TASK.model_dump_json(indent=2))
    (bundle / "tests" / "test_gatekeeper.py").write_text("def test_x():\n    assert True\n")
    (bundle / "reference" / "solution.patch").write_text("diff --git a/x b/x\nindex 1..2 100644\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-a\n+b\n")
    (bundle / "audit.json").write_text(_audit().model_dump_json(indent=2))


@pytest.fixture()
def package(tmp_path, monkeypatch):
    store = _store(tmp_path)
    _certify(store)
    monkeypatch.setattr(
        "core.harbor._existing_test_files", lambda settings, task: ["tests/test_basic.py", "tests/test_utils.py"]
    )
    monkeypatch.setattr(
        "core.harbor._repo_install_lines",
        lambda settings, task: ["RUN pip install --no-cache-dir -e . || true"],
    )
    return build_harbor_package(store, TASK.task_id, base_tag="8.4.2", license_id="BSD-3-Clause")


def test_package_has_the_harbor_layout(package) -> None:
    for relative in (
        "instruction.md",
        "task.toml",
        "environment/Dockerfile",
        "solution/solve.sh",
        "tests/test.sh",
        "tests/score.py",
        "tests/fail_to_pass.json",
        "tests/pass_to_pass.json",
        "tests/test_gatekeeper.py",
    ):
        assert (package.path / relative).is_file(), relative
    assert (package.path / "solution" / "solve.sh").stat().st_mode & 0o111
    assert (package.path / "tests" / "test.sh").stat().st_mode & 0o111


def test_task_toml_records_the_base_commit_and_license(package) -> None:
    data = tomllib.loads((package.path / "task.toml").read_text())
    assert data["schema_version"] == "1.0"
    assert data["task"]["name"] == "gatekeeper/click__gk-0023"
    assert data["metadata"]["base_commit"] == TASK.repository.commit
    assert data["metadata"]["license"] == "BSD-3-Clause"
    assert data["metadata"]["repository"] == "https://github.com/pallets/click"
    assert data["metadata"]["gatekeeper"]["mutation_score"] == 100.0
    assert data["environment"]["cpus"] == 2


def test_instruction_is_the_strict_spec(package) -> None:
    text = (package.path / "instruction.md").read_text()
    assert TASK.specifications.tier3 in text
    assert "Do not modify anything under `tests/`" in text
    assert TASK.repository.commit in text


def test_fail_to_pass_is_the_recorded_gate1_list(package) -> None:
    assert json.loads((package.path / "tests" / "fail_to_pass.json").read_text()) == F2P
    pass_to_pass = json.loads((package.path / "tests" / "pass_to_pass.json").read_text())
    assert pass_to_pass["tests"] == ["tests/test_basic.py", "tests/test_utils.py"]
    assert pass_to_pass["expected_executed"] == 1661  # 1637 passed + 24 skipped


def test_solve_sh_embeds_and_applies_the_patch(package) -> None:
    solve = (package.path / "solution" / "solve.sh").read_text()
    assert "git apply --whitespace=nowarn" in solve
    assert "diff --git a/x b/x" in solve
    assert solve.count("GATEKEEPER_SOLUTION_PATCH_EOF") == 2


def test_dockerfile_pins_the_commit_and_installs_less(package) -> None:
    dockerfile = (package.path / "environment" / "Dockerfile").read_text()
    assert f"git -C /testbed checkout --quiet {TASK.repository.commit}" in dockerfile
    assert "git clone --quiet https://github.com/pallets/click.git" in dockerfile
    assert "less" in dockerfile  # click's pager tests need the binary
    assert "pytest-json-report" in dockerfile


# ---------------------------------------------------------------------------
# The verifier reward rule, executed as the real standalone script
# ---------------------------------------------------------------------------
def _run_scorer(tmp_path: Path, feature: dict, regression: dict, f2p: list[str], p2p: dict) -> float:
    root = tmp_path / "verifier"
    tests_dir = root / "tests"
    runs = root / "runs"
    logs = root / "logs"
    for path in (tests_dir, runs, logs):
        path.mkdir(parents=True)
    (tests_dir / "fail_to_pass.json").write_text(json.dumps(f2p))
    (tests_dir / "pass_to_pass.json").write_text(json.dumps(p2p))
    (runs / "feature.json").write_text(json.dumps(feature))
    (runs / "regression.json").write_text(json.dumps(regression))
    script = (tests_dir / "score.py")
    script.write_text(
        SCORE_PY.replace('Path("/logs/verifier")', f'Path("{logs}")')
        .replace('Path("/tmp/verifier/feature.json")', f'Path("{runs / "feature.json"}")')
        .replace('Path("/tmp/verifier/regression.json")', f'Path("{runs / "regression.json"}")')
        .replace('Path("/tests")', f'Path("{tests_dir}")')
    )
    subprocess.run(["python3", str(script)], check=True, capture_output=True, text=True)
    return float((logs / "reward.txt").read_text().strip())


def _report(node_ids: list[str], outcome: str = "passed") -> dict:
    return {"tests": [{"nodeid": node, "outcome": outcome} for node in node_ids]}


def test_scorer_oracle_is_one_and_nop_is_zero(tmp_path) -> None:
    p2p = {"tests": ["tests/test_basic.py"], "expected_executed": 2, "expected_passed": 2}
    regression = _report(["tests/test_basic.py::a", "tests/test_basic.py::b"])
    assert _run_scorer(tmp_path / "oracle", _report(F2P), regression, F2P, p2p) == 1.0

    nop_feature = {"tests": [{"nodeid": node, "outcome": "failed"} for node in F2P]}
    assert _run_scorer(tmp_path / "nop", nop_feature, regression, F2P, p2p) == 0.0


def test_scorer_partial_feature_share_and_regression_guard(tmp_path) -> None:
    p2p = {"tests": ["tests/test_basic.py"], "expected_executed": 2, "expected_passed": 2}
    regression = _report(["tests/test_basic.py::a", "tests/test_basic.py::b"])
    partial = _report([F2P[0]], "passed") | {"tests": [{"nodeid": F2P[0], "outcome": "passed"}, {"nodeid": F2P[1], "outcome": "failed"}]}
    assert _run_scorer(tmp_path / "partial", partial, regression, F2P, p2p) == 0.5

    broken = {"tests": [{"nodeid": "tests/test_basic.py::a", "outcome": "failed"}, {"nodeid": "tests/test_basic.py::b", "outcome": "passed"}]}
    assert _run_scorer(tmp_path / "broken", _report(F2P), broken, F2P, p2p) == 0.0

    missing = _report(["tests/test_basic.py::a"])
    assert _run_scorer(tmp_path / "missing", _report(F2P), missing, F2P, p2p) == 0.0

    # xfail-marked existing tests are legitimate: click's suite has one, and it must not fail the task.
    with_xfail = {"tests": [
        {"nodeid": "tests/test_basic.py::a", "outcome": "passed"},
        {"nodeid": "tests/test_basic.py::b", "outcome": "xfailed"},
    ]}
    assert _run_scorer(tmp_path / "xfail", _report(F2P), with_xfail, F2P, p2p) == 1.0


def test_export_refuses_staging_bundles(tmp_path, monkeypatch) -> None:
    store = _store(tmp_path)
    staged = store.staging_dir / TASK.task_id
    staged.mkdir(parents=True)
    (staged / "task.json").write_text(TASK.model_dump_json(indent=2))
    monkeypatch.setattr("core.harbor._existing_test_files", lambda settings, task: [])
    monkeypatch.setattr("core.harbor._repo_install_lines", lambda settings, task: [])
    with pytest.raises(HarborExportError, match="not certified"):
        build_harbor_package(store, TASK.task_id)


def test_export_refuses_bundles_without_fail_to_pass_evidence(tmp_path, monkeypatch) -> None:
    store = _store(tmp_path)
    _certify(store)
    audit = json.loads((store.accepted_dir / TASK.task_id / "audit.json").read_text())
    audit["gates"]["gate1_reference"]["do_nothing"]["failed_tests"] = []
    (store.accepted_dir / TASK.task_id / "audit.json").write_text(json.dumps(audit))
    monkeypatch.setattr("core.harbor._existing_test_files", lambda settings, task: ["tests/test_basic.py"])
    monkeypatch.setattr("core.harbor._repo_install_lines", lambda settings, task: [])
    with pytest.raises(HarborExportError, match="fail-to-pass"):
        build_harbor_package(store, TASK.task_id)
