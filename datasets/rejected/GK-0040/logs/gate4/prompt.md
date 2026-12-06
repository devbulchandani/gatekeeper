Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar that formats the total elapsed time since the progress bar started.

=== TIER 2 (standard) ===
Add a public `format_elapsed` method to the `ProgressBar` class in `src/click/_termui_impl.py`. This method should return the elapsed time formatted as a string (such as HH:MM:SS or including days if applicable), consistent with how ETA formatting is performed.

=== TIER 3 (strict) ===
Add a method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate the total elapsed time using `time.time() - self.start` and format it using the same time breakdown as `format_eta` (i.e., supporting days, hours, minutes, and seconds formatted with leading zeros for hours, minutes, and seconds as `{hours:02}:{minutes:02}:{seconds:02}` or `{d}d {h:02}:{m:02}:{s:02}`). Calling `format_elapsed()` on an active `ProgressBar` instance should return the accumulated time as a string without modifying internal progress states.

=== HIDDEN TEST MODULE ===
```python
import time
from unittest import mock
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "format_elapsed")
    assert callable(bar.format_elapsed)


@pytest.mark.tier2
def test_progressbar_format_elapsed_string_format():
    bar = click.progressbar(range(5))
    bar.start = time.time() - 65  # 1 minute and 5 seconds elapsed
    res = bar.format_elapsed()
    assert isinstance(res, str)
    assert res == "00:01:05"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_seconds, expected",
    [
        (0, "00:00:00"),
        (5, "00:00:05"),
        (65, "00:01:05"),
        (3665, "01:01:05"),
        (90065, "1d 01:01:05"),
    ],
)
def test_progressbar_format_elapsed_breakdown(elapsed_seconds, expected):
    bar = click.progressbar(range(5))
    bar.start = time.time() - elapsed_seconds
    assert bar.format_elapsed() == expected


@pytest.mark.tier3
def test_progressbar_format_elapsed_does_not_modify_state():
    bar = click.progressbar(range(10), length=10)
    bar.start = time.time() - 10
    pos_before = bar.pos
    finished_before = bar.finished
    eta_before = bar.eta
    
    res1 = bar.format_elapsed()
    res2 = bar.format_elapsed()
    
    assert res1 == res2
    assert bar.pos == pos_before
    assert bar.finished == finished_before
    assert bar.eta == eta_before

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
