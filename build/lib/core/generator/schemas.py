"""Structured-output schemas requested from the LLM generators."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["feature", "bugfix", "refactor", "performance", "robustness"]
Difficulty = Literal["easy", "medium", "hard"]


class TaskDraft(BaseModel):
    """What the task generator must return."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=5, max_length=120)
    category: Category
    difficulty: Difficulty
    target_files: list[str] = Field(min_length=1, max_length=3)
    tier1: str = Field(min_length=20)
    tier2: str = Field(min_length=40)
    tier3: str = Field(min_length=60)
    acceptance_criteria: list[str] = Field(min_length=2, max_length=10)
    rationale: str = ""

    @model_validator(mode="after")
    def _tiers_distinct(self) -> "TaskDraft":
        tiers = {self.tier1.strip(), self.tier2.strip(), self.tier3.strip()}
        if len(tiers) < 3:
            raise ValueError("tier1, tier2 and tier3 must be three distinct specifications")
        return self


class FileEdit(BaseModel):
    path: str
    content: str = Field(min_length=1)


class ReferenceDraft(BaseModel):
    """Complete replacement contents for the files the task asks the agent to change."""

    model_config = ConfigDict(extra="forbid")

    files: list[FileEdit] = Field(min_length=1)
    notes: str = ""


class FileEditOp(BaseModel):
    """One exact find/replace operation on a repository file."""

    model_config = ConfigDict(extra="forbid")

    path: str
    find: str = Field(min_length=1)
    replace: str


class EditDraft(BaseModel):
    """A minimal set of edits that implement the task."""

    model_config = ConfigDict(extra="forbid")

    edits: list[FileEditOp] = Field(min_length=1)
    notes: str = ""


class TestDraft(BaseModel):
    """The clean-room test module authored without access to the reference solution."""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=200)
    notes: str = ""
