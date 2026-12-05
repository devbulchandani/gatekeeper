"""Unified-diff utilities.

Gatekeeper never trusts a patch blindly: it parses the diff to learn exactly which
lines the reference solution introduces (mutation scope), validates that no protected
artifact is touched, and applies it inside a throwaway clone.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import uuid
from pathlib import Path

PROTECTED_PREFIXES = ("tests/test_gatekeeper.py", "reference/", ".git/", "datasets/")

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


class PatchError(RuntimeError):
    pass


def _git(repo: Path, *args: str, timeout: float = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout
    )


def build_patch(repo_dir: Path, changes: dict[str, str], work_dir: Path) -> str:
    """Create a unified diff by writing ``changes`` into a scratch clone of ``repo_dir``."""
    if not changes:
        raise PatchError("no changes supplied")
    scratch = Path(work_dir) / f"patchscratch-{uuid.uuid4().hex[:8]}"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.parent.mkdir(parents=True, exist_ok=True)
    clone = subprocess.run(
        ["git", "clone", "--quiet", "--no-hardlinks", str(repo_dir), str(scratch)],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if clone.returncode != 0:
        raise PatchError(f"could not create patch scratch clone: {clone.stderr.strip()}")
    try:
        for rel, content in changes.items():
            _validate_relpath(rel)
            target = scratch / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if not content.endswith("\n"):
                content += "\n"
            target.write_text(content)
        add = _git(scratch, "add", "-A")
        if add.returncode != 0:
            raise PatchError(f"git add failed: {add.stderr.strip()}")
        diff = _git(scratch, "diff", "--cached", "--no-color", "--no-ext-diff", "--binary")
        if diff.returncode != 0:
            raise PatchError(f"git diff failed: {diff.stderr.strip()}")
        if not diff.stdout.strip():
            raise PatchError("generated patch is empty (no file content changed)")
        return diff.stdout
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def apply_patch(repo_dir: Path, patch_text: str, *, check_only: bool = False) -> None:
    """Apply a unified diff to a repository working tree."""
    if not patch_text.strip():
        raise PatchError("empty patch")
    patch_file = Path(repo_dir) / f".gk-{uuid.uuid4().hex[:8]}.patch"
    patch_file.write_text(patch_text)
    try:
        check = _git(repo_dir, "apply", "--check", "--whitespace=nowarn", str(patch_file))
        if check.returncode != 0:
            raise PatchError(f"patch does not apply cleanly: {check.stderr.strip()}")
        if check_only:
            return
        applied = _git(repo_dir, "apply", "--whitespace=nowarn", str(patch_file))
        if applied.returncode != 0:
            raise PatchError(f"patch application failed: {applied.stderr.strip()}")
    finally:
        patch_file.unlink(missing_ok=True)


def changed_files(patch_text: str) -> list[str]:
    files: list[str] = []
    for line in patch_text.splitlines():
        if line.startswith("+++ ") and line != "+++ /dev/null":
            path = line[4:].strip()
            if path.startswith("b/"):
                path = path[2:]
            files.append(path)
    return files


def deleted_files(patch_text: str) -> list[str]:
    deleted: list[str] = []
    new_path = None
    for line in patch_text.splitlines():
        if line.startswith("--- "):
            new_path = line[4:].strip()
        elif line.startswith("+++ ") and line.strip() == "+++ /dev/null" and new_path and new_path != "/dev/null":
            deleted.append(new_path[2:] if new_path.startswith("a/") else new_path)
    return deleted


def parse_changed_lines(patch_text: str) -> dict[str, list[int]]:
    """Map each file to the line numbers *added* in the new file (1-based, sorted)."""
    result: dict[str, set[int]] = {}
    current: str | None = None
    new_line = 0
    for raw in patch_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            if path == "/dev/null":
                current = None
                continue
            current = path[2:] if path.startswith("b/") else path
            result.setdefault(current, set())
            continue
        if raw.startswith("--- "):
            continue
        match = HUNK_RE.match(raw)
        if match:
            new_line = int(match.group(1))
            continue
        if current is None:
            continue
        if raw.startswith("+"):
            result[current].add(new_line)
            new_line += 1
        elif raw.startswith("-"):
            continue
        elif raw.startswith(" ") or raw == "":
            new_line += 1
        # "\ No newline at end of file" and metadata lines are ignored
    return {path: sorted(lines) for path, lines in result.items() if lines}


def validate_patch(patch_text: str, allowed_files: list[str] | None = None) -> list[str]:
    """Return a list of policy violations (empty means the patch is acceptable)."""
    problems: list[str] = []
    files = changed_files(patch_text)
    if not files:
        problems.append("patch does not modify any file")
    for path in files:
        if path.startswith("/") or ".." in Path(path).parts:
            problems.append(f"patch touches an unsafe path: {path}")
        if path.startswith(PROTECTED_PREFIXES):
            problems.append(f"patch touches a protected artifact: {path}")
        if allowed_files is not None and path not in allowed_files:
            problems.append(f"patch modifies a file outside the task target list: {path}")
    if deleted_files(patch_text):
        problems.append("patch deletes files, which is not allowed for reference solutions")
    return problems


def _validate_relpath(rel: str) -> None:
    if rel.startswith("/") or ".." in Path(rel).parts or not rel.strip():
        raise PatchError(f"unsafe repository path: {rel!r}")


def patch_stats(patch_text: str) -> dict[str, int]:
    added = sum(1 for line in patch_text.splitlines() if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in patch_text.splitlines() if line.startswith("-") and not line.startswith("---"))
    return {"added": added, "removed": removed, "files": len(changed_files(patch_text))}
