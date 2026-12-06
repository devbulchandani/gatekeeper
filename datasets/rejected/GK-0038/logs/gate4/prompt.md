Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a way to format the elapsed time of a ProgressBar as a human-readable duration string.

=== TIER 2 (standard) ===
Implement a public helper method or property on the ProgressBar class named `format_elapsed` that returns a formatted string representation of the total elapsed time since the progress bar started, matching the time formatting style used by ETA.

=== TIER 3 (strict) ===
Add a method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must compute the total elapsed time from `self.start` to the current time (`time.time()`), and format it as `HH:MM:SS` or `d [day_label] HH:MM:SS` when days > 0, following the exact same formatting rules and localized day label as `format_eta()`. If called before the progress bar is active or when elapsed is zero, it should format accordingly (e.g., `00:00:00`).

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click
from click.termui import progressbar

@pytest.mark.tier1
def test_progressbar_elapsed_time_formatting():
    with progressbar(range(5)) as bar:
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert len(elapsed) > 0

@pytest.mark.tier2
def test_progressbar_format_elapsed_helper():
    with progressbar(range(5)) as bar:
        assert hasattr(bar, "format_elapsed")
        res = bar.format_elapsed()
        assert isinstance(res, str)
        assert "00:00:0" in res

@pytest.mark.tier3
def test_progressbar_format_elapsed_boundaries_and_values(monkeypatch):
    with progressbar(range(10), length=10) as bar:
        # Test initial zero elapsed time
        monkeypatch.setattr(time, "time", lambda: bar.start)
        assert bar.format_elapsed() == "00:00:00"

        # Test elapsed time within same hour (e.g. 65 seconds -> 00:01:05)
        monkeypatch.setattr(time, "time", lambda: bar.start + 65)
        assert bar.format_elapsed() == "00:01:05"

        # Test elapsed time spanning multiple hours (e.g. 3661 seconds -> 01:01:01)
        monkeypatch.setattr(time, "time", lambda: bar.start + 3661)
        assert bar.format_elapsed() == "01:01:01"

        # Test elapsed time spanning days (> 24 hours, e.g. 90061 seconds -> 1d 01:01:01)
        monkeypatch.setattr(time, "time", lambda: bar.start + 90061)
        assert bar.format_elapsed() == "1d 01:01:01"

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
