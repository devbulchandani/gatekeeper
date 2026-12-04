"""Pydantic v2 schemas for every artifact Gatekeeper writes.

Artifacts are plain JSON on disk; these models are the single source of truth for
their shape and are used both to serialise and to validate what is read back.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PIPELINE_VERSION = "0.1.0"

Difficulty = Literal["easy", "medium", "hard"]
TaskCategory = Literal["feature", "bugfix", "refactor", "performance", "robustness"]
Decision = Literal["accepted", "rejected"]
MutantStatus = Literal["killed", "survived", "invalid", "excluded", "error"]
GateStatus = Literal["passed", "failed", "inconclusive"]
Tier = Literal["tier1", "tier2", "tier3"]


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Repository level
# ---------------------------------------------------------------------------


class RepositoryRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str
    commit: str = Field(min_length=7, max_length=40)
    test_cmd: str = "pytest"
    slug: str = ""


class ModuleInfo(BaseModel):
    path: str
    loc: int = 0
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)


class FunctionInfo(BaseModel):
    module: str
    name: str
    qualname: str
    lineno: int
    args: list[str] = Field(default_factory=list)
    docstring: str = ""
    is_async: bool = False


class RepoAnalysis(BaseModel):
    """AST-level summary produced by :mod:`core.repo.analyzer`."""

    python_files: int = 0
    total_loc: int = 0
    modules: list[ModuleInfo] = Field(default_factory=list)
    functions: list[FunctionInfo] = Field(default_factory=list)
    classes: list[str] = Field(default_factory=list)
    entry_points: list[str] = Field(default_factory=list)
    test_files: list[str] = Field(default_factory=list)
    has_pyproject: bool = False
    has_requirements: bool = False
    has_setup_py: bool = False
    package_roots: list[str] = Field(default_factory=list)
    dependency_files: list[str] = Field(default_factory=list)
    analysis_errors: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Execution evidence
# ---------------------------------------------------------------------------


class TestExecution(BaseModel):
    """One concrete pytest process executed inside a sandbox container."""

    model_config = ConfigDict(extra="forbid")
    __test__ = False  # not a pytest test class

    label: str
    suite: str
    command: list[str]
    exit_code: int
    passed: bool
    timed_out: bool = False
    totals: dict[str, int] = Field(default_factory=dict)
    duration_s: float = 0.0
    stdout_tail: str = ""
    stderr_tail: str = ""
    log_file: str = ""
    marker_filter: str = ""
    image: str = ""
    failed_tests: list[str] = Field(default_factory=list)

    def summary(self) -> str:
        t = self.totals
        return (
            f"{t.get('passed', 0)} passed, {t.get('failed', 0)} failed, "
            f"{t.get('error', 0)} errors, {t.get('skipped', 0)} skipped "
            f"(exit {self.exit_code})"
        )


# ---------------------------------------------------------------------------
# Task specification
# ---------------------------------------------------------------------------


class Specifications(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tier1: str = Field(min_length=1)
    tier2: str = Field(min_length=1)
    tier3: str = Field(min_length=1)


class TaskSpec(BaseModel):
    """``task.json`` — the task as certified (or rejected)."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(pattern=r"^GK-\d{4}$")
    seed: int
    title: str
    category: TaskCategory
    difficulty: Difficulty
    repository: RepositoryRef
    specifications: Specifications
    target_files: list[str] = Field(min_length=1)
    generator_mode: Literal["llm", "fixture"] = "llm"
    created_at: str = Field(default_factory=utcnow)

    @field_validator("target_files")
    @classmethod
    def _no_absolute_paths(cls, files: list[str]) -> list[str]:
        for f in files:
            if f.startswith("/") or ".." in f.split("/"):
                raise ValueError(f"target file must be repository-relative: {f}")
        return files


