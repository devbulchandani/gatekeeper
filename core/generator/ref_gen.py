"""Reference solution generation.

Two protocols, in order of preference:

1. **edit protocol** (default) — the model returns minimal, exact find/replace operations. The
   output is small, so large files cannot be corrupted by a truncated rewrite; every ``find`` must
   occur exactly once and the result must parse.
2. **whole-file protocol** (fallback) — complete replacement content for the file, used only when
   the edit protocol cannot produce a valid change.

Either way Gatekeeper builds a unified diff, verifies that it applies cleanly to a scratch clone, and
verifies that every changed file parses before the patch is accepted as an artifact.
"""

from __future__ import annotations

import ast
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from core.edit import EditError, TextEdit, apply_text_edits
from core.generator.base import GenerationError, GenResult, generate_structured
from core.generator.schemas import EditDraft, ReferenceDraft
from core.llm import LLMClient
from core.models import TaskSpec
from core.patch import PatchError, apply_patch, build_patch, changed_files, validate_patch
from core.repo.ingest import RepoWorkspace, fresh_copy

SYSTEM = (
    "You are a senior Python engineer implementing a specified change in a real repository. "
    "You make minimal, surgical changes and preserve every behaviour the specification does not "
    "ask you to change."
)

EDIT_PROMPT = """\
Implement the task below by returning MINIMAL exact text edits to one file.

=== TASK ===
{title}

=== STRICT SPECIFICATION (the acceptance contract) ===
{spec}

=== ACCEPTANCE CRITERIA ===
{criteria}

=== FILE TO EDIT: {path} ===
```python
{content}
```

=== RULES ===
- Return edits as exact find/replace pairs. `find` must be a substring that occurs EXACTLY ONCE
  in the file above — include 2-4 lines of surrounding context so it is unambiguous.
- Keep each `find` block small (under ~40 lines). Do not rewrite the whole file, do not reorder
  functions, do not reformat unrelated code, and do not change comments unless required.
- `replace` is the new text for exactly that region. Preserve indentation and line endings.
- Add imports as their own edit if needed.
- Do not add third-party dependencies, network access, or test files.
- Implement every acceptance criterion that this file participates in.
{focus_line}
Return JSON with keys: edits (list of {{"path": "{path}", "find": "...", "replace": "..."}}),
notes (short summary).
"""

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

=== CONSTRAINTS ===
- Return the COMPLETE new content of `{path}` (not a diff), preserving unrelated code.
- Do not add third-party dependencies, network access, or new test files.
- Keep imports valid and the module free of syntax errors.
- Implement every acceptance criterion that this file participates in.
- Write production-quality code. No comments that narrate your reasoning or restate the spec.
{focus_line}
Return JSON with keys: files (a list with exactly one object: {{"path": "{path}",
"content": <complete file content>}}), notes (short implementation summary).
"""

EDIT_REVIEW_PROMPT = """\
You previously produced the implementation of `{path}` shown below. Re-read the strict
specification and fix every gap criterion by criterion.

You may only return MINIMAL exact find/replace edits. Each `find` must occur EXACTLY ONCE in the
content below.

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

If nothing needs fixing, return an edit that makes a harmless documentation-only clarification.

Return JSON with keys: edits (list of {{"path": "{path}", "find": "...", "replace": "..."}}),
notes (what you corrected).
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


def _criteria_block(criteria: list[str]) -> str:
    return "\n".join(f"- {c}" for c in criteria) or "- (none listed)"


