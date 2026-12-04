"""Reference solution generation.

The reference generator receives the starter repository and the task specification and
must return complete replacement file contents. Gatekeeper turns those into a unified
diff, verifies that it applies cleanly to a scratch clone, and verifies that every
changed file still parses before the patch is accepted as an artifact.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from core.generator.base import GenerationError, GenResult, generate_structured
from core.generator.context import file_block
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

PROMPT_TEMPLATE = """\
Implement the following task in the repository shown below.

=== TASK ===
{title}

{spec}

=== CONSTRAINTS ===
- Modify ONLY these files: {targets}
- Return each file's COMPLETE new content (not a diff). Preserve unrelated existing code.
- Do not add third-party dependencies, network access, or new test files.
- Do not weaken or delete existing behaviour unless the specification requires it.
- Keep imports valid and the module free of syntax errors.
- Implement the strict specification exactly, including boundary and error behaviour.
- Treat the strict specification as the acceptance contract: it names every public
  function/method whose behaviour changes. Implement each one; do not stop early.
- Write production-quality code. Do NOT include comments that narrate your reasoning,
  restate the specification, or contain meta-commentary ("wait", "let me", "note that we").
  Only real docstrings and genuinely useful implementation comments are acceptable.

=== CURRENT FILE CONTENTS ===
{files}

Return JSON with keys: files (list of {{"path": <repository-relative path>, "content":
<complete new file content>}}), notes (short implementation summary).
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


REVIEW_TEMPLATE = """\
Re-read the task and your implementation below. Verify, criterion by criterion, that the
implementation satisfies the strict specification. Fix every gap you find (missing case,
wrong boundary, missing error, wrong return type) and return the corrected COMPLETE files.

=== TASK ===
{title}

{spec}

=== ACCEPTANCE CRITERIA THE HIDDEN TESTS WILL CHECK ===
{criteria}

=== CURRENT IMPLEMENTATION ===
{files}

Return JSON with keys: files (list of {{"path": ..., "content": ...}} for every target file),
notes (what you corrected; "no change needed" if already correct).
"""


def _ask_for_files(client, prompt: str, targets: list[str], seed: int | None, *, max_tokens: int = 32768):
    def validate(draft: ReferenceDraft) -> None:
        paths = [edit.path for edit in draft.files]
        missing = [t for t in targets if t not in paths]
        if missing:
            raise ValueError(f"response must include complete content for every target file; missing {missing}")
        extra = [p for p in paths if p not in targets]
        if extra:
            raise ValueError(f"response modifies files outside the target list: {extra}")
        for edit in draft.files:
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
        max_tokens=max_tokens,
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
    prompt = PROMPT_TEMPLATE.format(
        title=task.title,
        spec=task.specifications.tier3,
        targets=", ".join(targets),
        files=file_block(root, targets),
    )
    result = _ask_for_files(client, prompt, targets, seed)

    criteria = [c for c in (acceptance_criteria or []) if c.strip()]
    notes = result.value.notes
    if criteria:
        current = {edit.path: edit.content for edit in result.value.files}
        review_prompt = REVIEW_TEMPLATE.format(
            title=task.title,
            spec=task.specifications.tier3,
            criteria="\n".join(f"- {c}" for c in criteria),
            files="\n\n".join(
                f"### FILE: {path}\n```python\n{content}\n```" for path, content in current.items()
            ),
        )
        reviewed = _ask_for_files(client, review_prompt, targets, seed)
        notes = f"{notes} | review: {reviewed.value.notes}".strip()
        result = GenResult(
            value=reviewed.value,
            llm=reviewed.llm,
            prompt=review_prompt,
            attempts=result.attempts + reviewed.attempts,
        )

    changes = {edit.path: edit.content for edit in result.value.files}
    try:
        patch = build_patch(root, changes, work_dir)
    except PatchError as exc:
        raise GenerationError(f"could not build a patch from the reference implementation: {exc}") from exc

    problems = validate_patch(patch, allowed_files=targets)
    if problems:
        raise GenerationError("reference patch rejected: " + "; ".join(problems))

    scratch = fresh_copy(root, __import__("pathlib").Path(work_dir) / "patch-verify")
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
        import shutil

        shutil.rmtree(scratch, ignore_errors=True)

    return ReferenceResult(
        patch=patch,
        model=result.llm.model,
        provider=result.llm.provider,
        usage=result.llm.usage,
        attempts=result.attempts,
        prompt=prompt,
        notes=result.value.notes,
    )
