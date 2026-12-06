Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to return a nicely formatted string of the elapsed time since the progress bar started.

=== TIER 2 (standard) ===
Extend the ProgressBar class in click._termui_impl with a new public method `format_elapsed` that computes the total elapsed time since initialization and formats it into a human-readable string (similar to `format_eta`).

=== TIER 3 (strict) ===
Add a public method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate the total elapsed time in seconds as `time.time() - self.start` (or `0.0` if not started, though `ProgressBar` initializes `self.start` upon creation), format it similarly to `format_eta` into a string representation in `HH:MM:SS` format (or `d[d] H:MM:SS` if days > 0), and return it. If the elapsed duration is zero or less, it should return `"00:00:00"` or format accordingly.

=== HIDDEN TEST MODULE ===
```python
import pytest
import time
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_basic():
    bar = click.progressbar(range(10))
    assert hasattr(bar, "format_elapsed")
    elapsed = bar.format_elapsed()
    assert isinstance(elapsed, str)
    assert len(elapsed) > 0


@pytest.mark.tier2
def test_progressbar_format_elapsed_method():
    bar = click.progressbar(range(10))
    result = bar.format_elapsed()
    assert isinstance(result, str)
    assert "00:00:0" in result or "00:00:" in result


@pytest.mark.tier3
def test_progressbar_format_elapsed_timing_and_formatting(monkeypatch):
    bar = click.progressbar(range(10))
    # Test initial zero/low elapsed
    assert bar.format_elapsed() == "00:00:00"

    # Test simulated elapsed time for hours/minutes/seconds (e.g. 3661 seconds = 01:01:01)
    original_start = bar.start
    monkeypatch.setattr(time, "time", lambda: original_start + 3661)
    assert bar.format_elapsed() == "01:01:01"

    # Test days formatting when elapsed > 86400 seconds (e.g., 1 day, 2 hours, 3 minutes, 4 seconds)
    monkeypatch.setattr(time, "time", lambda: original_start + 86400 + 7384)
    assert bar.format_elapsed() == "1d 02:03:04"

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