def _ask_for_edits(
    client: LLMClient,
    prompt: str,
    path: str,
    source: str,
    seed: int | None,
) -> tuple[str, GenResult[EditDraft]]:
    """Ask for exact edits and return the edited file content."""

    def validate(draft: EditDraft) -> None:
        wrong = [edit.path for edit in draft.edits if edit.path != path]
        if wrong:
            raise ValueError(f"edits must target {path}; got {wrong}")
        try:
            updated = apply_text_edits(
                source, [TextEdit(find=edit.find, replace=edit.replace) for edit in draft.edits]
            )
        except EditError as exc:
            raise ValueError(str(exc)) from exc
        try:
            ast.parse(updated)
        except SyntaxError as exc:
            raise ValueError(
                f"the edited file would not parse: {exc.msg} at line {exc.lineno}; "
                "check the edited region for balanced parentheses or missing syntax"
            ) from exc

    result = generate_structured(
        client,
        prompt,
        EditDraft,
        validate=validate,
        system=SYSTEM,
        seed=seed,
        temperature=0.1,
        max_tokens=8192,
        attempts=3,
    )
    updated = apply_text_edits(
        source, [TextEdit(find=edit.find, replace=edit.replace) for edit in result.value.edits]
    )
    return updated, result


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
            raise ValueError(
                f"file {edit.path} does not parse: {exc.msg} at line {exc.lineno}; "
                "the region around that line is corrupted — rewrite the complete file carefully"
            ) from exc

    return generate_structured(
        client,
        prompt,
        ReferenceDraft,
        validate=validate,
        system=SYSTEM,
        seed=seed,
        temperature=0.1,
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
    criteria_block = _criteria_block(criteria)

    changes: dict[str, str] = {}
    notes: list[str] = []
    usage: dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0}
    attempts = 0
    last_prompt = ""

    def _merge(result) -> None:
        nonlocal attempts
        attempts += result.attempts
        for key, value in result.llm.usage.items():
            usage[key] = usage.get(key, 0) + value

    for path in targets:
        file_path = root / path
        if not file_path.exists():
            raise GenerationError(f"target file does not exist in the starter repository: {path}")
        source = file_path.read_text(encoding="utf-8", errors="replace")
        others = [other for other in targets if other != path]
        focus_line = ""
        if others:
            focus_line = (
                "- This file must interoperate with the other target files, which are being "
                "modified separately: " + ", ".join(others) + "\n"
            )

        updated: str | None = None
        edit_error = ""
        try:
            prompt = EDIT_PROMPT.format(
                title=task.title,
                spec=task.specifications.tier3,
                criteria=criteria_block,
                path=path,
                content=source,
                focus_line=focus_line,
            )
            updated, result = _ask_for_edits(client, prompt, path, source, seed)
            _merge(result)
            notes.append(f"{path}: {result.value.notes} (edit protocol)"[:400])
            last_prompt = prompt
        except GenerationError as exc:
            edit_error = str(exc)
            notes.append(f"{path}: edit protocol failed ({exc}) — falling back to whole-file"[:500])

        if updated is None:
            prompt = FILE_PROMPT.format(
                title=task.title,
                spec=task.specifications.tier3,
                criteria=criteria_block,
                path=path,
                content=source,
                focus_line=focus_line,
            )
            try:
                result = _ask_for_file(client, prompt, path, seed)
            except GenerationError as exc:
                raise GenerationError(
                    f"{path}: edit protocol failed ({edit_error or 'no attempt'}); "
                    f"whole-file fallback failed ({exc})"
                ) from exc
            updated = result.value.files[0].content
            _merge(result)
            notes.append(f"{path}: {result.value.notes} (whole-file fallback)"[:400])
            last_prompt = prompt

        if criteria:
            try:
                review_prompt = EDIT_REVIEW_PROMPT.format(
                    title=task.title,
                    spec=task.specifications.tier3,
                    criteria=criteria_block,
                    path=path,
                    content=updated,
                )
                reviewed, review_result = _ask_for_edits(client, review_prompt, path, updated, seed)
                _merge(review_result)
                updated = reviewed
                notes.append(f"{path} review: {review_result.value.notes}"[:400])
                last_prompt = review_prompt
            except GenerationError as exc:
                notes.append(f"{path} review skipped: {exc}"[:300])

        changes[path] = updated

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
