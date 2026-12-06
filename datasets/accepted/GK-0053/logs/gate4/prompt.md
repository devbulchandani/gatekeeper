Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to format and return the elapsed time spent since the progress bar started.

=== TIER 2 (standard) ===
Implement a public `format_elapsed` method on the `ProgressBar` class in `src/click/_termui_impl.py`. This method should compute the total elapsed time from the start of the progress bar (`self.start`) to the current time (`time.time()`), format it similarly to ETA or in standard time representation (hours, minutes, seconds), and return it as a string.

=== TIER 3 (strict) ===
Add a public method `format_elapsed(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate elapsed seconds as `time.time() - self.start` (if `self.start` is set, or 0.0 otherwise). It must format the duration into a string representation in the format `HH:MM:SS` for durations under 24 hours, or include days as `{d}d {h:02}:{m:02}:{s:02}` if the duration exceeds 24 hours, matching the formatting conventions used by `format_eta`. The method must return this formatted string without side effects on internal state or rendering.

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_basic():
    with click.progressbar(range(10)) as bar:
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert len(elapsed) > 0


@pytest.mark.tier2
def test_progressbar_format_elapsed_duration():
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - 5
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert "00:00:" in elapsed


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_offset,expected_pattern",
    [
        (5, "00:00:05"),
        (3600, "01:00:00"),
        (86400 + 5, "1d 00:00:05"),
    ],
)
def test_progressbar_format_elapsed_strict_formatting(elapsed_offset, expected_pattern):
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - elapsed_offset
        res = bar.format_elapsed()
        assert res == expected_pattern


@pytest.mark.tier3
def test_progressbar_format_elapsed_no_side_effects():
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - 10
        pos_before = bar.pos
        finished_before = bar.finished
        res1 = bar.format_elapsed()
        assert bar.pos == pos_before
        assert bar.finished == finished_before
        res2 = bar.format_elapsed()
        assert res1 == res2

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
