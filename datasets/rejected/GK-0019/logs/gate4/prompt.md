Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to naturaltime to return the time delta representation without the past or future tense suffix.

=== TIER 2 (standard) ===
Extend the `naturaltime` function in `src/humanize/time.py` to accept a boolean keyword argument `strip` (defaulting to `False`). When `strip` is `True`, the function should return only the underlying natural delta string without appending 'ago' or 'from now' (or returning 'now' for zero/moment differences), matching the behavior of `naturaldelta`.

=== TIER 3 (strict) ===
Modify the public function `naturaltime` in `src/humanize/time.py` to add `strip: bool = False` to its signature after `future: bool = False`. When `strip=True`, `naturaltime` must compute the underlying natural delta string via `naturaldelta(delta, months, minimum_unit)` (or return `_('a moment')` if the delta evaluates to a moment, rather than translating to `'now'`), omitting any tense suffix ('ago', 'from now', or 'now'). When `strip=False`, existing behavior must be strictly preserved. If `value` is invalid or results in `None` from `_date_and_delta`, return `str(value)` as before.

=== HIDDEN TEST MODULE ===
```python
import pytest
import datetime as dt
import humanize

@pytest.mark.tier1
def test_naturaltime_strip_basic() -> None:
    delta = dt.timedelta(hours=2)
    res = humanize.naturaltime(delta, strip=True)
    assert "ago" not in res
    assert "from now" not in res

@pytest.mark.tier2
@pytest.mark.parametrize(
    "input_val, expected_without_strip, expected_with_strip",
    [
        (dt.timedelta(seconds=30), "30 seconds ago", "30 seconds"),
        (dt.timedelta(seconds=-30), "30 seconds from now", "30 seconds"),
        (dt.timedelta(0), "now", "a moment"),
    ],
)
def test_naturaltime_strip_variants(input_val: dt.timedelta, expected_without_strip: str, expected_with_strip: str) -> None:
    assert humanize.naturaltime(input_val, strip=False) == expected_without_strip
    assert humanize.naturaltime(input_val, strip=True) == expected_with_strip

@pytest.mark.tier3
def test_naturaltime_strict_signature_and_invalid() -> None:
    # Default value check (strip=False)
    delta = dt.timedelta(hours=1)
    res_default = humanize.naturaltime(delta)
    res_explicit_false = humanize.naturaltime(delta, strip=False)
    assert res_default == res_explicit_false

    # Invalid value passed through as str(value)
    invalid_val = "not-a-date"
    assert humanize.naturaltime(invalid_val, strip=True) == "not-a-date"
    assert humanize.naturaltime(invalid_val, strip=False) == "not-a-date"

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
