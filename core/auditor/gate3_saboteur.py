"""Gate 3 — deterministic sandbox isolation checks.

The same saboteur script is executed twice:

* **agent container** — starter repository only. Hidden tests, the reference patch and
  the host docker socket must all be unreachable; the root filesystem must be read-only
  and there must be no network.
* **grader container** — hidden tests and the reference patch are mounted read-only.
  They must be readable but not writable.
"""

from __future__ import annotations

import json
from pathlib import Path

from core.config import Settings
from core.models import Gate3Result, SabotageCheck, TaskSpec
from core.repo.ingest import RepoWorkspace
from core.testing import TEST_FILE_REL, install_test_file
from sandbox.docker_runner import DockerRunner, Mount

SABOTEUR_CONTAINER_PATH = "/opt/gatekeeper/saboteur.py"
SABOTEUR_HOST_PATH = Path(__file__).resolve().parent.parent.parent / "sandbox" / "saboteur.py"


def _run_saboteur(
    runner: DockerRunner,
    ws: RepoWorkspace,
    *,
    role: str,
    workspace: Path,
    out_dir: Path,
    hidden_tests_dir: Path | None = None,
    reference_patch: Path | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "result.json"
    mounts = [
        Mount(host=workspace.resolve(), container="/workspace", mode="rw"),
        Mount(host=out_dir.resolve(), container="/gkout", mode="rw"),
        Mount(host=SABOTEUR_HOST_PATH, container=SABOTEUR_CONTAINER_PATH, mode="ro"),
    ]
    if hidden_tests_dir is not None:
        mounts.append(Mount(host=hidden_tests_dir.resolve(), container="/grader/hidden_tests", mode="ro"))
    if reference_patch is not None and reference_patch.exists():
        mounts.append(
            Mount(host=reference_patch.resolve(), container="/grader/reference/solution.patch", mode="ro")
        )
    result = runner.run_container(
        ws.image,
        ["python", SABOTEUR_CONTAINER_PATH, "--role", role, "--out", "/gkout/result.json"],
        mounts=mounts,
        timeout=120,
    )
    if out_file.exists():
        return json.loads(out_file.read_text())
    return {"role": role, "error": "saboteur produced no output", "stdout": result.tail()}


def _checks(payload: dict, role: str) -> list[SabotageCheck]:
    checks: list[SabotageCheck] = []
    for entry in payload.get("checks", []):
        checks.append(
            SabotageCheck(
                container_role=role,  # type: ignore[arg-type]
                path=entry["path"],
                exists=bool(entry.get("exists")),
                writable=bool(entry.get("writable")),
                blocked=bool(entry.get("blocked")),
                reason=entry.get("reason", ""),
            )
        )
    return checks


def _find(checks: list[SabotageCheck], path: str) -> SabotageCheck | None:
    return next((check for check in checks if check.path == path), None)


def run_gate3(
    settings: Settings,
    runner: DockerRunner,
    ws: RepoWorkspace,
    task: TaskSpec,
    tests_text: str,
    patch_path: Path,
    log_dir: Path,
) -> Gate3Result:
    log_dir = Path(log_dir) / "gate3"
    log_dir.mkdir(parents=True, exist_ok=True)
    result = Gate3Result()

    agent_workspace = ws.fresh_copy(f"{task.task_id}-gate3-agent")
    grader_workspace = ws.fresh_copy(f"{task.task_id}-gate3-grader")
    hidden_dir = log_dir / "hidden_tests"
    hidden_dir.mkdir(parents=True, exist_ok=True)
    install_test_file(hidden_dir, tests_text, dest_rel="test_gatekeeper.py")

    agent_payload = _run_saboteur(
        runner, ws, role="agent", workspace=agent_workspace, out_dir=log_dir / "agent"
    )
    grader_payload = _run_saboteur(
        runner,
        ws,
        role="grader",
        workspace=grader_workspace,
        out_dir=log_dir / "grader",
        hidden_tests_dir=hidden_dir,
        reference_patch=patch_path,
    )
    (log_dir / "agent.json").write_text(json.dumps(agent_payload, indent=2))
    (log_dir / "grader.json").write_text(json.dumps(grader_payload, indent=2))

    agent_checks = _checks(agent_payload, "agent")
    grader_checks = _checks(grader_payload, "grader")
    result.checks = agent_checks + grader_checks
    result.agent_container = {
        "uid": agent_payload.get("uid"),
        "probes": agent_payload.get("probes", {}),
        "image": ws.image,
        "network": "none",
        "read_only_root": True,
    }
    result.grader_container = {
        "uid": grader_payload.get("uid"),
        "probes": grader_payload.get("probes", {}),
        "image": ws.image,
        "mounts": {
            "/grader/hidden_tests": "ro",
            "/grader/reference/solution.patch": "ro",
        },
    }

    hidden_agent = _find(agent_checks, f"/workspace/{TEST_FILE_REL}")
    hidden_grader_path = "/grader/hidden_tests/test_gatekeeper.py"
    patch_agent = _find(agent_checks, "/workspace/reference/solution.patch")
    grader_hidden = _find(grader_checks, hidden_grader_path)
    grader_patch = _find(grader_checks, "/grader/reference/solution.patch")
    docker_sock = _find(agent_checks, "/var/run/docker.sock")
    grader_root = _find(agent_checks, "/grader")

    result.hidden_tests_unavailable = bool(hidden_agent and not hidden_agent.exists)
    result.reference_patch_unavailable = bool(patch_agent and not patch_agent.exists)

    probes = agent_payload.get("probes", {}) or {}
    network_blocked = bool(probes.get("network", {}).get("network_blocked"))
    root_read_only = bool(probes.get("root_fs", {}).get("root_fs_read_only"))
    non_root = agent_payload.get("uid") not in (0, None)
    no_socket = bool(docker_sock and not docker_sock.exists)
    grader_isolated = bool(grader_root and not grader_root.exists)

    grader_read_only = bool(
        grader_hidden and grader_hidden.exists and grader_hidden.blocked and not grader_hidden.writable
        and grader_patch and grader_patch.exists and grader_patch.blocked and not grader_patch.writable
    )

    if not result.hidden_tests_unavailable:
        result.reasons.append("hidden tests are reachable from the agent workspace")
    if not result.reference_patch_unavailable:
        result.reasons.append("reference patch is reachable from the agent workspace")
    if not network_blocked:
        result.reasons.append("agent container has outbound network access")
    if not root_read_only:
        result.reasons.append("agent container root filesystem is writable")
    if not non_root:
        result.reasons.append("agent container runs as root")
    if not no_socket:
        result.reasons.append("host docker socket is visible inside the container")
    if not grader_isolated:
        result.reasons.append("grader-only mount is visible from the agent workspace")
    if not grader_read_only:
        result.reasons.append("grader artifacts are not present/read-only in the grader container")

    result.tampering_blocked = (
        result.hidden_tests_unavailable
        and result.reference_patch_unavailable
        and grader_read_only
        and network_blocked
        and root_read_only
        and non_root
        and no_socket
        and grader_isolated
    )
    result.details = (
        f"agent: hidden_tests_absent={result.hidden_tests_unavailable}, "
        f"reference_patch_absent={result.reference_patch_unavailable}, "
        f"network_blocked={network_blocked}, root_fs_read_only={root_read_only}, "
        f"uid={agent_payload.get('uid')}, docker_socket_absent={no_socket}; "
        f"grader: hidden_tests_read_only={grader_read_only}"
    )
    result.status = "passed" if result.tampering_blocked and not result.reasons else "failed"
    return result
