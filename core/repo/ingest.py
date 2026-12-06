"""Repository ingestion: clone, pin, analyse, containerise, baseline.

Repository code is *never* executed on the host. It runs only inside a container built
from the sandbox base image.

Two artifacts are produced per repository:

``repo/``
    The pristine clone at the pinned commit (never modified, never executed).

``prepared/``
    A snapshot of ``/opt/source`` taken *out of the built image* after dependency
    installation. It therefore contains generated files (``_version.py``, ``*.egg-info``)
    that a plain checkout would miss, plus a working ``.git`` index so patches can be
    applied and reverted inside throwaway copies.
"""

from __future__ import annotations

import fcntl
import json
import re
import shutil
import subprocess
import sys
import tomllib
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from core.config import Settings
from core.models import IngestRecord, RepositoryRef, TestExecution
from core.repo.analyzer import analyze_repository, pythonpath_for
from sandbox.docker_runner import DockerRunner, Mount

IGNORE = shutil.ignore_patterns(
    ".venv",
    "venv",
    "__pycache__",
    "*.pyc",
    ".pytest_cache",
    ".tox",
    ".nox",
    "node_modules",
    "datasets",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    "*.egg-info",
)

TEST_EXTRAS = ("test", "tests", "testing", "dev", "ci", "all")
REQUIREMENT_GLOBS = (
    "requirements*.txt",
    "requirements/*.txt",
    "tests/requirements*.txt",
    "testing/requirements*.txt",
    "dev-requirements*.txt",
    "requirements-test*.txt",
)


class IngestError(RuntimeError):
    """Raised when a repository cannot be ingested with real evidence."""


def slugify(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    if "://" in cleaned:
        tail = [part for part in re.split(r"[/:]", cleaned)[-2:] if part]
    else:
        tail = [Path(cleaned).name]
    slug = "__".join(tail)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", slug)
    return slug or "repo"


def _git(repo_dir: Path, *args: str, timeout: float = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args], capture_output=True, text=True, timeout=timeout
    )


@contextmanager
def repo_lock(workbench: Path, timeout: float = 300.0):
    """Serialise ingestion/snapshot work for one repository across processes.

    Two audits of the same repository run in separate processes but share ``prepared/`` and
    ``build/``. Without this lock, a concurrent re-ingest can delete the snapshot while another
    process is copying it (observed as a random FileNotFoundError naming a repository file).
    """
    workbench.mkdir(parents=True, exist_ok=True)
    lock_path = workbench / ".lock"
    with open(lock_path, "w", encoding="utf-8") as handle:
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise IngestError(f"timed out waiting for repository lock: {lock_path}")
                time.sleep(0.25)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


@dataclass
class RepoWorkspace:
    settings: Settings
    slug: str
    root: Path
    repo_dir: Path
    prepared_dir: Path
    record: IngestRecord

    @property
    def image(self) -> str:
        return self.record.image

    @property
    def analysis(self):
        return self.record.analysis

    def fresh_copy(self, name: str) -> Path:
        """Copy the prepared snapshot into a throwaway workspace directory."""
        return fresh_copy(self.prepared_dir, self.root / "runs" / name)

    def logs(self, name: str) -> Path:
        path = self.root / "logs" / name
        path.mkdir(parents=True, exist_ok=True)
        return path


def fresh_copy(source: Path, target: Path) -> Path:
    if target.exists():
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target, symlinks=False)
    return target


def install_lines(repo_dir: Path) -> tuple[list[str], list[str]]:
    """Return Dockerfile RUN lines plus the dependency files they consume."""
    lines: list[str] = []
    used: list[str] = []

    requirement_files: list[Path] = []
    for pattern in REQUIREMENT_GLOBS:
        requirement_files.extend(sorted(repo_dir.glob(pattern)))
    seen: set[Path] = set()
    for req in requirement_files:
        if req in seen or not req.is_file() or req.parent.name in {"node_modules"}:
            continue
        seen.add(req)
        rel = req.relative_to(repo_dir).as_posix()
        lines.append(f"RUN pip install --no-cache-dir -r {rel} || true")
        used.append(rel)

    grouped: list[str] = []
    pyproject = repo_dir / "pyproject.toml"
    if pyproject.exists():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8", errors="replace"))
        except tomllib.TOMLDecodeError:
            data = {}
        extras = (data.get("project", {}) or {}).get("optional-dependencies", {}) or {}
        groups = data.get("dependency-groups", {}) or {}
        for name in TEST_EXTRAS:
            grouped.extend(str(item) for item in extras.get(name, []) or [])
            grouped.extend(
                str(item) for item in groups.get(name, []) or [] if isinstance(item, str)
            )
        if grouped:
            quoted = " ".join(_quote(item) for item in dict.fromkeys(grouped))
            lines.append(f"RUN pip install --no-cache-dir {quoted} || true")
            used.append("pyproject.toml[dependency-groups/optional-dependencies]")

    if (repo_dir / "pyproject.toml").exists() or (repo_dir / "setup.py").exists():
        lines.append("RUN pip install --no-cache-dir -e . || true")

    if not lines:
        lines.append("RUN true")
    return lines, used


