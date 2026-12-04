"""Shared helpers for the auditor gates: workspace preparation and pytest invocation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.patch import apply_patch
from core.repo.analyzer import pythonpath_for
from core.repo.ingest import RepoWorkspace
from core.testing import TEST_FILE_REL, TIER_PLUGIN_NAME, install_test_file, install_tier_plugin
from sandbox.docker_runner import DockerRunner, Mount

PLUGIN_ENV = {"PYTEST_PLUGINS": TIER_PLUGIN_NAME}


@dataclass
class WorkspacePrep:
    path: Path
    pythonpath: list[str]
    test_rel: str = TEST_FILE_REL
    extra_env: dict[str, str] | None = None


def prepare_workspace(
    ws: RepoWorkspace,
    name: str,
    *,
    patch_text: str | None = None,
    tests_text: str | None = None,
    with_plugin: bool = True,
) -> WorkspacePrep:
    """Fresh copy of the prepared snapshot, optionally with patch and hidden tests applied."""
    path = ws.fresh_copy(name)
    if patch_text:
        apply_patch(path, patch_text)
    if tests_text is not None:
        install_test_file(path, tests_text)
    env = dict(PLUGIN_ENV) if with_plugin else {}
    if with_plugin:
        install_tier_plugin(path)
    return WorkspacePrep(path=path, pythonpath=pythonpath_for(ws.repo_dir, ws.analysis), extra_env=env)


def run_task_tests(
    runner: DockerRunner,
    ws: RepoWorkspace,
    prep: WorkspacePrep,
    *,
    label: str,
    log_dir: Path,
    marker: str = "",
    suite: str = "task_tests",
    timeout: float | None = None,
):
    """Run the hidden test module only."""
    return runner.run_pytest(
        prep.path,
        image=ws.image,
        label=label,
        suite=suite,
        log_dir=log_dir,
        marker=marker,
        pythonpath=prep.pythonpath,
        test_paths=[prep.test_rel],
        extra_env=prep.extra_env,
        timeout=timeout,
    )


def run_existing_tests(
    runner: DockerRunner,
    ws: RepoWorkspace,
    prep: WorkspacePrep,
    *,
    label: str,
    log_dir: Path,
    timeout: float | None = None,
):
    """Run the repository's own suite, excluding the hidden test module."""
    return runner.run_pytest(
        prep.path,
        image=ws.image,
        label=label,
        suite="existing_tests",
        log_dir=log_dir,
        pythonpath=prep.pythonpath,
        extra_args=[f"--ignore={prep.test_rel}"],
        extra_env=prep.extra_env,
        timeout=timeout,
    )


def grader_mounts(hidden_tests_dir: Path, reference_patch: Path) -> list[Mount]:
    """Read-only mounts that only ever exist in the grader container."""
    mounts = [Mount(host=hidden_tests_dir.resolve(), container="/grader/hidden_tests", mode="ro")]
    if reference_patch.exists():
        mounts.append(Mount(host=reference_patch.resolve(), container="/grader/reference/solution.patch", mode="ro"))
    return mounts
