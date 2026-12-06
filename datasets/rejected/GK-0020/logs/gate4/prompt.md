Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to intword to format the numeric portion using thousands separators.

=== TIER 2 (standard) ===
Enhance the intword function with an optional boolean or string argument (or similar formatting control) that inserts thousands separators (such as commas) into the numeric part of the large number representation. When disabled or omitted, existing output formats remain completely unchanged.

=== TIER 3 (strict) ===
Add an optional keyword argument `comma: bool = False` to the `intword` function in `src/humanize/number.py`. When `comma=True`, the numeric portion before the word suffix (e.g. '1.2' or '1234') should have its integer part formatted with `intcomma` style formatting using the current locale's thousands separator. For example, `intword(1_234_567_890, comma=True)` should return `'1.23 billion'` or equivalent depending on format, or more precisely, if the chopped/formatted number has an integer part, it gets thousands comma-separated. Specifically, if `comma=True`, format the rounded value or number portion using `intcomma` or apply thousands grouping to the integer part of the numeric component before appending the unit. If `comma=False`, the output must be identical to the default behavior. Invalid or non-finite inputs must still be handled as before.

=== HIDDEN TEST MODULE ===
```python
"""Independent pytest module for testing intword comma formatting feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_intword_tier1_basic_option() -> None:
    """Tier 1: Add an option to intword to format the numeric portion using thousands separators."""
    result = humanize.intword(1_234_567, comma=True)
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, expected_default, expected_comma",
    [
        (1_234_567, "1.2 million", "1.2 million"),
        (1_234_567_890, "1.2 billion", "1.23 billion"),
    ],
)
def test_intword_tier2_optional_argument_behavior(
    value: int, expected_default: str, expected_comma: str
) -> None:
    """Tier 2: Enhance intword with optional argument; disabled/omitted preserves existing output."""
    assert humanize.intword(value) == expected_default
    assert humanize.intword(value, comma=False) == expected_default
    assert humanize.intword(value, comma=True) == expected_comma


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, expected",
    [
        (1_234_567, "1.2 million"),
        (1_234_567_890, "1.23 billion"),
    ],
)
def test_intword_tier3_comma_true_exact(value: int, expected: str) -> None:
    """Tier 3: comma=True uses thousands separator formatting on the numeric part."""
    assert humanize.intword(value, comma=True) == expected


@pytest.mark.tier3
def test_intword_tier3_comma_false_default() -> None:
    """Tier 3: comma=False or omitted matches default behavior."""
    val = 1_234_567
    assert humanize.intword(val) == humanize.intword(val, comma=False)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "bad_input, expected_fallback",
    [
        (float("nan"), "NaN"),
        (float("inf"), "+Inf"),
        (float("-inf"), "-Inf"),
        ("not-a-number", "not-a-number"),
    ],
)
def test_intword_tier3_non_finite_and_invalid(bad_input: float | str, expected_fallback: str) -> None:
    """Tier 3: Non-finite and invalid string inputs are handled correctly with comma=True."""
    assert humanize.intword(bad_input, comma=True) == expected_fallback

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
