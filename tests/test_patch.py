"""Unit tests for unified-diff parsing, validation and application."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from core.patch import (
    PatchError,
    apply_patch,
    build_patch,
    changed_files,
    deleted_files,
    parse_changed_lines,
    patch_stats,
    validate_patch,
)

SIMPLE_PATCH = """\
diff --git a/mod.py b/mod.py
--- a/mod.py
+++ b/mod.py
@@ -1,2 +1,3 @@
 x = 1
+y = 2
 z = 3
"""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, timeout=60)


@pytest.fixture()
def sample_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "mod.py").write_text("x = 1\nz = 3\n")
    _git(repo, "add", ".")
    _git(repo, "-c", "user.email=gk@example.com", "-c", "user.name=gk", "commit", "-qm", "init")
    return repo


def test_parse_changed_lines_counts_only_added_lines() -> None:
    patch = """\
--- a/mod.py
+++ b/mod.py
@@ -1,3 +1,3 @@
 keep = 1
-old = 2
+new = 2
 tail = 3
@@ -10,0 +11,2 @@
+first = 1
+second = 2
"""
    assert parse_changed_lines(patch) == {"mod.py": [2, 11, 12]}


def test_changed_files_and_stats() -> None:
    assert changed_files(SIMPLE_PATCH) == ["mod.py"]
    stats = patch_stats(SIMPLE_PATCH)
    assert stats == {"added": 1, "removed": 0, "files": 1}


def test_deleted_file_detection() -> None:
    patch = """\
--- a/old.py
+++ /dev/null
@@ -1 +0,0 @@
-x = 1
"""
    assert deleted_files(patch) == ["old.py"]


def test_validate_patch_rejects_protected_paths() -> None:
    patch = """\
--- a/tests/test_gatekeeper.py
+++ b/tests/test_gatekeeper.py
@@ -1,0 +1,1 @@
+def test_cheat(): pass
"""
    problems = validate_patch(patch)
    assert any("protected artifact" in problem for problem in problems)


def test_validate_patch_rejects_files_outside_targets() -> None:
    problems = validate_patch(SIMPLE_PATCH, allowed_files=["other.py"])
    assert any("outside the task target list" in problem for problem in problems)
    assert validate_patch(SIMPLE_PATCH, allowed_files=["mod.py"]) == []


def test_validate_patch_rejects_unsafe_paths() -> None:
    patch = SIMPLE_PATCH.replace("b/mod.py", "b/../escape.py")
    problems = validate_patch(patch)
    assert any("unsafe path" in problem for problem in problems)


def test_build_and_apply_round_trip(sample_repo: Path, tmp_path: Path) -> None:
    patch = build_patch(sample_repo, {"mod.py": "x = 10\nz = 3\nw = 4\n"}, tmp_path)
    assert "diff --git a/mod.py b/mod.py" in patch
    assert parse_changed_lines(patch)["mod.py"] == [1, 3]

    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(sample_repo), str(clone)], check=True, timeout=60)
    apply_patch(clone, patch)
    assert (clone / "mod.py").read_text() == "x = 10\nz = 3\nw = 4\n"


def test_apply_rejects_invalid_patch(sample_repo: Path) -> None:
    with pytest.raises(PatchError):
        apply_patch(sample_repo, "this is not a patch\n")


def test_build_patch_rejects_unsafe_relative_path(sample_repo: Path, tmp_path: Path) -> None:
    with pytest.raises(PatchError):
        build_patch(sample_repo, {"../escape.py": "x = 1\n"}, tmp_path)


def test_build_patch_requires_changes(sample_repo: Path, tmp_path: Path) -> None:
    with pytest.raises(PatchError):
        build_patch(sample_repo, {}, tmp_path)
