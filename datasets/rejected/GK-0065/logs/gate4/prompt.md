Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to format and return the remaining time duration as a human-readable string.

=== TIER 2 (standard) ===
Implement a public method `format_remaining()` on the `ProgressBar` class in `src/click/_termui_impl.py` that computes and returns the formatted remaining duration string using the known ETA, mirroring the style of `format_eta()`. If the ETA is not known or the progress bar is finished, it should return an empty string.

=== TIER 3 (strict) ===
Add a method `format_remaining(self) -> str` to the `ProgressBar` class in `src/click/_termui_impl.py`. When `self.eta_known` is True and `not self.finished`, it must return the formatted string representation of the remaining time in seconds or hours/minutes/seconds format (identical to the time formatting logic used inside `format_eta()`). If `self.eta_known` is False or `self.finished` is True, it must return an empty string `""`. The method must take no additional arguments besides `self` and rely on existing internal attributes like `self.eta`, `self.eta_known`, and `self.finished`.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progressbar_format_remaining_basic():
    bar = click.progressbar(range(10), length=10)
    assert hasattr(bar, "format_remaining")
    res = bar.format_remaining()
    assert isinstance(res, str)

@pytest.mark.tier2
def test_progressbar_format_remaining_states():
    bar = click.progressbar(range(10), length=10)
    # When eta_known is False or finished is True, should return empty string
    bar.eta_known = False
    bar.finished = False
    assert bar.format_remaining() == ""

    bar.eta_known = True
    bar.finished = True
    assert bar.format_remaining() == ""

@pytest.mark.tier3
@pytest.mark.parametrize(
    "eta_known, finished, expected_empty",
    [
        (False, False, True),
        (False, True, True),
        (True, True, True),
    ],
)
def test_progressbar_format_remaining_edge_cases(eta_known, finished, expected_empty):
    bar = click.progressbar(range(10), length=10)
    bar.eta_known = eta_known
    bar.finished = finished
    res = bar.format_remaining()
    if expected_empty:
        assert res == ""

@pytest.mark.tier3
def test_progressbar_format_remaining_active():
    bar = click.progressbar(range(10), length=10)
    bar.eta_known = True
    bar.finished = False
    # Artificially set avg and pos to simulate known ETA
    bar.avg = [1.0]
    bar.pos = 5
    res = bar.format_remaining()
    assert isinstance(res, str)
    assert len(res) > 0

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
