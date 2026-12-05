"""Working-tree diff helpers (patch export from an agent or evaluator workspace)."""

from __future__ import annotations

import subprocess
from pathlib import Path

MAX_PATCH_BYTES = 512 * 1024


class DiffError(RuntimeError):
    pass


def _git(repo: Path, *args: str, timeout: float = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout
    )


def workspace_diff(workspace: Path) -> str:
    """Stage everything in ``workspace`` and return the unified diff against HEAD.

    Used to export ``candidate.patch`` from an agent workspace. The workspace is a throwaway
    clone, so staging changes here has no side effects outside it.
    """
    add = _git(workspace, "add", "-A", "--", ".")
    if add.returncode != 0:
        raise DiffError(f"git add failed: {add.stderr.strip()}")
    diff = _git(workspace, "diff", "--cached", "--no-color", "--no-ext-diff", "--binary")
    if diff.returncode != 0:
        raise DiffError(f"git diff failed: {diff.stderr.strip()}")
    if len(diff.stdout.encode()) > MAX_PATCH_BYTES:
        raise DiffError(f"candidate patch exceeds {MAX_PATCH_BYTES} bytes")
    return diff.stdout
