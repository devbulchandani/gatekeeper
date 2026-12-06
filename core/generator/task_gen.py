"""Task generation: propose a realistic, implementable task with a 3-tier specificity dial."""

from __future__ import annotations

from core.generator.base import GenResult, GenerationError, generate_structured
from core.generator.context import candidate_files, file_block, import_hints, repo_summary
from core.generator.schemas import TaskDraft
from core.llm import LLMClient
from core.repo.ingest import RepoWorkspace

SYSTEM = (
    "You are a senior Python engineer who writes benchmark tasks for AI coding agents. "
    "You propose tasks that are realistic, small enough to implement in one sitting, and "
    "verifiable through the repository's public Python API. You never propose tasks that "
    "require new third-party dependencies, network access, or edits outside the target files."
)

PROMPT_TEMPLATE = """\
Design ONE coding task for the repository below. The task must be implementable by
modifying only existing files listed under CANDIDATE FILES, in under ~120 changed lines.

=== REPOSITORY SUMMARY ===
{summary}

=== IMPORT CONTEXT ===
{imports}

=== CANDIDATE FILES (you must choose 1-3 of these as target_files) ===
{files}

=== REQUIREMENTS FOR THE TASK ===
1. Pick a concrete, useful behaviour that fits naturally in the repository: a new public
   function/class method, an option on an existing API, or a bug fix whose expected
   behaviour can be checked with plain pytest assertions. Keep the change SMALL: it must be
   implementable in at most ~60 added/modified lines, touching at most 2 public entry points.
   Strongly prefer a strictly ADDITIVE change: a new public function/method, or a new optional
   keyword argument whose default reproduces today's behaviour exactly. Do not ask for changes to
   the existing behaviour of existing functions, because that risks regressions outside the task.
   The behaviour must contain real logic that a
   test can distinguish: at least one conditional/comparison, numeric or string
   transformation, or a value that can be wrong. Pure delegation methods (a method that only
   forwards to another) are not acceptable tasks because they cannot be audited meaningfully.
2. The task must be observable through the public API. Do not require the agent to write
   tests, docs, or configuration files.
3. Do not request new dependencies, network access, filesystem side effects outside
   tmp_path, or changes to existing test files.
4. Three specifications of the SAME task must be produced, in increasing specificity:
   - tier1 (vague): 1-2 sentences describing the desired outcome only. No function names,
     no parameter names, no error messages, no edge cases.
   - tier2 (standard): a practical engineering spec: the intent, the observable behaviour,
     and the important invalid-input behaviour. May name the public entry point. No
     implementation internals, no exact error strings, no full edge-case catalogue.
   - tier3 (strict): a precise spec: exact public signature(s) and types, input/output
     formats, boundary conditions, invalid-input behaviour (including the exception type
     where relevant), and any explicit constraint an implementer must respect.
   Every tier must describe the SAME feature; tier3 must not introduce a different feature,
   and no tier may contradict a lower tier. tier3 must name every public function, class or
   method whose observable behaviour changes (including lookups, accessors and error types),
   so a diligent implementer can satisfy it without guessing.
   tier3 must be unambiguous and executable: never offer alternatives such as "or similar",
   "or equivalent forms", "or otherwise adapt". State the exact mapping/table whenever the
   feature introduces one, and list every value a caller could observe. A self-contradictory
   or open-ended strict spec makes the hidden tests unsatisfiable, and the audit will reject
   the task (correctly) rather than guess what was meant.
5. acceptance_criteria: 4-6 concrete, externally observable statements that a hidden test
   suite could assert, all supported by the tier3 specification. If the task adds an optional
   argument or a new default, one criterion MUST pin the default behaviour (calling the API
   without the new argument on non-trivial input behaves exactly as before).
6. target_files must be chosen from CANDIDATE FILES exactly as written.

Return JSON with keys: title, category (feature|bugfix|refactor|performance|robustness),
difficulty (easy|medium|hard), target_files, tier1, tier2, tier3, acceptance_criteria,
rationale.
"""


def filter_covered_candidates(candidates: list[str], covered: list[str] | None) -> list[str]:
    """Prefer modules that do not already host a task, so variation is behavioural, not cosmetic.

    Falls back to the full list when filtering would starve the generator (fewer than two files left).
    """
    used = {path for path in (covered or []) if path}
    if not used:
        return candidates
    remaining = [path for path in candidates if path not in used]
    return remaining if remaining else candidates


def generate_task(
    client: LLMClient,
    workspace: RepoWorkspace,
    *,
    seed: int | None = None,
    avoid_titles: list[str] | None = None,
    avoid_files: list[str] | None = None,
) -> GenResult[TaskDraft]:
    analysis = workspace.analysis
    root = workspace.prepared_dir
    candidates = filter_covered_candidates(candidate_files(analysis), avoid_files)
    if not candidates:
        raise GenerationError("repository exposes no candidate source files for task generation")

    prompt = PROMPT_TEMPLATE.format(
        summary=repo_summary(analysis, root),
        imports=import_hints(analysis, root),
        files=file_block(root, candidates),
    )
    covered = sorted({path for path in (avoid_files or []) if path})
    if covered:
        prompt += (
            "\n=== MODULES THAT ALREADY HOST A TASK (choose a different area) ===\n"
            + "\n".join(f"- {path}" for path in covered)
            + "\nPrefer a module that is not listed: variation means a different behaviour in a "
            "different part of the library, not a renamed version of an existing task.\n"
        )
    avoid = [title for title in (avoid_titles or []) if title.strip()]
    if avoid:
        prompt += (
            "\n=== ALREADY GENERATED FOR THIS REPOSITORY (choose a different area/behaviour) ===\n"
            + "\n".join(f"- {title}" for title in avoid[-10:])
            + "\n"
        )

    def _normalise(title: str) -> str:
        return " ".join(title.lower().split())

    existing_titles = {_normalise(title) for title in (avoid_titles or [])}

    def validate(draft: TaskDraft) -> None:
        unknown = [f for f in draft.target_files if f not in candidates]
        if unknown:
            raise ValueError(
                f"target_files must come from the candidate list; unknown paths: {unknown}"
            )
        if _normalise(draft.title) in existing_titles:
            raise ValueError(
                "this title duplicates a task already generated for this repository; "
                "choose a different behaviour, module or public entry point"
            )
        if len(draft.tier3) <= len(draft.tier2):
            raise ValueError("tier3 must be more specific (and longer) than tier2")
        if len(draft.tier2) <= len(draft.tier1):
            raise ValueError("tier2 must be more specific (and longer) than tier1")

    return generate_structured(
        client,
        prompt,
        TaskDraft,
        validate=validate,
        system=SYSTEM,
        seed=seed,
        temperature=0.4,
        attempts=3,
    )
