"""Reference solution generation.

The reference generator receives the starter repository and the task specification and
returns complete replacement file contents. Generation is done **one file at a time** so a
single large response cannot truncate a multi-file change; each file is then reviewed
against the acceptance criteria and the combined result is turned into a unified diff.

Before the patch is accepted as an artifact it must apply cleanly to a scratch clone and
every changed file must parse.
"""

from __future__ import annotations

import ast
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from core.generator.base import GenerationError, GenResult, generate_structured
from core.generator.schemas import ReferenceDraft
from core.llm import LLMClient
from core.models import TaskSpec
from core.patch import PatchError, apply_patch, build_patch, changed_files, validate_patch
from core.repo.ingest import RepoWorkspace, fresh_copy

SYSTEM = (
    "You are a senior Python engineer implementing a specified change in a real repository. "
    "You return complete file contents, not diffs, and you preserve all existing behaviour "
    "that the specification does not ask you to change."
)

FILE_PROMPT = """\
Implement the following task by rewriting ONE file of the repository.

=== TASK ===
{title}

=== STRICT SPECIFICATION (the acceptance contract) ===
{spec}

=== ACCEPTANCE CRITERIA THE HIDDEN TESTS WILL CHECK ===
{criteria}

=== FILE YOU MUST RETURN: {path} ===
```python
{content}
```

=== OTHER FILES INVOLVED IN THE TASK (context only; do not return them) ===
{others}

=== CONSTRAINTS ===
- Return the COMPLETE new content of `{path}` (not a diff), preserving unrelated code.
- Do not add third-party dependencies, network access, or new test files.
- Keep imports valid and the module free of syntax errors.
- Implement every acceptance criterion that this file participates in.
- Write production-quality code. No comments that narrate your reasoning, restate the
  specification, or contain meta-commentary ("wait", "let me", "note that we").
{focus_line}
Return JSON with keys: files (a list with exactly one object: {{"path": "{path}",
"content": <complete file content>}}), notes (short implementation summary).
"""

REVIEW_PROMPT = """\
You previously produced the implementation of `{path}` shown below. Re-read the strict
specification and verify the file criterion by criterion, then return the corrected COMPLETE
file content.

=== TASK ===
{title}

=== STRICT SPECIFICATION ===
{spec}

=== ACCEPTANCE CRITERIA ===
{criteria}

=== CURRENT CONTENT OF {path} ===
```python
{content}
```

Fix every gap (missing case, wrong boundary, missing error, wrong return type). If nothing
needs fixing, return the same content unchanged.

Return JSON with keys: files (a list with exactly one object for `{path}`), notes (what you
corrected, or "no change needed").
"""


@dataclass
class ReferenceResult:
    patch: str
    model: str
    provider: str
    usage: dict
    attempts: int
    prompt: str
    notes: str = ""
    files: dict[str, str] = field(default_factory=dict)


def _ask_for_file(
    client: LLMClient,
    prompt: str,
    path: str,
    seed: int | None,
) -> GenResult[ReferenceDraft]:
    def validate(draft: ReferenceDraft) -> None:
        if len(draft.files) != 1:
            raise ValueError(f"return exactly one file ({path}); received {len(draft.files)}")
        edit = draft.files[0]
        if edit.path.strip() != path:
            raise ValueError(f"returned path {edit.path!r} instead of {path!r}")
        try:
            ast.parse(edit.content)
        except SyntaxError as exc:
            raise ValueError(f"file {edit.path} does not parse: {exc.msg} at line {exc.lineno}") from exc

    return generate_structured(
        client,
        prompt,
        ReferenceDraft,
        validate=validate,
        system=SYSTEM,
        seed=seed,
        temperature=0.15,
        max_tokens=32768,
        attempts=2,
    )


def generate_reference(
    client: LLMClient,
    workspace: RepoWorkspace,
    task: TaskSpec,
    *,
    work_dir,
    seed: int | None = None,
    acceptance_criteria: list[str] | None = None,
) -> ReferenceResult:
    root = workspace.prepared_dir
    targets = task.target_files
    criteria = [c for c in (acceptance_criteria or []) if c.strip()]
    criteria_block = "\n".join(f"- {c}" for c in criteria) or "- (none listed)"

    changes: dict[str, str] = {}
    notes: list[str] = []
    usage: dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0}
    attempts = 0
    last_prompt = ""

    for path in targets:
        file_path = root / path
        if not file_path.exists():
            raise GenerationError(f"target file does not exist in the starter repository: {path}")
        content = file_path.read_text(encoding="utf-8", errors="replace")
        others = [other for other in targets if other != path]
        focus_line = ""
        if others:
            focus_line = (
                "- This file must interoperate with the other target files, which are being "
                "rewritten separately: " + ", ".join(others) + "\n"
            )
        prompt = FILE_PROMPT.format(
            title=task.title,
            spec=task.specifications.tier3,
            criteria=criteria_block,
            path=path,
            content=content,
            others=", ".join(others) or "(none)",
            focus_line=focus_line,
        )
        result = _ask_for_file(client, prompt, path, seed)
        new_content = result.value.files[0].content
        notes.append(f"{path}: {result.value.notes}"[:400])
        attempts += result.attempts
        for key, value in result.llm.usage.items():
            usage[key] = usage.get(key, 0) + value
        last_prompt = prompt

        if criteria:
            review_prompt = REVIEW_PROMPT.format(
                title=task.title,
                spec=task.specifications.tier3,
                criteria=criteria_block,
                path=path,
                content=new_content,
            )
            reviewed = _ask_for_file(client, review_prompt, path, seed)
            new_content = reviewed.value.files[0].content
            notes.append(f"{path} review: {reviewed.value.notes}"[:400])
            attempts += reviewed.attempts
            for key, value in reviewed.llm.usage.items():
                usage[key] = usage.get(key, 0) + value
            last_prompt = review_prompt

        changes[path] = new_content

    try:
        patch = build_patch(root, changes, work_dir)
    except PatchError as exc:
        raise GenerationError(f"could not build a patch from the reference implementation: {exc}") from exc

    problems = validate_patch(patch, allowed_files=targets)
    if problems:
        raise GenerationError("reference patch rejected: " + "; ".join(problems))

    scratch = fresh_copy(root, Path(work_dir) / "patch-verify")
    try:
        try:
            apply_patch(scratch, patch)
        except PatchError as exc:
            raise GenerationError(f"reference patch does not apply: {exc}") from exc
        for path in changed_files(patch):
            try:
                ast.parse((scratch / path).read_text(encoding="utf-8", errors="replace"))
            except SyntaxError as exc:
                raise GenerationError(f"patched file {path} does not parse: {exc}") from exc
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    return ReferenceResult(
        patch=patch,
        model=client.model,
        provider=client.provider,
        usage=usage,
        attempts=attempts,
        prompt=last_prompt,
        notes=" | ".join(notes),
        files=changes,
    )
