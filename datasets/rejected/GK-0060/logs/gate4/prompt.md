Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to format and return the current iteration processing speed as a human-readable string.

=== TIER 2 (standard) ===
Implement a `format_rate()` method on the `ProgressBar` class in `src/click/_termui_impl.py` that computes the iterations per second based on elapsed time and current position, returning a formatted string (e.g. including "it/s" or similar units). When no iterations have occurred or elapsed time is zero, it should handle it gracefully.

=== TIER 3 (strict) ===
Add a public method `format_rate(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. If `self.time_per_iteration` is 0.0 or `self.pos` is 0, return `"0.00 it/s"` or an equivalent zero-rate string formatted to two decimal places with `" it/s"`. Otherwise, compute the rate as `1.0 / self.time_per_iteration` (or based on `self.pos` and elapsed time) and return a formatted string in the exact format `"{rate:.2f} it/s"`, where `rate` is a float representing iterations per second. Do not modify existing properties or default formatting outputs unless `format_rate()` is explicitly invoked.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_has_format_rate():
    bar = ProgressBar(range(10))
    assert hasattr(bar, "format_rate")
    assert isinstance(bar.format_rate(), str)

@pytest.mark.tier2
def test_progressbar_format_rate_units():
    bar = ProgressBar(range(10))
    # Ensure it returns a string ending in it/s
    assert bar.format_rate().endswith(" it/s")

@pytest.mark.tier3
def test_progressbar_format_rate_zero_cases():
    # Test zero iterations or zero time (time_per_iteration = 0)
    bar = ProgressBar(range(10))
    assert bar.format_rate() == "0.00 it/s"

@pytest.mark.tier3
def test_progressbar_format_rate_calculation():
    bar = ProgressBar(range(10))
    # Manually set state to simulate progress
    # time_per_iteration is avg of steps
    bar.avg = [0.5]  # 0.5 seconds per iteration
    # Rate = 1.0 / 0.5 = 2.00
    assert bar.format_rate() == "2.00 it/s"

    bar.avg = [0.25]
    # Rate = 1.0 / 0.25 = 4.00
    assert bar.format_rate() == "4.00 it/s"

@pytest.mark.tier3
@pytest.mark.parametrize("avg_val, expected", [
    (0.1, "10.00 it/s"),
    (0.01, "100.00 it/s"),
    (2.0, "0.50 it/s"),
])
def test_progressbar_format_rate_precision(avg_val, expected):
    bar = ProgressBar(range(10))
    bar.avg = [avg_val]
    assert bar.format_rate() == expected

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
