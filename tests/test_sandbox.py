"""Sandbox tests: timeouts, hardening flags and container-level restrictions."""

from __future__ import annotations

import shutil
import sys

import pytest

from core.config import Settings
from sandbox.docker_runner import DockerRunner

HARDENED_FLAGS = ["--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                  "--user", "1000:1000", "--read-only"]


@pytest.fixture()
def settings(tmp_path) -> Settings:
    base = Settings.from_env()
    return Settings(
        **{
            **base.__dict__,
            "work_dir": tmp_path / "work",
            "cache_dir": tmp_path / "cache",
            "datasets_dir": tmp_path / "datasets",
        }
    )


def test_host_command_timeout_is_reported(settings: Settings) -> None:
    runner = DockerRunner(settings)
    result = runner.run_host(
        [sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.4
    )
    assert result.timed_out
    assert result.exit_code == 124
    assert "timeout" in result.stderr


def test_host_command_captures_output_and_exit_code(settings: Settings) -> None:
    runner = DockerRunner(settings)
    result = runner.run_host([sys.executable, "-c", "import sys; print('out'); sys.exit(3)"], timeout=30)
    assert result.exit_code == 3
    assert "out" in result.stdout
    assert not result.ok


@pytest.mark.docker
@pytest.mark.skipif(shutil.which("docker") is None, reason="docker not installed")
def test_container_is_hardened_and_root_filesystem_is_read_only(settings: Settings) -> None:
    runner = DockerRunner(settings)
    runner.require_available()
    runner.ensure_base_image()
    result = runner.run_container(
        settings.sandbox_image,
        [
            "python",
            "-c",
            "import os,socket,sys\n"
            "print('uid', os.getuid())\n"
            "try:\n"
            "    open('/opt/probe','w').write('x'); print('ROOT_WRITABLE')\n"
            "except OSError:\n"
            "    print('ROOT_READ_ONLY')\n"
            "try:\n"
            "    socket.create_connection(('1.1.1.1',53), timeout=2); print('NETWORK_OK')\n"
            "except OSError:\n"
            "    print('NETWORK_BLOCKED')\n",
        ],
        timeout=120,
    )
    assert result.exit_code == 0, result.tail()
    assert "uid 1000" in result.stdout
    assert "ROOT_READ_ONLY" in result.stdout
    assert "NETWORK_BLOCKED" in result.stdout
    for flag in HARDENED_FLAGS:
        assert flag in result.argv


@pytest.mark.docker
@pytest.mark.skipif(shutil.which("docker") is None, reason="docker not installed")
def test_container_timeout_kills_the_container(settings: Settings) -> None:
    runner = DockerRunner(settings)
    runner.require_available()
    runner.ensure_base_image()
    result = runner.run_container(
        settings.sandbox_image,
        ["python", "-c", "import time; time.sleep(120)"],
        timeout=2,
    )
    assert result.timed_out
    assert result.exit_code == 124


def test_ensure_base_image_fails_clearly_when_daemon_is_down(settings: Settings, monkeypatch) -> None:
    from sandbox.docker_runner import DockerUnavailable

    runner = DockerRunner(settings)

    def refuse() -> None:
        raise DockerUnavailable("daemon down")

    monkeypatch.setattr(runner, "require_available", refuse)
    with pytest.raises(DockerUnavailable, match="daemon down"):
        runner.ensure_base_image()
