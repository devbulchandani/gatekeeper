Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a format_eta method to ProgressBar to format the remaining estimated time into a human-readable string.

=== TIER 2 (standard) ===
Implement a public `format_eta(self) -> str` method on the `ProgressBar` class in `src/click/_termui_impl.py`. When the ETA is known and valid, it should format the remaining seconds into a string representation matching Click's existing ETA rendering logic.

=== TIER 3 (strict) ===
Add the method `format_eta(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. If `self.eta_known` is True, it converts `self.eta` into seconds, minutes, hours, and days, returning a formatted string using the exact existing format rules used inside `ProgressBar.format_progress_line()` (e.g. `HH:MM:SS` or `{d}d {h:02}:{m:02}:{s:02}`). If `self.eta_known` is False or ETA is not available, it returns an empty string `""`.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_format_eta_exists():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_eta")
    assert callable(bar.format_eta)
    res = bar.format_eta()
    assert isinstance(res, str)

@pytest.mark.tier2
def test_format_eta_known_and_unknown():
    bar = ProgressBar([1, 2, 3])
    bar.eta_known = False
    assert bar.format_eta() == ""

    bar.eta_known = True
    bar.avg = [5.0]
    bar.pos = 0
    bar.length = 3
    # Should return a formatted time string like HH:MM:SS
    eta_str = bar.format_eta()
    assert isinstance(eta_str, str)
    assert len(eta_str) >= 8

@pytest.mark.tier3
@pytest.mark.parametrize(
    ("eta_val", "eta_known", "expected_substr"),
    [
        (10.0, False, ""),
        (3661.0, True, "01:01:01"),
        (90061.0, True, "1d 01:01:01"),
    ],
)
def test_format_eta_exact_rules(eta_val, eta_known, expected_substr):
    bar = ProgressBar([1, 2, 3], length=10)
    bar.eta_known = eta_known
    bar.finished = False
    if eta_known:
        # Directly mock or set internal avg/pos/length such that eta property computes to eta_val
        # Since eta property is time_per_iteration * (length - pos), we can set avg and pos/length
        bar.avg = [eta_val / (10 - 0)]
        bar.pos = 0
        bar.length = 10
    
    res = bar.format_eta()
    if not eta_known:
        assert res == ""
    else:
        assert expected_substr in res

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
