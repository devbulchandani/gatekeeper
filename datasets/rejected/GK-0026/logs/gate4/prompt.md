Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to capitalize the ordinal suffix or return value in the ordinal function.

=== TIER 2 (standard) ===
Add a `capitalize` keyword argument to the `ordinal` function in `src/humanize/number.py` to optionally capitalize the resulting ordinal string or its suffix depending on locale / formatting needs. By default, it preserves current behavior.

=== TIER 3 (strict) ===
Modify the signature of `ordinal` in `src/humanize/number.py` to accept an optional boolean keyword argument `capitalize: bool = False`. When `capitalize=True`, the function should capitalize the resulting ordinal string (e.g., using `str.capitalize()`). When `capitalize=False`, it must return the string exactly as before, preserving the exact default behavior for all inputs including non-finite floats, invalid types, and normal integers across both genders.

=== HIDDEN TEST MODULE ===
```python
"""Independent pytest module for testing ordinal capitalization feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_ordinal_capitalization_basic() -> None:
    # Tier 1: Add an option to capitalize the ordinal suffix or return value in the ordinal function.
    assert humanize.ordinal(1, capitalize=True) == "1st"


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, capitalize, expected",
    [
        (1, False, "1st"),
        (1, True, "1st"),
        (22, True, "22nd"),
        ("something else", True, "Something else"),
    ],
)
def test_ordinal_capitalize_keyword_argument(value, capitalize, expected) -> None:
    # Tier 2: Add a `capitalize` keyword argument to the `ordinal` function to optionally capitalize the resulting ordinal string.
    assert humanize.ordinal(value, capitalize=capitalize) == expected


@pytest.mark.tier3
def test_ordinal_default_argument_preservation() -> None:
    # Tier 3: Calling ordinal(1) without the capitalize keyword argument behaves identically to ordinal(1, capitalize=False).
    assert humanize.ordinal(1) == humanize.ordinal(1, capitalize=False)
    assert humanize.ordinal(1002) == humanize.ordinal(1002, capitalize=False)
    assert humanize.ordinal("something else") == humanize.ordinal("something else", capitalize=False)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, gender, expected_false, expected_true",
    [
        (1, "male", "1st", "1st"),
        (2, "male", "2nd", "2nd"),
        (3, "male", "3rd", "3rd"),
        (4, "male", "4th", "4th"),
        (float("nan"), "male", "NaN", "NaN"),
        (float("inf"), "male", "+Inf", "+Inf"),
        (float("-inf"), "male", "-Inf", "-Inf"),
        ([1, 2, 3], "male", "[1, 2, 3]", "[1, 2, 3]"),
    ],
)
def test_ordinal_strict_behavior_and_boundaries(
    value, gender, expected_false, expected_true
) -> None:
    # Tier 3: Exact signature, default value=False, non-default behaviour, boundary conditions and non-finite / invalid types across genders.
    assert humanize.ordinal(value, gender=gender, capitalize=False) == expected_false
    assert humanize.ordinal(value, gender=gender, capitalize=True) == expected_true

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
