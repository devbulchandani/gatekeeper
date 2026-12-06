Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to capitalize the output of naturalday when returning a default formatted date string.

=== TIER 2 (standard) ===
Add an optional boolean argument `capitalize: bool = False` to the `naturalday` function in `src/humanize/time.py`. When `capitalize=True` and the date does not match today, tomorrow, or yesterday (meaning it falls back to `value.strftime(format)`), the resulting formatted string should have its first letter capitalized using `.capitalize()` (or equivalent string capitalization), while keeping existing default behavior intact when `capitalize=False`.

=== TIER 3 (strict) ===
Modify the `naturalday` function signature in `src/humanize/time.py` to `def naturalday(value: dt.date | dt.datetime, format: str = '%b %d', capitalize: bool = False) -> str:`. When `capitalize` is `True`, if the return value of `naturalday` is produced via `value.strftime(format)` (i.e. not 'today', 'tomorrow', 'yesterday', nor the fallback `str(value)` on failure/non-date-ish input), the resulting string must be transformed by calling `.capitalize()` on it. If `capitalize=False` (the default), `naturalday` must behave identically to the existing implementation.

=== HIDDEN TEST MODULE ===
```python
"""Test module for naturalday capitalization option."""

from __future__ import annotations

import datetime as dt
import pytest

import humanize


@pytest.mark.tier1
def test_naturalday_capitalize_option_basic() -> None:
    # Tier 1: Add an option to capitalize the output of naturalday when returning a default formatted date string.
    # Using a date far enough in the future/past to trigger strftime format.
    d = dt.date.today() + dt.timedelta(days=60)
    res_default = humanize.naturalday(d, "%B %d, %Y")
    res_capitalized = humanize.naturalday(d, "%B %d, %Y", capitalize=True)
    assert res_capitalized == res_default.capitalize()


@pytest.mark.tier2
@pytest.mark.parametrize(
    "days_offset, capitalize, expected_check_func",
    [
        (0, True, lambda res: res == humanize.naturalday(dt.date.today())),  # today remains uncapitalized
        (1, True, lambda res: res == humanize.naturalday(dt.date.today() + dt.timedelta(days=1))),  # tomorrow remains uncapitalized
        (-1, True, lambda res: res == humanize.naturalday(dt.date.today() - dt.timedelta(days=1))),  # yesterday remains uncapitalized
        (60, True, lambda res, orig: res == orig.capitalize()),
        (60, False, lambda res, orig: res == orig),
    ],
)
def test_naturalday_capitalize_rules(days_offset: int, capitalize: bool, expected_check_func) -> None:
    # Tier 2: Add optional boolean argument capitalize: bool = False to naturalday.
    # When capitalize=True and date does not match today/tomorrow/yesterday, result is capitalized.
    # Existing default behavior intact when capitalize=False.
    base_date = dt.date.today() + dt.timedelta(days=days_offset)
    if days_offset in (0, 1, -1):
        res = humanize.naturalday(base_date, capitalize=capitalize)
        assert expected_check_func(res)
    else:
        format_str = "%b %d"
        orig = base_date.strftime(format_str)
        res = humanize.naturalday(base_date, format=format_str, capitalize=capitalize)
        assert expected_check_func(res, orig)


@pytest.mark.tier3
def test_naturalday_strict_signature_and_behaviors() -> None:
    # Tier 3: Strict signature and boundary behavior validation.
    # 1. Calling naturalday without the capitalize argument preserves existing behavior exactly.
    future_date = dt.date.today() + dt.timedelta(days=90)
    default_res = humanize.naturalday(future_date, "%b %d")
    assert humanize.naturalday(future_date, "%b %d", capitalize=False) == default_res

    # 2. Passing capitalize=True on a date that resolves to 'today', 'tomorrow', or 'yesterday' returns lowercase localized string.
    today = dt.date.today()
    tomorrow = today + dt.timedelta(days=1)
    yesterday = today - dt.timedelta(days=1)
    assert humanize.naturalday(today, capitalize=True) == humanize.naturalday(today)
    assert humanize.naturalday(tomorrow, capitalize=True) == humanize.naturalday(tomorrow)
    assert humanize.naturalday(yesterday, capitalize=True) == humanize.naturalday(yesterday)

    # 3. Passing capitalize=True on a date that falls back to strftime returns capitalized string.
    assert humanize.naturalday(future_date, "%b %d", capitalize=True) == future_date.strftime("%b %d").capitalize()

    # 4. Passing capitalize=False on a date that falls back to strftime returns standard formatting casing.
    assert humanize.naturalday(future_date, "%b %d", capitalize=False) == future_date.strftime("%b %d")

    # 5. Non-date inputs and invalid values continue to return str(value) regardless of capitalize parameter.
    invalid_input = "not-a-date"
    assert humanize.naturalday(invalid_input, capitalize=True) == "not-a-date"
    assert humanize.naturalday(invalid_input, capitalize=False) == "not-a-date"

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
