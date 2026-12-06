"""Clean-room test generation.

This module is deliberately isolated from the reference generator: it receives the
starter repository and the task specification, and nothing else. No patch, no reference
source, no reference execution output can reach it — the function signature makes that
structural guarantee explicit.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.generator.base import GenerationError, generate_structured
from core.generator.context import (
    existing_tests_conventions,
    file_block,
    import_hints,
    repo_summary,
)
from core.generator.schemas import TestDraft
from core.llm import LLMClient
from core.models import TaskSpec
from core.repo.ingest import RepoWorkspace
from core.testing import validate_test_module

SYSTEM = (
    "You are a senior test engineer writing an independent pytest suite from a written "
    "specification. You have NOT seen any implementation of the feature and must not assume "
    "one. You assert only behaviour that the specification states, through the public API."
)

PROMPT_TEMPLATE = """\
Write an independent pytest module for the task below. You are writing the hidden
acceptance suite: the feature is NOT implemented yet in the repository shown, and a
correct implementation must make your tests pass.

=== REPOSITORY SUMMARY ===
{summary}

=== IMPORT CONTEXT ===
{imports}

=== STARTER CODE (the files the implementer may change) ===
{files}

=== TESTING CONVENTIONS IN THIS REPOSITORY ===
{conventions}

=== TASK SPECIFICATIONS (increasing specificity) ===
TIER 1 (vague):
{tier1}

TIER 2 (standard):
{tier2}

TIER 3 (strict):
{tier3}

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
{criteria}

=== TIER DISCIPLINE (critical) ===
Each test must be decorated with exactly ONE of @pytest.mark.tier1,
@pytest.mark.tier2 or @pytest.mark.tier3. The tiers are cumulative: a test may only
assert behaviour that is stated in its own tier or a lower tier.
- tier1 tests: only what tier1 states (the basic intended outcome). Do not assert
  function names, parameter names, error messages or edge cases that tier1 does not state.
- tier2 tests: tier1 behaviour plus the behaviour tier2 explicitly documents.
- tier3 tests: anything tier3 explicitly documents, including exact signatures, boundary
  conditions and error types.
Only exercise public functions, classes and methods that the tier you are asserting actually
names. If the specification does not mention a method, do not test that method's behaviour.
Be conservative: assert only the documented input -> output behaviour. Do NOT assert side
effects that the specification does not state (state removal, cache invalidation, ordering,
re-creation, exact repr, or "the old behaviour must be gone") unless it is written down.
Never assert an error *message* unless the specification states that message.
Never assert private attributes, internal helpers, log output, or file layout unless the
specification requires it. A more precise tier must not make a lower-tier test fail.

=== HARD REQUIREMENTS ===
- The module is `tests/test_gatekeeper.py`. Use `import pytest` and import the repository
  package through its public API only.
- Write ONE test per acceptance criterion listed above, and do not test behaviour that is
  not in that list. Each criterion gets its own test function with a descriptive
  `test_...` name. At least one test must be marked tier1, at least one tier2 and at least
  one tier3; mark each test with the LOWEST tier whose text states that criterion.
- When a criterion or the strict specification enumerates a concrete set of observable
  values (suffixes, unit symbols, modes, option names, accepted inputs), that test must
  cover EVERY enumerated value — use @pytest.mark.parametrize so one test covers all of
  them. Asserting one example out of a documented set leaves the rest of the stated
  behaviour untested, which is an incomplete suite, not a conservative one.
- Everything the strict specification states explicitly must be asserted by at least one
  tier3 test: the default value, the non-default behaviour, each boundary, and each
  enumerated value. A stated requirement with no test is an untested requirement.
- Tests must be deterministic and fast (< 2 seconds total).
- If the change adds an optional argument or a new default, include a test that calls the API
  exactly as it was called before the change (no new argument) on non-trivial input, so the
  default value itself is pinned, plus a test using the non-default value.
- No network, subprocess, threads, sleeps, or third-party libraries beyond the repository's
  own dependencies and pytest.
- Tests must FAIL on the current starter code because the feature is missing, and PASS on a
  correct implementation.
- Do not create fixtures that hide assertions; keep each test independent.

=== EXAMPLE SHAPE ===
import pytest
from <package> import <public name>

@pytest.mark.tier1
def test_<behaviour>():
    ...
Return JSON with keys: content (the complete Python module as a string), notes.
"""


@dataclass
class TestGenResult:
    content: str
    model: str
    provider: str
    usage: dict
    attempts: int
    prompt: str
    notes: str = ""


def generate_tests(
    client: LLMClient,
    workspace: RepoWorkspace,
    task: TaskSpec,
    *,
    seed: int | None = None,
    acceptance_criteria: list[str] | None = None,
) -> TestGenResult:
    """Generate the hidden acceptance suite. Never receives the reference patch."""
    root = workspace.prepared_dir
    prompt = PROMPT_TEMPLATE.format(
        summary=repo_summary(workspace.analysis, root),
        imports=import_hints(workspace.analysis, root),
        files=file_block(root, task.target_files),
        conventions=existing_tests_conventions(workspace.analysis, root),
        tier1=task.specifications.tier1,
        tier2=task.specifications.tier2,
        tier3=task.specifications.tier3,
        criteria="\n".join(f"- {item}" for item in (acceptance_criteria or [])) or "- (none listed)",
    )

    def validate(draft: TestDraft) -> None:
        problems = validate_test_module(draft.content)
        if problems:
            raise ValueError("; ".join(problems))

    result = generate_structured(
        client,
        prompt,
        TestDraft,
        validate=validate,
        system=SYSTEM,
        seed=seed,
        temperature=0.3,
        attempts=3,
    )
    if not result.value.content.strip():
        raise GenerationError("test generator returned an empty module")
    return TestGenResult(
        content=result.value.content.rstrip() + "\n",
        model=result.llm.model,
        provider=result.llm.provider,
        usage=result.llm.usage,
        attempts=result.attempts,
        prompt=prompt,
        notes=result.value.notes,
    )
