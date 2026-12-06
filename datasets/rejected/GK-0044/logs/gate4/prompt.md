Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a new method to ProgressBar that formats the remaining time or items left in the progress bar.

=== TIER 2 (standard) ===
Implement a `format_remaining` method on the `ProgressBar` class that computes and returns a formatted string representing either the estimated time remaining or the number of remaining steps/items depending on whether a length is known and progress has started. If the bar is finished or has no length, return an empty string or standard representation.

=== TIER 3 (strict) ===
Add a public method `format_remaining(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. When `self.finished` is True or `self.length` is None, the method must return `""`. Otherwise, if `self.eta_known` is True and `self.eta` > 0, it must return the formatted string representation of the remaining time using the same formatting logic as `format_eta()`. If `self.eta_known` is False or `self.eta` <= 0 (e.g. before enough iterations have occurred to estimate time), it may return an empty string or formatted item count string (`str(self.length - self.pos)`). Specifically, if `self.eta_known` is True, it returns `self.format_eta()`, and otherwise returns `str(self.length - self.pos)` if `self.length is not None` else `""`.

=== HIDDEN TEST MODULE ===
```python
import pytest
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_format_remaining_basic():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_remaining")
    assert isinstance(bar.format_remaining(), str)

@pytest.mark.tier2
@pytest.mark.parametrize(
    "length, finished, pos, expected_empty",
    [
        (None, False, 0, True),
        (3, True, 3, True),
    ],
)
def test_progress_bar_format_remaining_empty_cases(length, finished, pos, expected_empty):
    bar = ProgressBar(None, length=length)
    bar.finished = finished
    bar.pos = pos
    res = bar.format_remaining()
    if expected_empty:
        assert res == ""

@pytest.mark.tier3
@pytest.mark.parametrize(
    "length, finished, eta_known, eta_val, pos, expected",
    [
        (3, True, False, 0.0, 0, ""),
        (None, False, False, 0.0, 0, ""),
        (10, False, True, 45.0, 2, "00:00:45"),
        (10, False, False, 0.0, 3, "7"),
    ],
)
def test_progress_bar_format_remaining_strict(length, finished, eta_known, eta_val, pos, expected):
    bar = ProgressBar(None, length=length)
    bar.finished = finished
    bar.eta_known = eta_known
    bar.pos = pos
    if eta_known:
        bar.avg = [eta_val / (length - pos)] if (length - pos) > 0 else [0.0]
    res = bar.format_remaining()
    assert res == expected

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
