Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Expose a method on ProgressBar to format the completion percentage string independently.

=== TIER 2 (standard) ===
Add a public method `format_percent(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py` that formats and returns the completion percentage string according to the progress bar's current state and rules, matching what is used in the progress line.

=== TIER 3 (strict) ===
Add the method `format_percent(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must take no arguments other than `self` and return a string representing the current percentage (e.g. `"  0%"`, `" 50%"`, `"100%"`). Specifically, it must reuse or replicate the exact logic currently implemented in `format_pct(self)`, returning `f"{int(self.pct * 100): 4}%"[1:]` or equivalent formatting logic consistent with existing percentage rendering. If `self.pct` is calculated, it respects whether the bar is finished or its current position relative to length.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_format_completion_percentage_exposed():
    with ProgressBar(range(10)) as bar:
        assert hasattr(bar, "format_percent")
        result = bar.format_percent()
        assert isinstance(result, str)

@pytest.mark.tier2
def test_format_percent_matches_state_and_rules():
    with ProgressBar(range(10)) as bar:
        assert bar.format_percent() == "  0%"
        bar.update(5)
        assert bar.format_percent() == " 50%"
        bar.update(5)
        assert bar.format_percent() == "100%"

@pytest.mark.tier3
@pytest.mark.parametrize(
    "pos, length, finished, expected",
    [
        (0, 10, False, "  0%"),
        (5, 10, False, " 50%"),
        (10, 10, False, "100%"),
        (10, 10, True, "100%"),
        (0, 100, False, "  0%"),
        (1, 100, False, "  1%"),
        (10, 100, False, " 10%"),
        (100, 100, False, "100%"),
    ],
)
def test_format_percent_boundaries_and_exact_values(pos, length, finished, expected):
    bar = ProgressBar(range(length), length=length)
    bar.pos = pos
    bar.finished = finished
    assert bar.format_percent() == expected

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
