Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a helper method or property to ProgressBar that formats the elapsed time since the progress bar started into a human-readable duration string.

=== TIER 2 (standard) ===
Introduce a public helper method or property named format_duration() on the ProgressBar class that returns the elapsed time formatted as a string (e.g. HH:MM:SS or including days if applicable, similar to format_eta). This allows developers to display elapsed execution time alongside or instead of remaining ETA.

=== TIER 3 (strict) ===
Add a method `format_duration(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must calculate the elapsed time as `time.time() - self.start` and format it using the exact same formatting rules as `format_eta` (i.e. returning `{d}d {h:02}:{m:02}:{s:02}` if days > 0, or `{h:02}:{m:02}:{s:02}` otherwise, using `_("d")` for the day label). It must not modify `self.start` or alter existing ETA calculation behavior.

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_duration_exists():
    with click.progressbar(range(5)) as bar:
        assert hasattr(bar, "format_duration")
        duration_str = bar.format_duration()
        assert isinstance(duration_str, str)


@pytest.mark.tier2
def test_progressbar_format_duration_output_format():
    with click.progressbar(range(5)) as bar:
        bar.start = time.time() - 5
        assert bar.format_duration() == "00:00:05"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_seconds,expected",
    [
        (5, "00:00:05"),
        (3661, "01:01:01"),
        (86400, "1d 00:00:00"),
        (90061, "1d 01:01:01"),
        (172800, "2d 00:00:00"),
    ],
)
def test_progressbar_format_duration_rules(elapsed_seconds, expected):
    with click.progressbar(range(5)) as bar:
        bar.start = time.time() - elapsed_seconds
        assert bar.format_duration() == expected
        # Ensure self.start was not modified by format_duration itself
        assert bar.start is not None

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