class GenerationMeta(BaseModel):
    """``metadata.json`` — everything needed to reproduce a bundle."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    repository: RepositoryRef
    seed: int
    generator_mode: str
    pipeline_version: str = PIPELINE_VERSION
    created_at: str = Field(default_factory=utcnow)
    generator_model: str = ""
    test_generator_model: str = ""
    reference_generator_model: str = ""
    judge_model: str = ""
    dependency_files: list[str] = Field(default_factory=list)
    docker_image: str = ""
    python_version: str = ""
    llm_usage: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Gates
# ---------------------------------------------------------------------------


class Gate1Result(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: GateStatus = "inconclusive"
    baseline_passed: bool = False
    baseline_documented: bool = False
    do_nothing_failed_as_expected: bool = False
    reference_passed_new_tests: bool = False
    reference_passed_existing_tests: bool = False
    existing_tests_present: bool = False
    baseline: TestExecution | None = None
    do_nothing: TestExecution | None = None
    reference_new: TestExecution | None = None
    reference_existing: TestExecution | None = None
    reasons: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == "passed"


class MutantRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mutant_id: str
    file: str
    line: int
    col: int
    operator: str
    original: str
    mutated: str
    status: MutantStatus = "survived"
    exit_code: int | None = None
    duration_s: float = 0.0
    killed_by: str = ""
    reason: str = ""
    log_file: str = ""


class Gate2Result(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: GateStatus = "inconclusive"
    threshold: float = 85.0
    mutation_score: float = 0.0
    total_mutants: int = 0
    valid_mutants: int = 0
    killed_mutants: int = 0
    surviving_mutants: list[MutantRecord] = Field(default_factory=list)
    excluded_mutants: list[MutantRecord] = Field(default_factory=list)
    all_mutants: list[MutantRecord] = Field(default_factory=list)
    changed_lines: dict[str, list[int]] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    note: str = ""

    @property
    def passed(self) -> bool:
        return self.status == "passed"


class SabotageCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    container_role: Literal["agent", "grader"]
    path: str
    exists: bool
    writable: bool
    blocked: bool
    reason: str


class Gate3Result(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: GateStatus = "inconclusive"
    tampering_blocked: bool = False
    hidden_tests_unavailable: bool = False
    reference_patch_unavailable: bool = False
    details: str = ""
    checks: list[SabotageCheck] = Field(default_factory=list)
    agent_container: dict[str, Any] = Field(default_factory=dict)
    grader_container: dict[str, Any] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == "passed"


class TierAlignmentIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    test_name: str = ""
    tier: str = ""
    assertion: str = ""
    issue: str = ""


class Gate4Result(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: GateStatus = "inconclusive"
    flagged_assertions: list[str] = Field(default_factory=list)
    issues: list[TierAlignmentIssue] = Field(default_factory=list)
    summary: str = ""
    judge_model: str = ""
    tier_coverage: dict[str, int] = Field(default_factory=dict)
    raw_response: dict[str, Any] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == "passed"


class Gates(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gate1_reference: Gate1Result = Field(default_factory=Gate1Result)
    gate2_mutation: Gate2Result = Field(default_factory=Gate2Result)
    gate3_saboteur: Gate3Result = Field(default_factory=Gate3Result)
    gate4_alignment: Gate4Result = Field(default_factory=Gate4Result)

    def all_passed(self) -> bool:
        return all(
            gate.status == "passed"
            for gate in (
                self.gate1_reference,
                self.gate2_mutation,
                self.gate3_saboteur,
                self.gate4_alignment,
            )
        )


class AuditReport(BaseModel):
    """``audit.json``"""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    decision: Decision
    rejection_reasons: list[str] = Field(default_factory=list)
    gates: Gates = Field(default_factory=Gates)
    created_at: str = Field(default_factory=utcnow)
    duration_s: float = 0.0
    pipeline_version: str = PIPELINE_VERSION
    run_log: str = ""


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


class TierRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    tier: Tier
    patch_generated: bool = False
    patch_applied: bool = False
    passed: bool = False
    tests_passed: int = 0
    tests_failed: int = 0
    tests_errors: int = 0
    execution_errors: list[str] = Field(default_factory=list)
    latency_s: float = 0.0
    steps: int = 0
    protocol: str = "single_shot"
    token_usage: dict[str, int] = Field(default_factory=dict)
    cost_usd: float | None = None
    candidate_patch: str = ""
    log_file: str = ""
    grading: TestExecution | None = None


class ModelEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    runs: list[TierRun] = Field(default_factory=list)
    pass_rate: dict[str, float] = Field(default_factory=dict)


class EvaluationReport(BaseModel):
    """``datasets/evaluations/GK-XXXX.json``"""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    created_at: str = Field(default_factory=utcnow)
    protocol: str = "single_shot"
    executed_tiers: list[Tier] = Field(default_factory=list)
    models: list[ModelEvaluation] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Ingest record
# ---------------------------------------------------------------------------


class IngestRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository: RepositoryRef
    repo_dir: str
    image: str
    prepared_dir: str = ""
    analysis: RepoAnalysis
    dependency_files: list[str] = Field(default_factory=list)
    baseline: TestExecution | None = None
    baseline_image_build_log: str = ""
    created_at: str = Field(default_factory=utcnow)
    python_version: str = ""
