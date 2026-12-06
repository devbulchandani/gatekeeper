Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a way to zero-pad the numeric portion of ordinal output to a specified width.

=== TIER 2 (standard) ===
Extend the ordinal function in humanize.number to accept an optional 'pad' integer argument. When specified, the numeric part of the ordinal string is zero-padded on the left to match the given width before the suffix is appended.

=== TIER 3 (strict) ===
Modify the `ordinal` function signature in `src/humanize/number.py` to `ordinal(value: NumberOrString, gender: str = "male", pad: int | None = None) -> str`. When `pad` is an integer greater than zero, convert the integer value to a string and use `zfill(pad)` on the numeric portion before appending the ordinal suffix. For example, `ordinal(5, pad=3)` must produce `'005th'`. If `pad` is `None` or less than or equal to the length of the numeric string, no padding is applied, preserving existing behavior. If `value` is non-finite or cannot be coerced to an integer (falling through to string/non-finite handling), the `pad` argument has no effect and `str(value)` or `_format_not_finite(...)` is returned directly.

=== HIDDEN TEST MODULE ===
```python
"""Independent pytest suite for humanize ordinal padding feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_ordinal_zero_pad_basic() -> None:
    assert humanize.number.ordinal(5, pad=3) == "005th"


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, pad, expected",
    [
        (5, 3, "005th"),
        (11, 3, "011th"),
    ],
)
def test_ordinal_pad_argument(value: int, pad: int, expected: str) -> None:
    assert humanize.number.ordinal(value, pad=pad) == expected


@pytest.mark.tier3
def test_ordinal_pad_smaller_than_length() -> None:
    assert humanize.number.ordinal(1, pad=1) == "1st"


@pytest.mark.tier3
def test_ordinal_pad_larger_width() -> None:
    assert humanize.number.ordinal(21, pad=4) == "0021st"


@pytest.mark.tier3
def test_ordinal_default_without_pad() -> None:
    assert humanize.number.ordinal(5) == "5th"


@pytest.mark.tier3
def test_ordinal_non_integer_input_with_pad() -> None:
    assert humanize.number.ordinal("abc", pad=3) == "abc"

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
