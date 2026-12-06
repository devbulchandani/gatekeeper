Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to naturaldelta to omit zero or minor unit components when formatting compound timedeltas.

=== TIER 2 (standard) ===
Extend the `naturaldelta` function in `src/humanize/time.py` with an optional boolean argument `omit_zero` (defaulting to `False`). When `omit_zero=True`, any leading or component parts that evaluate to zero or are skipped/suppressed should be omitted from the output string where applicable, similar to how compound time representations clean up empty segments.

=== TIER 3 (strict) ===
Add an optional keyword argument `omit_zero: bool = False` to the `naturaldelta` function signature in `src/humanize/time.py`. When `omit_zero` is True and `naturaldelta` formats a timedelta containing multi-unit values where one of the components is zero (such as '1 year, 0 days' or similar multi-unit representations), omit the zero or non-essential zero sub-components from the resulting string. If `omit_zero=False` (the default), the function preserves existing behavior exactly. If invalid types or non-timedelta/non-numeric inputs are passed, or if the value results in a single unit or standard string like 'a moment', it returns the standard formatting.

=== HIDDEN TEST MODULE ===
```python
import pytest
import datetime as dt
import humanize

@pytest.mark.tier1
def test_naturaldelta_without_omit_zero_backwards_compatible() -> None:
    delta = dt.timedelta(days=365)
    res = humanize.time.naturaldelta(delta)
    assert isinstance(res, str)
    assert len(res) > 0

@pytest.mark.tier2
def test_naturaldelta_omit_zero_multi_unit_cleanup() -> None:
    delta = dt.timedelta(days=365)
    res = humanize.time.naturaldelta(delta, omit_zero=True)
    assert "0" not in res

@pytest.mark.tier3
@pytest.mark.parametrize(
    "td, expected_default, expected_omitted",
    [
        (dt.timedelta(days=365), "1 year, 0 days", "1 year"),
        (dt.timedelta(seconds=30), "30 seconds", "30 seconds"),
        (dt.timedelta(0), "a moment", "a moment"),
    ],
)
def test_naturaldelta_omit_zero_strict_cases(td, expected_default, expected_omitted) -> None:
    assert humanize.time.naturaldelta(td, omit_zero=False) == expected_default
    assert humanize.time.naturaldelta(td, omit_zero=True) == expected_omitted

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
