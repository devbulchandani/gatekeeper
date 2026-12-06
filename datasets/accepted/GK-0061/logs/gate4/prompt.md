Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to format the current iteration rate as items per second.

=== TIER 2 (standard) ===
Implement a `format_rate(self) -> str` method on `ProgressBar` in `src/click/_termui_impl.py` that computes the average iterations per second based on elapsed time and current position, returning a formatted string representing the speed (e.g., '10.5it/s' or similar standard format), or an empty string if no progress has been made or time per iteration is zero.

=== TIER 3 (strict) ===
Add public method `format_rate(self) -> str` to class `ProgressBar` in `src/click/_termui_impl.py`. The method must check `self.time_per_iteration` (or compute `1.0 / self.time_per_iteration` if `self.time_per_iteration > 0`). If `self.time_per_iteration` is 0.0 or `self.pos` is 0, it must return an empty string `""`. Otherwise, it should calculate the rate as items per second and return a string formatted as `f"{rate:.1f}it/s"` (or equivalent fixed/float formatting with one decimal place and the suffix `it/s`). No new parameters are introduced to existing methods.

=== HIDDEN TEST MODULE ===
```python
import pytest
import time
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_format_rate_exists_tier1():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_rate")
    assert callable(bar.format_rate)

@pytest.mark.tier2
def test_progressbar_format_rate_empty_or_string_tier2():
    bar = ProgressBar([1, 2, 3])
    # Before any progress / time per iteration zero, should return empty string
    assert bar.format_rate() == ""
    
    # Simulate some progress and elapsed time
    bar.pos = 5
    bar.avg = [0.1]
    rate_str = bar.format_rate()
    assert isinstance(rate_str, str)
    if rate_str:
        assert rate_str.endswith("it/s")

@pytest.mark.tier3
def test_progressbar_format_rate_boundaries_and_formatting_tier3():
    # Boundary: pos is 0
    bar1 = ProgressBar([1, 2, 3])
    bar1.pos = 0
    bar1.avg = [0.5]
    assert bar1.format_rate() == ""

    # Boundary: time_per_iteration is 0.0
    bar2 = ProgressBar([1, 2, 3])
    bar2.pos = 5
    bar2.avg = [0.0]
    assert bar2.format_rate() == ""

    # Non-zero pos and non-zero time_per_iteration
    bar3 = ProgressBar([1, 2, 3])
    bar3.pos = 10
    bar3.avg = [0.2] # time_per_iteration = 0.2 -> rate = 1.0 / 0.2 = 5.0
    assert bar3.format_rate() == "5.0it/s"

    bar4 = ProgressBar([1, 2, 3])
    bar4.pos = 2
    bar4.avg = [0.1] # time_per_iteration = 0.1 -> rate = 1.0 / 0.1 = 10.0
    assert bar4.format_rate() == "10.0it/s"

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
