Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar that calculates and formats the current iteration speed per minute.

=== TIER 2 (standard) ===
Implement a public method format_rate_per_minute on the ProgressBar class that calculates the rate of items processed per minute based on the current average time per iteration and returns it as a formatted string.

=== TIER 3 (strict) ===
Add the method format_rate_per_minute(self) -> str to the ProgressBar class in src/click/_termui_impl.py. The method should return a string representing the current rate per minute (calculated as 60.0 divided by self.time_per_iteration if self.time_per_iteration > 0, otherwise 0.0), formatted as a string with unit suffix '/min' (e.g., '120.0/min' or '0.0/min'). If self.time_per_iteration is zero or there are no average samples yet, it should return '0.0/min'.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progressbar_rate_per_minute_basic():
    with click.progressbar(range(10)) as bar:
        rate = bar.format_rate_per_minute()
        assert isinstance(rate, str)
        assert rate.endswith("/min")

@pytest.mark.tier2
def test_progressbar_format_rate_per_minute_public_method():
    bar = click.progressbar(length=10)
    assert hasattr(bar, "format_rate_per_minute")
    assert callable(bar.format_rate_per_minute)
    rate_str = bar.format_rate_per_minute()
    assert isinstance(rate_str, str)
    assert "/min" in rate_str

@pytest.mark.tier3
@pytest.mark.parametrize(
    "avg_values,expected_rate_prefix",
    [
        ([], "0.0"),
        ([0.0], "0.0"),
        ([0.5], "120.0"),
        ([1.0], "60.0"),
    ],
)
def test_progressbar_format_rate_per_minute_calculations(avg_values, expected_rate_prefix):
    bar = click.progressbar(length=10)
    bar.avg = avg_values
    assert bar.format_rate_per_minute() == f"{expected_rate_prefix}/min"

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
