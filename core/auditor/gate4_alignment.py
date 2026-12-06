"""Gate 4 — prompt/test alignment audit.

Two layers:

1. deterministic structural checks (tier markers, syntax, forbidden imports) that do not
   depend on a model at all;
2. a lightweight LLM judge that reads the three tier specifications and the test module
   (never the reference implementation) and flags assertions that are not supported by
   the tier they are graded under.

A judge verdict is recorded as evidence, not treated as proof. If no judge is available
the gate is inconclusive and therefore cannot pass.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from core.alignment import detect_contradictions, detect_tier_interface_leaks
from core.config import Settings
from core.llm import LLMRouter, LLMError, build_client
from core.models import Gate4Result, TaskSpec, TierAlignmentIssue
from core.testing import parse_test_module, validate_test_module

JUDGE_SYSTEM = (
    "You are a meticulous benchmark auditor. You check whether a hidden pytest suite only "
    "asserts behaviour that its task specification actually states. You are strict about "
    "unstated requirements: a test that assumes an undocumented function signature, an "
    "undocumented error message, an internal attribute, or behaviour from a higher tier than "
    "the test's own marker is a violation."
)

JUDGE_PROMPT = """\
Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
{tier1}

=== TIER 2 (standard) ===
{tier2}

=== TIER 3 (strict) ===
{tier3}

=== HIDDEN TEST MODULE ===
```python
{tests}
```

=== CHECKS ===
1. Every assertion must be supported by the tier of the test that makes it (or a lower tier).
   Tests are three-tier cumulative: tier2 tests may use tier1 and tier2 statements; tier3 tests
   may use any tier; tier1 tests may only use tier1 statements.
2. No test may assume an undocumented public signature (name, parameters, defaults, return type).
3. No test may require an exact error *message* unless the specification states one. Error
   *types* are acceptable when the specification states or clearly implies them.
4. No test may assert private attributes, internal helper functions, module layout, or log text.
5. A test must not enforce a requirement that appears only in a higher tier.
6. Tests must not be mutually contradictory.

Report every problematic assertion. Be precise; do not invent problems, but do not ignore
real ones. If the module is fully aligned, pass with an empty issue list.

Return JSON with keys: passed (bool), flagged_assertions (list of short strings),
issues (list of objects with test_name, tier, assertion, issue), summary (one paragraph).
"""


class AlignmentIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    test_name: str = ""
    tier: str = ""
    assertion: str = ""
    issue: str = ""


class AlignmentVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    flagged_assertions: list[str] = Field(default_factory=list)
    issues: list[AlignmentIssue] = Field(default_factory=list)
    summary: str = ""


def run_gate4(
    settings: Settings,
    task: TaskSpec,
    tests_text: str,
    log_dir: Path,
    *,
    client: LLMRouter | None = None,
    starter_text: str = "",
) -> Gate4Result:
    log_dir = Path(log_dir) / "gate4"
    log_dir.mkdir(parents=True, exist_ok=True)
    result = Gate4Result()
    info = parse_test_module(tests_text)
    result.tier_coverage = info.tier_counts()

    structural = validate_test_module(tests_text)
    if structural:
        result.status = "failed"
        result.reasons = structural
        result.summary = "Hidden test module failed deterministic structural checks."
        (log_dir / "structural.json").write_text(json.dumps(structural, indent=2))
        return result

    # Deterministic contradiction check: no implementation can satisfy two different expected
    # results for the same effective call, so this must reject before any model judgment.
    contradictions = detect_contradictions(tests_text, task.specifications.tier3)
    if contradictions:
        result.status = "failed"
        result.reasons = [f"contradictory assertions: {c.describe()}" for c in contradictions]
        result.summary = (
            "The hidden suite asserts different results for the same call; the task is unsatisfiable "
            "as written and is rejected on test quality."
        )
        (log_dir / "contradictions.json").write_text(
            json.dumps(
                [
                    {
                        "function": c.function,
                        "arguments": c.arguments,
                        "expectations": list(c.expectations),
                        "locations": list(c.locations),
                    }
                    for c in contradictions
                ],
                indent=2,
            )
        )
        return result

    # Deterministic tier-interface check: a lower-tier test may not require a keyword argument
    # that only a higher tier declares. The judge passed exactly this defect in GK-0019, which
    # made its tier-1 evaluation score a false negative rather than a measurement.
    leaks = detect_tier_interface_leaks(
        tests_text,
        {
            "tier1": task.specifications.tier1,
            "tier2": task.specifications.tier2,
            "tier3": task.specifications.tier3,
        },
        starter_text=starter_text,
    )
    if leaks:
        result.status = "failed"
        result.reasons = [f"tier interface leak: {leak.describe()}" for leak in leaks]
        result.issues = [
            TierAlignmentIssue(
                test_name=leak.test_name,
                tier=leak.tier,
                assertion=leak.keyword,
                issue=leak.describe(),
            )
            for leak in leaks
        ]
        result.summary = (
            "A lower-tier test requires an interface that only a higher tier documents, so a correct "
            "implementation of that tier cannot pass it; the tier assignment is wrong and the task is "
            "rejected on test quality."
        )
        (log_dir / "tier_leaks.json").write_text(
            json.dumps(
                [
                    {
                        "test_name": leak.test_name,
                        "tier": leak.tier,
                        "keyword": leak.keyword,
                        "location": leak.location,
                    }
                    for leak in leaks
                ],
                indent=2,
            )
        )
        return result

    if client is None:
        client = build_client(settings, settings.llm_judge_model or settings.llm_model or None, use_cache=True)
    if not client.available():
        result.status = "inconclusive"
        result.reasons.append(
            "no LLM judge available (GEMINI_API_KEY / OPENROUTER_API_KEY not configured); "
            "alignment cannot be asserted"
        )
        return result

    prompt = JUDGE_PROMPT.format(
        tier1=task.specifications.tier1,
        tier2=task.specifications.tier2,
        tier3=task.specifications.tier3,
        tests=tests_text,
    )
    (log_dir / "prompt.md").write_text(prompt)
    try:
        verdict, llm = client.complete_json(
            prompt, AlignmentVerdict, system=JUDGE_SYSTEM, temperature=0.0, max_tokens=8192, repair_attempts=1
        )
    except LLMError as exc:
        result.status = "inconclusive"
        result.reasons.append(f"judge call failed: {exc}")
        (log_dir / "error.txt").write_text(str(exc))
        return result

    result.judge_model = f"{llm.provider}:{llm.model}"
    result.flagged_assertions = verdict.flagged_assertions
    result.issues = [
        TierAlignmentIssue(
            test_name=issue.test_name, tier=issue.tier, assertion=issue.assertion, issue=issue.issue
        )
        for issue in verdict.issues
    ]
    result.summary = verdict.summary
    result.raw_response = verdict.model_dump()
    (log_dir / "verdict.json").write_text(
        json.dumps(
            {"verdict": verdict.model_dump(), "model": result.judge_model, "usage": llm.usage},
            indent=2,
        )
    )

    if not verdict.passed:
        result.status = "failed"
        result.reasons.append(
            f"alignment judge found {len(verdict.issues)} issue(s): "
            + "; ".join(issue.issue for issue in verdict.issues[:5])
        )
    elif verdict.flagged_assertions:
        # Uncertain judge results must not silently certify a task.
        result.status = "inconclusive"
        result.reasons.append(
            "judge flagged assertions without failing the audit: " + "; ".join(verdict.flagged_assertions[:5])
        )
    else:
        result.status = "passed"
    return result
