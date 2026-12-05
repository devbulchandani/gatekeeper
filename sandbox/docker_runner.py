"""Hardened Docker execution for repository code.

Every command that touches repository code goes through this module. Containers are
created with:

* ``--network none``            no egress from untrusted code
* ``--read-only`` root fs       only explicitly mounted paths are writable
* ``--cap-drop ALL``            no capabilities
* ``--security-opt no-new-privileges``
* non-root ``--user``, CPU/memory/PID limits, wall-clock timeout

All executions return a :class:`CommandResult` carrying exit code, stdout, stderr and
timing; nothing is inferred from silence.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Literal

from core.config import Settings
from core.models import TestExecution


class DockerUnavailable(RuntimeError):
    """Raised when Docker cannot be reached — the pipeline must fail, not fake evidence."""


@dataclass(frozen=True)
class Mount:
    host: Path
    container: str
    mode: Literal["rw", "ro"] = "rw"


@dataclass
class CommandResult:
    argv: list[str]
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    duration_s: float = 0.0
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out

    def tail(self, limit: int = 4000) -> str:
        blob = (self.stdout + ("\n" + self.stderr if self.stderr else "")).strip()
        return blob[-limit:]


@dataclass
class TestRun:
    """A pytest execution plus the machine-readable report it produced."""

    execution: TestExecution
    failed_tests: list[str] = field(default_factory=list)
    report: dict = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.execution.passed


class DockerRunner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # -- host processes ------------------------------------------------------
    def run_host(
        self,
        argv: list[str],
        *,
        timeout: float,
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
        input_text: str | None = None,
    ) -> CommandResult:
        started = time.monotonic()
        try:
            proc = subprocess.run(
                argv,
                cwd=str(cwd) if cwd else None,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                input=input_text,
            )
            return CommandResult(
                argv=argv,
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                duration_s=round(time.monotonic() - started, 3),
            )
        except subprocess.TimeoutExpired as exc:
            return CommandResult(
                argv=argv,
                exit_code=124,
                stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
                stderr=f"timeout after {timeout}s",
                duration_s=round(time.monotonic() - started, 3),
                timed_out=True,
            )

    # -- docker --------------------------------------------------------------
    def docker(self, *args: str, timeout: float = 300, build: bool = False) -> CommandResult:
        if shutil.which("docker") is None:
            raise DockerUnavailable("docker executable not found on PATH")
        env = None
        if build:
            # The legacy builder keeps all build state inside the daemon; buildx
            # insists on writing activity files to the user's ~/.docker directory,
            # which is outside this project's sandbox.
            import os

            env = {**os.environ, "DOCKER_BUILDKIT": "0", "COMPOSE_DOCKER_CLI_BUILD": "0"}
        return self.run_host(["docker", *args], timeout=timeout, env=env)

    def require_available(self) -> None:
        result = self.docker("info", "--format", "{{.ServerVersion}}", timeout=60)
        if not result.ok:
            raise DockerUnavailable(
                "Docker daemon is not reachable; Gatekeeper refuses to continue "
                f"without real sandbox execution.\n{result.tail()}"
            )

    def image_exists(self, tag: str) -> bool:
        return self.docker("image", "inspect", tag, timeout=60).ok

    def ensure_base_image(self, force: bool = False) -> CommandResult:
        self.require_available()
        tag = self.settings.sandbox_image
        if not force and self.image_exists(tag):
            return CommandResult(argv=["docker", "image", "inspect", tag], exit_code=0,
                                 stdout=f"image {tag} already present")
        dockerfile = Path(__file__).resolve().parent / "Dockerfile.base"
        if not dockerfile.exists():
            raise FileNotFoundError(f"missing sandbox Dockerfile: {dockerfile}")
        result = self.docker(
            "build",
            "--tag",
            tag,
            "--file",
            str(dockerfile),
            str(dockerfile.parent),
            timeout=self.settings.build_timeout,
            build=True,
        )
        if not result.ok:
            raise DockerUnavailable(f"failed to build base image {tag}:\n{result.tail()}")
        return result

    def build_image(self, context_dir: Path, tag: str, timeout: float | None = None) -> CommandResult:
        return self.docker(
            "build",
            "--tag",
            tag,
            "--file",
            str(context_dir / "Dockerfile"),
            str(context_dir),
            timeout=timeout or self.settings.build_timeout,
            build=True,
        )

    def run_container(
        self,
        image: str,
        command: list[str],
        *,
        mounts: Iterable[Mount] = (),
        env: dict[str, str] | None = None,
        timeout: float | None = None,
        network: str = "none",
        workdir: str = "/workspace",
        read_only_root: bool = True,
    ) -> CommandResult:
        """Run ``command`` in a fresh, hardened container."""
        name = f"gk-{uuid.uuid4().hex[:12]}"
        argv: list[str] = [
            "docker",
            "run",
            "--rm",
            "--name",
            name,
            "--init",
            "--network",
            network,
            "--cpus",
            self.settings.sandbox_cpus,
            "--memory",
            self.settings.sandbox_memory,
            "--memory-swap",
            self.settings.sandbox_memory,
            "--pids-limit",
            "256",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "1000:1000",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
            "-e",
            "PYTHONUNBUFFERED=1",
            "-e",
            "PYTHONPYCACHEPREFIX=/tmp/pycache",
            "-e",
            "HOME=/tmp",
            "-w",
            workdir,
        ]
        if read_only_root:
            argv += ["--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m"]
        for key, value in (env or {}).items():
            argv += ["-e", f"{key}={value}"]
        for mount in mounts:
            argv += ["-v", f"{mount.host}:{mount.container}:{mount.mode}"]
        argv += [image, *command]

        result = self.run_host(argv, timeout=timeout or self.settings.sandbox_timeout)
        if result.timed_out:
            # The container was started with --rm; force-kill anything still alive.
            self.docker("rm", "-f", name, timeout=60)
            result.stderr += f"\n[gatekeeper] container {name} killed after timeout"
        return result


    # -- long-lived agent containers ----------------------------------------
    def start_container(
        self,
        image: str,
        *,
        mounts: Iterable[Mount] = (),
        name: str | None = None,
        workdir: str = "/workspace",
        timeout: float = 120,
        env: dict[str, str] | None = None,
    ) -> tuple[str, CommandResult]:
        """Start a hardened container that stays alive for ``docker exec`` tool calls."""
        name = name or f"gk-agent-{uuid.uuid4().hex[:10]}"
        argv: list[str] = [
            "docker",
            "run",
            "-d",
            "--name",
            name,
            "--network",
            "none",
            "--cpus",
            self.settings.sandbox_cpus,
            "--memory",
            self.settings.sandbox_memory,
            "--memory-swap",
            self.settings.sandbox_memory,
            "--pids-limit",
            "256",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "1000:1000",
            "-e",
            "PYTHONDONTWRITEBYTECODE=1",
            "-e",
            "PYTHONUNBUFFERED=1",
            "-e",
            "PYTHONPYCACHEPREFIX=/tmp/pycache",
            "-e",
            "HOME=/tmp",
            "-w",
            workdir,
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=128m",
        ]
        for key, value in (env or {}).items():
            argv += ["-e", f"{key}={value}"]
        for mount in mounts:
            argv += ["-v", f"{mount.host}:{mount.container}:{mount.mode}"]
        argv += [image, "sleep", "infinity"]
        result = self.run_host(argv, timeout=timeout)
        return name, result

    def exec_in(
        self,
        container: str,
        command: str | list[str],
        *,
        timeout: float = 60,
        workdir: str = "/workspace",
        stdin: str | None = None,
    ) -> CommandResult:
        """Run a shell command inside a running container (the agent's tool call)."""
        argv = ["docker", "exec", "-w", workdir, container, "sh", "-lc", command] if isinstance(command, str) else [
            "docker",
            "exec",
            "-w",
            workdir,
            container,
            *command,
        ]
        if stdin is not None:
            argv.insert(2, "-i")
        result = self.run_host(argv, timeout=timeout, input_text=stdin)
        if result.timed_out:
            # Kill the command, not the container: the session continues.
            self.run_host(["docker", "exec", container, "pkill", "-f", "gk-timeout"], timeout=10)
        return result

    def stop_container(self, container: str, timeout: float = 60) -> None:
        self.docker("rm", "-f", container, timeout=timeout)

    # -- pytest --------------------------------------------------------------
    def run_pytest(
        self,
        workspace: Path,
        *,
        image: str,
        label: str,
        suite: str,
        log_dir: Path,
        marker: str = "",
        timeout: float | None = None,
        extra_mounts: Iterable[Mount] = (),
        extra_args: Iterable[str] = (),
        pythonpath: Iterable[str] = (),
        test_paths: Iterable[str] = (),
        extra_env: dict[str, str] | None = None,
    ) -> TestRun:
        """Execute pytest inside the sandbox and parse the JSON report."""
        # Report scratch space lives in the work dir, not in the task bundle: bundle logs must only
        # contain final evidence, and a running audit must not race with tooling that scans datasets/.
        tmp_root = self.settings.work_dir / "tmp"
        tmp_root.mkdir(parents=True, exist_ok=True)
        out_dir = Path(tempfile.mkdtemp(prefix="gk-out-", dir=tmp_root))
        report_path = out_dir / "report.json"
        log_dir.mkdir(parents=True, exist_ok=True)

        command: list[str] = [
            "python",
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "--json-report",
            f"--json-report-file=/gkout/report.json",
            "-q",
            "--no-header",
        ]
        if marker:
            command += ["-m", marker]
        command += list(extra_args)
        command += list(test_paths)

        pp = ":".join(dict.fromkeys([p for p in pythonpath if p]))
        env: dict[str, str] = {"PYTHONPATH": pp} if pp else {}
        env.update(extra_env or {})
        mounts = [Mount(host=Path(workspace).resolve(), container="/workspace", mode="rw"),
                  Mount(host=out_dir.resolve(), container="/gkout", mode="rw"),
                  *extra_mounts]

        result = self.run_container(
            image,
            command,
            mounts=mounts,
            env=env,
            timeout=timeout or self.settings.sandbox_timeout,
        )

        report: dict = {}
        if report_path.exists():
            try:
                report = json.loads(report_path.read_text())
            except json.JSONDecodeError:
                report = {}
        totals = self._totals(report)
        failed_tests = self._failed_tests(report)

        log_file = Path(log_dir) / f"{label}.log"
        log_file.write_text(
            f"$ {' '.join(result.argv)}\n"
            f"exit={result.exit_code} timed_out={result.timed_out} duration={result.duration_s}s\n"
            f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}\n"
        )

        passed = result.exit_code == 0 and totals.get("failed", 0) == 0 and totals.get("error", 0) == 0
        execution = TestExecution(
            label=label,
            suite=suite,
            command=result.argv,
            exit_code=result.exit_code,
            passed=passed,
            timed_out=result.timed_out,
            totals=totals,
            duration_s=result.duration_s,
            stdout_tail=result.stdout[-4000:],
            stderr_tail=result.stderr[-4000:],
            log_file=str(log_file),
            marker_filter=marker,
            image=image,
            failed_tests=failed_tests,
        )
        shutil.rmtree(out_dir, ignore_errors=True)
        return TestRun(execution=execution, failed_tests=failed_tests, report=report)

    @staticmethod
    def _totals(report: dict) -> dict[str, int]:
        totals = report.get("summary", {}) or {}
        keys = ("passed", "failed", "error", "skipped", "xfailed", "xpassed", "collected", "warnings")
        return {k: int(totals.get(k, 0) or 0) for k in keys if totals.get(k)}

    @staticmethod
    def _failed_tests(report: dict) -> list[str]:
        names: list[str] = []
        for test in report.get("tests", []) or []:
            outcome = test.get("outcome")
            if outcome in {"failed", "error"}:
                names.append(str(test.get("nodeid", "?")))
        return names
