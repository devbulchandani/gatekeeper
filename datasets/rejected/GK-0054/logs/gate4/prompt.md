Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to format and return the elapsed time since the progress bar started running.

=== TIER 2 (standard) ===
Implement a `format_elapsed(self) -> str` method on the `ProgressBar` class in `src/click/_termui_impl.py`. This method should format the total elapsed time from `self.start` to the current time (`time.time()`) as a string similar to the ETA formatting, supporting hours, minutes, and seconds.

=== TIER 3 (strict) ===
Add the public method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method computes the elapsed seconds as `time.time() - self.start`. If the elapsed duration is 1 hour or more (i.e. `t >= 3600` or days > 0 / hours > 0), format it as `{d}d {h:02}:{m:02}:{s:02}` where `d` is days, `h` is hours, `m` is minutes, and `s` is seconds, using `_("d")` for the day label if days > 0, or simply `{hours:02}:{minutes:02}:{seconds:02}` when under an hour, matching the time components layout of `format_eta()`. Specifically, compute total integer seconds `t = int(time.time() - self.start)`, extract `seconds = t % 60`, `t //= 60`, `minutes = t % 60`, `t //= 60`, `hours = t % 24`, `t //= 24` (days). If `t > 0` (days > 0), return `"{d}{day_label} {h:02}:{m:02}:{s:02}"`, otherwise return `f"{hours:02}:{minutes:02}:{seconds:02}"`. No arguments are accepted besides `self`.

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_exists():
    bar = click.progressbar(range(10))
    assert hasattr(bar, "format_elapsed")
    elapsed = bar.format_elapsed()
    assert isinstance(elapsed, str)


@pytest.mark.tier2
def test_progressbar_format_elapsed_short():
    bar = click.progressbar(range(10))
    elapsed = bar.format_elapsed()
    assert elapsed == "00:00:00"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "seconds_offset,expected_format",
    [
        (0, "00:00:00"),
        (59, "00:00:59"),
        (65, "00:01:05"),
        (3661, "01:01:01"),
        (86400, "1d 00:00:00"),
        (90061, "1d 10:01:01"),
    ],
)
def test_progressbar_format_elapsed_boundaries(seconds_offset, expected_format):
    bar = click.progressbar(range(10))
    bar.start = time.time() - seconds_offset
    assert bar.format_elapsed() == expected_format


@pytest.mark.tier3
def test_progressbar_existing_methods_unaffected():
    bar = click.progressbar(range(10), label="test")
    assert bar.format_eta() == ""
    assert isinstance(bar.format_progress_line(), str)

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
