"""Unit tests for the Pydantic artifact schemas and the certification rule."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from core.auditor.orchestrator import certify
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


def make_task(**overrides) -> TaskSpec:
    payload = dict(
        task_id="GK-0001",
        seed=42,
        title="Add a thing",
        category="feature",
        difficulty="medium",
        repository=RepositoryRef(url="https://github.com/x/y", commit="abcdef1234567890"),
        specifications=Specifications(tier1="Do a thing.", tier2="Do a thing properly.", tier3="Do it exactly like this."),
        target_files=["src/mod.py"],
    )
    payload.update(overrides)
    return TaskSpec(**payload)


def test_task_spec_accepts_valid_payload() -> None:
    task = make_task()
    assert task.task_id == "GK-0001"
    assert task.generator_mode == "llm"


@pytest.mark.parametrize("task_id", ["GK-1", "gk-0001", "GK-00001", "TASK-0001"])
def test_task_spec_rejects_bad_task_id(task_id: str) -> None:
    with pytest.raises(ValidationError):
        make_task(task_id=task_id)


@pytest.mark.parametrize("target", ["/etc/passwd", "../outside.py"])
def test_task_spec_rejects_unsafe_target_files(target: str) -> None:
    with pytest.raises(ValidationError):
        make_task(target_files=[target])


def test_task_spec_rejects_empty_tier() -> None:
    with pytest.raises(ValidationError):
        make_task(specifications=Specifications(tier1="", tier2="b", tier3="c"))


def test_gates_default_to_inconclusive() -> None:
    gates = Gates()
    assert not gates.all_passed()
    assert gates.gate1_reference.status == "inconclusive"


def test_gates_require_every_gate_to_pass() -> None:
    gates = Gates(
        gate1_reference=Gate1Result(status="passed"),
        gate2_mutation=Gate2Result(status="passed"),
        gate3_saboteur=Gate3Result(status="passed"),
        gate4_alignment=Gate4Result(status="passed"),
    )
    assert gates.all_passed()
    gates.gate2_mutation.status = "inconclusive"
    assert not gates.all_passed()


def test_certify_only_accepts_all_passed() -> None:
    gates = Gates(
        gate1_reference=Gate1Result(status="passed"),
        gate2_mutation=Gate2Result(status="passed", mutation_score=100.0),
        gate3_saboteur=Gate3Result(status="passed"),
        gate4_alignment=Gate4Result(status="passed"),
    )
    decision, reasons = certify(gates)
    assert decision == "accepted"
    assert reasons == []


def test_certify_reports_failed_gate_evidence() -> None:
    gates = Gates(
        gate1_reference=Gate1Result(status="passed"),
        gate2_mutation=Gate2Result(status="failed", mutation_score=60.0, reasons=["score 60 < 85"]),
        gate3_saboteur=Gate3Result(status="passed"),
        gate4_alignment=Gate4Result(status="inconclusive", reasons=["judge unavailable"]),
    )
    decision, reasons = certify(gates)
    assert decision == "rejected"
    assert any("gate2_mutation failed" in reason for reason in reasons)
    assert any("gate4_alignment inconclusive" in reason for reason in reasons)


def test_audit_report_round_trips() -> None:
    report = AuditReport(task_id="GK-0001", decision="rejected", rejection_reasons=["nope"])
    restored = AuditReport.model_validate_json(report.model_dump_json())
    assert restored.decision == "rejected"
    assert restored.rejection_reasons == ["nope"]


def test_test_execution_summary() -> None:
    execution = TestExecution(
        label="x",
        suite="task_tests",
        command=["pytest"],
        exit_code=1,
        passed=False,
        totals={"passed": 3, "failed": 2},
    )
    assert "3 passed" in execution.summary()
    assert "2 failed" in execution.summary()
