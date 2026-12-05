"""Tool-using coding agent protocol for the specificity evaluator.

Unlike the single-shot protocol (which asks for complete file contents), this runs a real
loop inside the sandbox: the model proposes one shell command per turn, the command runs in
the agent container, and its output is fed back. The model can inspect files, run the
repository's own tests and edit code — but it cannot reach the hidden tests or the reference
patch, because those are never mounted in the agent container.

The container is hardened exactly like the one Gate 3 validates: no network, read-only root
filesystem, non-root uid, no capabilities. ``/workspace`` is the only writable mount.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from core.diff import workspace_diff
from core.llm import LLMRouter
from core.models import TaskSpec
from sandbox.docker_runner import DockerRunner, Mount

AGENT_SYSTEM = (
    "You are an AI coding agent working on a real Python repository inside a sandboxed "
    "container. You solve the task by inspecting the code and editing files in place. You "
    "cannot see the hidden acceptance tests; implement the written specification faithfully."
)

MAX_OUTPUT_CHARS = 1500
MAX_STEPS = 16
COMMAND_TIMEOUT = 60

PROMPT_TEMPLATE = """\
=== TASK (specificity tier: {tier}) ===
{spec}

=== ENVIRONMENT ===
You are in /workspace: a git checkout of the repository. The package is importable with
`python -c "import ..."` after `pip install -e .` was already run at image build time; run
tests with `python -m pytest`.
Constraints: no network, root filesystem is read-only, only /workspace is writable.
Repository files:
{tree}

=== YOUR LOOP ===
Reply with exactly ONE JSON object, either:
  {{"tool": "bash", "command": "<shell command>"}}
  {{"tool": "finish", "notes": "<short summary>"}}
The command runs inside the container and you will see its output before your next turn.
You have at most {remaining} action(s) left.

Tools:
- bash: any shell command in the container (use it to read code: `cat`, `grep`, `sed -n`).
- write_file: replace a file with complete content (path is repository-relative, content is
  the full file). This is the safest way to edit code.
Target files for this task: {targets}. Read them first. Do not run the entire test suite
(this repository has benchmark tests); run a specific test file or `python -c` instead.
Work efficiently: after at most 4 inspection actions you must start editing the target file.
Do not modify tests, do not add dependencies. Finish once the implementation is complete.

