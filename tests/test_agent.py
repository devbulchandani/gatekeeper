"""Unit tests for the tool-using agent protocol helpers (no model or docker calls)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from pydantic import ValidationError

from core.diff import DiffError, workspace_diff
from core.evaluator.agent import AgentStep, _render_transcript


def test_agent_step_accepts_write_file() -> None:
    step = AgentStep(tool="write_file", path="src/pkg/mod.py", content="x = 1\n")
    assert step.path == "src/pkg/mod.py"
    assert step.tool == "write_file"


def test_agent_step_rejects_unknown_tool() -> None:
    with pytest.raises(ValidationError):
        AgentStep(tool="rm_rf", command="rm -rf /")


def test_agent_step_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError):
        AgentStep(tool="finish", notes="done", surprise=True)


def test_render_transcript_keeps_recent_steps_and_truncates_output() -> None:
    entries = [
        {"step": i, "command": f"cmd-{i}", "exit_code": 0, "output": "x" * 5000} for i in range(1, 13)
    ]
    rendered = _render_transcript(entries)
    assert "$ cmd-4" not in rendered
    assert "$ cmd-5" in rendered
    assert "$ cmd-12" in rendered
    assert rendered.count("$ cmd-") == 8
    assert len(rendered) < 8 * 5000


def test_render_transcript_empty() -> None:
    assert _render_transcript([]) == "(nothing yet)"


def _init_repo(path: Path) -> Path:
    path.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "mod.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(
        ["git", "-c", "user.email=gk@example.com", "-c", "user.name=gk", "commit", "-qm", "init"],
        cwd=path,
        check=True,
    )
    return path


def test_workspace_diff_captures_edits_and_new_files(tmp_path) -> None:
    repo = _init_repo(tmp_path / "repo")
    (repo / "mod.py").write_text("x = 2\n")
    (repo / "new_file.py").write_text("y = 3\n")
    diff = workspace_diff(repo)
    assert "diff --git a/mod.py b/mod.py" in diff
    assert "+x = 2" in diff
    assert "new_file.py" in diff


def test_workspace_diff_is_empty_without_changes(tmp_path) -> None:
    repo = _init_repo(tmp_path / "repo")
    assert workspace_diff(repo).strip() == ""


def test_workspace_diff_rejects_non_repository(tmp_path) -> None:
    with pytest.raises(DiffError):
        workspace_diff(tmp_path)
