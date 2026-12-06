"""Export tests: a certified bundle projects to JSON/JSONL; anything else is refused."""

from __future__ import annotations

import json

import pytest

from core.config import Settings
from core.export import ExportError, build_export, write_export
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
)
from core.store import TaskStore

TASK = TaskSpec(
    task_id="GK-0009",
    seed=42,
    title="Add a custom conjunction option to natural_list",
    category="feature",
    difficulty="easy",
    repository=RepositoryRef(url="https://github.com/python-humanize/humanize", commit="8faaddc54607"),
    specifications=Specifications(
        tier1="Add a custom conjunction option.",
        tier2="Add a conjunction keyword argument to natural_list.",
        tier3="Add conjunction: str = 'and' to natural_list; the default keeps today's output.",
    ),
    target_files=["src/humanize/lists.py"],
)

AUDIT = AuditReport(
    task_id="GK-0009",
    decision="accepted",
    gates=Gates(
        gate1_reference=Gate1Result(status="passed"),
        gate2_mutation=Gate2Result(status="passed", mutation_score=100.0, valid_mutants=11, killed_mutants=11),
        gate3_saboteur=Gate3Result(status="passed"),
        gate4_alignment=Gate4Result(status="passed", summary="aligned"),
    ),
    duration_s=31.8,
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
    (bundle / "reference" / "solution.patch").write_text("diff --git a/x b/x\n")
    (bundle / "audit.json").write_text(AUDIT.model_dump_json(indent=2))


def test_export_projects_the_stored_evidence(tmp_path) -> None:
    store = _store(tmp_path)
    _certify(store)
    record = build_export(store, "GK-0009")
    assert record["task_id"] == "GK-0009"
    assert record["prompts"]["tier3"].startswith("Add conjunction")
    assert "assert True" in record["tests"]
    assert record["patch"].startswith("diff --git")
    assert record["audit"]["decision"] == "accepted"
    assert record["audit"]["gates"]["gate2_mutation"]["status"] == "passed"
    assert record["audit"]["mutation"]["score"] == 100.0
    assert record["repository"]["commit"] == "8faaddc54607"


def test_export_writes_json_and_jsonl(tmp_path) -> None:
    store = _store(tmp_path)
    _certify(store)
    record = build_export(store, "GK-0009")
    json_path = write_export(store, record, fmt="json")
    assert json_path == store.exports_dir / "GK-0009.json"
    assert json.loads(json_path.read_text())["task_id"] == "GK-0009"

    jsonl_path = write_export(store, record, fmt="jsonl")
    lines = jsonl_path.read_text().splitlines()
    assert len(lines) == 1  # one record per line: exports can be concatenated
    assert json.loads(lines[0])["task_id"] == "GK-0009"


def test_export_refuses_uncertified_bundles(tmp_path) -> None:
    store = _store(tmp_path)
    staged = store.staging_dir / TASK.task_id
    staged.mkdir(parents=True)
    (staged / "task.json").write_text(TASK.model_dump_json(indent=2))
    with pytest.raises(ExportError, match="not certified"):
        build_export(store, "GK-0009")


def test_export_refuses_accepted_bundle_without_audit(tmp_path) -> None:
    store = _store(tmp_path)
    bundle = store.accepted_dir / TASK.task_id
    (bundle / "tests").mkdir(parents=True)
    (bundle / "reference").mkdir(parents=True)
    (bundle / "task.json").write_text(TASK.model_dump_json(indent=2))
    (bundle / "tests" / "test_gatekeeper.py").write_text("def test_x():\n    assert True\n")
    (bundle / "reference" / "solution.patch").write_text("diff --git a/x b/x\n")
    with pytest.raises(ExportError, match="no audit.json"):
        build_export(store, "GK-0009")


def test_export_unknown_task_and_bad_format(tmp_path) -> None:
    store = _store(tmp_path)
    with pytest.raises(ExportError, match="not found"):
        build_export(store, "GK-0404")
    _certify(store)
    record = build_export(store, "GK-0009")
    with pytest.raises(ExportError, match="unknown format"):
        write_export(store, record, fmt="yaml")