=== TRANSCRIPT SO FAR ===
{transcript}
"""


class AgentStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: Literal["bash", "write_file", "finish"]
    command: str = ""
    path: str = ""
    content: str = ""
    notes: str = ""


@dataclass
class AgentRun:
    patch: str = ""
    steps: int = 0
    usage: dict[str, int] = field(default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0})
    transcript: list[dict] = field(default_factory=list)
    error: str = ""
    finished: bool = False


def _render_transcript(transcript: list[dict]) -> str:
    if not transcript:
        return "(nothing yet)"
    lines: list[str] = []
    for entry in transcript[-8:]:
        lines.append(f"$ {entry['command']}")
        lines.append(f"[exit {entry['exit_code']}]")
        output = entry.get("output", "").strip()
        lines.append(output[-MAX_OUTPUT_CHARS:] if output else "(no output)")
        lines.append("")
    return "\n".join(lines)


def run_agent(
    client: LLMRouter,
    runner: DockerRunner,
    image: str,
    workspace: Path,
    task: TaskSpec,
    tier: str,
    log_dir: Path,
    *,
    max_steps: int = MAX_STEPS,
    command_timeout: int = COMMAND_TIMEOUT,
    tree: str = "",
    package_roots: list[str] | None = None,
) -> AgentRun:
    """Run one agent session against ``workspace`` and return the resulting patch."""
    from core.generator.context import repository_tree

    run = AgentRun()
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "transcript.json").write_text("[]")

    # The editable install in the image points at /opt/source; the workspace copy must win so
    # the agent's own test runs observe its edits.
    pythonpath = ":".join(["/workspace", *[f"/workspace/{root}" for root in (package_roots or [])]])
    container, started = runner.start_container(
        image,
        mounts=[Mount(host=Path(workspace).resolve(), container="/workspace", mode="rw")],
        env={"PYTHONPATH": pythonpath},
    )
    if not started.ok:
        run.error = f"could not start agent container: {started.tail()}"
        return run

    try:
        for step in range(1, max_steps + 1):
            prompt = PROMPT_TEMPLATE.format(
                tier=tier,
                spec=getattr(task.specifications, tier),
                tree=(tree or repository_tree(workspace, limit=70)),
                remaining=max_steps - step + 1,
                transcript=_render_transcript(run.transcript),
                targets=", ".join(task.target_files),
            )
            action = None
            llm = None
            last_exc: Exception | None = None
            for attempt in (1, 2):
                try:
                    action, llm = client.complete_json(
                        prompt, AgentStep, system=AGENT_SYSTEM, temperature=0.0,
                        max_tokens=1024, repair_attempts=1,
                    )
                    break
                except Exception as exc:  # noqa: BLE001 - provider hiccups are retried, then recorded
                    last_exc = exc
                    if attempt == 1:
                        time.sleep(4)
            if action is None or llm is None:
                run.error = f"model call failed at step {step}: {last_exc}"
                break

            run.steps = step
            for key, value in llm.usage.items():
                run.usage[key] = run.usage.get(key, 0) + value

            if action.tool == "finish":
                run.finished = True
                run.transcript.append(
                    {"step": step, "command": "(finish)", "exit_code": 0, "output": action.notes}
                )
                break

            if action.tool == "write_file":
                rel = (action.path or "").strip().lstrip("/")
                if rel.startswith("workspace/"):
                    rel = rel[len("workspace/"):]
                if not rel or ".." in rel.split("/"):
                    run.transcript.append(
                        {"step": step, "command": f"write_file {action.path!r}", "exit_code": 2,
                         "output": "path must be repository-relative (e.g. src/pkg/module.py)"}
                    )
                    continue
                payload = action.content
                if not payload.strip():
                    run.transcript.append(
                        {"step": step, "command": f"write_file {rel}", "exit_code": 2,
                         "output": "content was empty; provide the complete file"}
                    )
                    continue
                container_path = f"/workspace/{rel}"
                result = runner.exec_in(
                    container,
                    f"mkdir -p \"$(dirname '{container_path}')\" && cat > '{container_path}'",
                    timeout=60,
                    stdin=payload,
                )
                check = runner.exec_in(
                    container, f"python -m py_compile '{container_path}'", timeout=60
                )
                output = result.tail(600) or f"wrote {len(payload)} bytes to {rel}"
                if check.exit_code != 0:
                    output += "\nSYNTAX ERROR — fix the file before finishing:\n" + check.tail(800)
                run.transcript.append(
                    {
                        "step": step,
                        "command": f"write_file {rel} ({len(payload)} bytes)",
                        "exit_code": check.exit_code or result.exit_code,
                        "output": output,
                    }
                )
                (log_dir / "transcript.json").write_text(json.dumps(run.transcript, indent=2))
                continue

            command = (action.command or "").strip()
            if not command:
                run.transcript.append(
                    {"step": step, "command": "(empty)", "exit_code": 2,
                     "output": "no command supplied; reply with a bash command or finish"}
                )
                continue
            result = runner.exec_in(container, command, timeout=command_timeout)
            run.transcript.append(
                {
                    "step": step,
                    "command": command[:500],
                    "exit_code": result.exit_code,
                    "output": result.tail(4000),
                }
            )
            (log_dir / "transcript.json").write_text(json.dumps(run.transcript, indent=2))
    finally:
        runner.stop_container(container)

    try:
        run.patch = workspace_diff(Path(workspace))
    except Exception as exc:  # noqa: BLE001
        run.error = f"could not export candidate patch: {exc}"
    (log_dir / "transcript.json").write_text(json.dumps(run.transcript, indent=2))
    if not run.patch.strip() and not run.error:
        run.error = "agent produced no repository changes"
    return run