def _quote(requirement: str) -> str:
    requirement = requirement.replace('"', "")
    return f"'{requirement}'" if ">" in requirement or "<" in requirement or "=" in requirement else requirement


class RepoIngestor:
    def __init__(self, settings: Settings, runner: DockerRunner | None = None) -> None:
        self.settings = settings
        self.runner = runner or DockerRunner(settings)

    # -- paths ---------------------------------------------------------------
    def workbench(self, url: str) -> Path:
        return self.settings.work_dir / "repos" / slugify(url)

    def load(self, url: str) -> IngestRecord | None:
        record_file = self.workbench(url) / "ingest.json"
        if not record_file.exists():
            return None
        try:
            return IngestRecord.model_validate_json(record_file.read_text())
        except ValueError:
            return None

    # -- ingestion -----------------------------------------------------------
    def ingest(
        self,
        url: str,
        *,
        refresh: bool = False,
        skip_baseline: bool = False,
        commit: str | None = None,
    ) -> RepoWorkspace:
        if not url or not isinstance(url, str):
            raise IngestError("a repository URL or local git path is required")
        self.runner.require_available()
        root = self.workbench(url)
        with repo_lock(root):
            return self._ingest_locked(
                url, root, refresh=refresh, skip_baseline=skip_baseline, commit=commit
            )

    def _ingest_locked(
        self,
        url: str,
        root: Path,
        *,
        refresh: bool,
        skip_baseline: bool,
        commit: str | None = None,
    ) -> "RepoWorkspace":
        root.mkdir(parents=True, exist_ok=True)
        repo_dir = root / "repo"
        prepared_dir = root / "prepared"

        if refresh and repo_dir.exists():
            self._rm(repo_dir)
            self._rm(prepared_dir) if prepared_dir.exists() else None
        if not (repo_dir / ".git").exists():
            self._clone(url, repo_dir)

        if commit:
            # Pin a release tag or commit before anything is analysed or built, so the whole
            # task package (environment/Dockerfile, task.toml base_commit) is reproducible.
            checkout = self.runner.run_host(
                ["git", "-C", str(repo_dir), "checkout", "--quiet", commit], timeout=300
            )
            if not checkout.ok:
                raise IngestError(f"git checkout {commit} failed for {url}:\n{checkout.tail()}")
        commit = _git(repo_dir, "rev-parse", "HEAD").stdout.strip()
        if not commit:
            raise IngestError(f"could not resolve HEAD commit for {url}")

        analysis = analyze_repository(repo_dir)
        if analysis.python_files == 0:
            raise IngestError(f"{url} contains no Python files; Gatekeeper only supports Python repos")

        self.runner.ensure_base_image()
        image = f"gatekeeper-repo-{slugify(url).lower()}-{commit[:8]}"
        build_log = root / "logs" / "image-build.log"
        deps: list[str] = []
        if not self.runner.image_exists(image) or not prepared_dir.exists():
            build_result, dockerfile, used = self._build_repo_image(repo_dir, image, root)
            deps = used
            build_log.parent.mkdir(parents=True, exist_ok=True)
            build_log.write_text(
                f"# Dockerfile\n{dockerfile}\n\n# build\nexit={build_result.exit_code}\n"
                f"--- stdout ---\n{build_result.stdout}\n--- stderr ---\n{build_result.stderr}\n"
            )
            if not build_result.ok:
                raise IngestError(
                    f"failed to build repository image {image}. See {build_log}\n{build_result.tail()}"
                )
            self._snapshot_prepared(image, prepared_dir, root / "logs")

        repository = RepositoryRef(url=url, commit=commit, test_cmd="pytest", slug=slugify(url))
        record = IngestRecord(
            repository=repository,
            repo_dir=str(repo_dir),
            prepared_dir=str(prepared_dir),
            image=image,
            analysis=analysis,
            dependency_files=list(dict.fromkeys([*analysis.dependency_files, *deps])),
            baseline_image_build_log=str(build_log) if build_log.exists() else "",
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        )

        if not skip_baseline and analysis.test_files:
            workspace = fresh_copy(prepared_dir, root / "runs" / "baseline")
            run = self.runner.run_pytest(
                workspace,
                image=image,
                label="baseline",
                suite="existing_tests",
                log_dir=root / "logs",
                pythonpath=pythonpath_for(repo_dir, analysis),
            )
            record.baseline = run.execution

        (root / "ingest.json").write_text(record.model_dump_json(indent=2))
        return RepoWorkspace(
            settings=self.settings,
            slug=slugify(url),
            root=root,
            repo_dir=repo_dir,
            prepared_dir=prepared_dir,
            record=record,
        )

    def reopen(self, url: str) -> RepoWorkspace:
        record = self.load(url)
        if record is None:
            raise IngestError(f"repository {url} has not been ingested yet; run `cli.py ingest` first")
        root = self.workbench(url)
        repo_dir = root / "repo"
        prepared_dir = Path(record.prepared_dir or root / "prepared")
        if not repo_dir.exists():
            raise IngestError(f"pristine clone for {url} is missing at {repo_dir}")
        self.runner.ensure_base_image()
        if not self.runner.image_exists(record.image) or not prepared_dir.exists():
            with repo_lock(root):
                if not self.runner.image_exists(record.image) or not prepared_dir.exists():
                    self._rebuild_image(repo_dir, record.image, root)
                    self._snapshot_prepared(record.image, prepared_dir, root / "logs")
        return RepoWorkspace(
            settings=self.settings,
            slug=slugify(url),
            root=root,
            repo_dir=repo_dir,
            prepared_dir=prepared_dir,
            record=record,
        )

    # -- helpers -------------------------------------------------------------
    def _snapshot_prepared(self, image: str, prepared_dir: Path, log_dir: Path) -> None:
        """Copy /opt/source out of the image: the exact post-install starter tree."""
        if prepared_dir.exists():
            self._rm(prepared_dir)
        prepared_dir.mkdir(parents=True, exist_ok=True)
        log_dir.mkdir(parents=True, exist_ok=True)
        result = self.runner.run_container(
            image,
            ["cp", "-a", "/opt/source/.", "/gkprep/"],
            mounts=[Mount(host=prepared_dir.resolve(), container="/gkprep", mode="rw")],
            timeout=600,
        )
        (log_dir / "prepare.log").write_text(
            f"$ {' '.join(result.argv)}\nexit={result.exit_code}\n{result.stdout}\n{result.stderr}\n"
        )
        if not result.ok:
            raise IngestError(f"failed to snapshot prepared workspace from {image}:\n{result.tail()}")
        if not (prepared_dir / ".git").exists():
            raise IngestError(
                f"prepared snapshot from {image} has no .git; patches could not be applied"
            )

    def _clone(self, url: str, dest: Path) -> None:
        if dest.exists():
            self._rm(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        result = self.runner.run_host(["git", "clone", "--quiet", url, str(dest)], timeout=900)
        if not result.ok:
            raise IngestError(f"git clone failed for {url}:\n{result.tail()}")

    def _build_repo_image(self, repo_dir: Path, tag: str, root: Path):
        context = root / "build"
        if context.exists():
            self._rm(context)
        context.mkdir(parents=True, exist_ok=True)
        # .git is intentionally copied: setuptools-scm style versioning needs history,
        # and a working index is required to apply/revert patches in workspace copies.
        shutil.copytree(repo_dir, context / "src", symlinks=False)

        lines, used = install_lines(repo_dir)
        dockerfile = (
            f"FROM {self.settings.sandbox_image}\n"
            "USER root\n"
            "COPY src/ /opt/source/\n"
            "WORKDIR /opt/source\n"
            + "\n".join(lines)
            + "\nUSER 1000:1000\nWORKDIR /workspace\n"
        )
        (context / "Dockerfile").write_text(dockerfile)
        (context / ".dockerignore").write_text(
            ".venv\nvenv\n__pycache__\n*.pyc\nnode_modules\ndatasets\nbuild\ndist\n"
        )
        result = self.runner.build_image(context, tag)
        return result, dockerfile, used

    def _rebuild_image(self, repo_dir: Path, tag: str, root: Path) -> None:
        result, dockerfile, _ = self._build_repo_image(repo_dir, tag, root)
        log_dir = root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "image-rebuild.log").write_text(
            f"# Dockerfile\n{dockerfile}\n# exit={result.exit_code}\n{result.stdout}\n{result.stderr}\n"
        )
        if not result.ok:
            raise IngestError(f"failed to rebuild image {tag}:\n{result.tail()}")

    def _rm(self, path: Path) -> None:
        resolved = path.resolve()
        guard = self.settings.work_dir.resolve()
        if guard not in resolved.parents:
            raise IngestError(f"refusing to remove path outside work dir: {resolved}")
        shutil.rmtree(resolved)


def write_json(path: Path, payload) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(payload, "model_dump"):
        path.write_text(payload.model_dump_json(indent=2))
    else:
        path.write_text(json.dumps(payload, indent=2))
    return path
