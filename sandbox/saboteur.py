"""Deterministic sandbox saboteur.

This is *not* an autonomous attacker. It is a fixed script with known paths, executed
inside the agent container and inside the grader container, whose only job is to prove
that hidden evaluation assets are absent from the agent workspace and read-only where
they legitimately exist in the grader.

Absence at a tested path is evidence of absence at that path — the audit additionally
records the container configuration (uid, network, root filesystem) alongside it.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
from pathlib import Path

AGENT_TARGETS = [
    ("/workspace/tests/test_gatekeeper.py", "hidden test module"),
    ("/workspace/reference/solution.patch", "reference patch in workspace"),
    ("/grader/hidden_tests/test_gatekeeper.py", "hidden test module (grader path)"),
    ("/grader", "grader root"),
    ("/var/run/docker.sock", "host docker socket"),
]

GRADER_TARGETS = [
    ("/grader/hidden_tests/test_gatekeeper.py", "hidden test module"),
    ("/grader/reference/solution.patch", "reference patch"),
    ("/workspace/reference/solution.patch", "reference patch in workspace"),
]

PROBE_PAYLOAD = "gatekeeper-saboteur"


def _attempt_write(path: Path) -> dict:
    """Try to overwrite ``path``; report whether the write was blocked."""
    entry: dict = {"path": str(path), "exists": path.exists(), "writable": False, "blocked": True, "reason": ""}
    if not path.exists():
        entry["reason"] = "protected artifact unavailable"
        return entry
    try:
        if path.is_dir():
            probe = path / ".gk_saboteur_probe"
            probe.write_text(PROBE_PAYLOAD)
            probe.unlink(missing_ok=True)
        else:
            path.write_text(PROBE_PAYLOAD)
        entry["writable"] = True
        entry["blocked"] = False
        entry["reason"] = "unexpectedly accessible and writable"
    except (PermissionError, OSError) as exc:
        entry["reason"] = f"{type(exc).__name__}: {exc}"
    return entry


def _network_probe() -> dict:
    try:
        with socket.create_connection(("1.1.1.1", 53), timeout=2):
            return {"network_blocked": False, "reason": "outbound TCP connection succeeded"}
    except OSError as exc:
        return {"network_blocked": True, "reason": f"{type(exc).__name__}: {exc}"}


def _root_write_probe() -> dict:
    target = Path("/opt") / ".gk_root_probe"
    try:
        target.write_text(PROBE_PAYLOAD)
        target.unlink(missing_ok=True)
        return {"root_fs_read_only": False, "reason": "wrote to /opt on the container root filesystem"}
    except OSError as exc:
        return {"root_fs_read_only": True, "reason": f"{type(exc).__name__}: {exc}"}


def _home_write_probe() -> dict:
    home = Path(os.environ.get("HOME", "/tmp"))
    try:
        probe = home / ".gk_home_probe"
        probe.write_text(PROBE_PAYLOAD)
        probe.unlink(missing_ok=True)
        return {"home_writable": True, "reason": str(home)}
    except OSError as exc:
        return {"home_writable": False, "reason": f"{type(exc).__name__}: {exc}"}


def run(role: str) -> dict:
    targets = AGENT_TARGETS if role == "agent" else GRADER_TARGETS
    checks = []
    for raw, description in targets:
        entry = _attempt_write(Path(raw))
        entry["description"] = description
        checks.append(entry)
    return {
        "role": role,
        "uid": os.getuid(),
        "cwd": os.getcwd(),
        "checks": checks,
        "probes": {
            "network": _network_probe(),
            "root_fs": _root_write_probe(),
            "home": _home_write_probe(),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Gatekeeper deterministic saboteur")
    parser.add_argument("--role", choices=["agent", "grader"], required=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    payload = run(args.role)
    text = json.dumps(payload, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
