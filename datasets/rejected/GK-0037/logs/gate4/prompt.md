Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to reset the progress bar back to its initial position and unfinished state.

=== TIER 2 (standard) ===
Implement a public `reset()` method on the `ProgressBar` class in `src/click/_termui_impl.py`. When called, it should reset the internal position `pos` to 0, clear any completion intervals and rolling averages, and set `finished` back to `False` so the progress bar can be reused or restarted.

=== TIER 3 (strict) ===
Add a public method `reset(self) -> None` to the `ProgressBar` class defined in `src/click/_termui_impl.py`. The method must set `self.pos = 0`, `self.finished = False`, `self.eta_known = False`, `self.current_item = None`, `self._completed_intervals = 0`, `self.avg = []`, and reset `self.start = self.last_eta = time.time()`. If called on an active progress bar instance, subsequent calls to update or iteration will treat the bar as if it has just been initialized at position 0.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click


@pytest.mark.tier1
def test_progress_bar_reset_basic():
    bar = click.progressbar(range(10))
    bar.pos = 5
    bar.finished = True
    bar.reset()
    assert bar.pos == 0
    assert not bar.finished


@pytest.mark.tier2
def test_progress_bar_reset_clears_metrics():
    bar = click.progressbar(range(10))
    bar.pos = 5
    bar.finished = True
    bar._completed_intervals = 3
    bar.avg = [0.1, 0.2]
    bar.reset()
    assert bar.pos == 0
    assert not bar.finished
    assert bar._completed_intervals == 0
    assert bar.avg == []


@pytest.mark.tier3
def test_progress_bar_reset_full_attributes():
    bar = click.progressbar(range(10))
    bar.pos = 8
    bar.finished = True
    bar.eta_known = True
    bar.current_item = 5
    bar._completed_intervals = 2
    bar.avg = [0.5]
    
    bar.reset()
    
    assert bar.pos == 0
    assert bar.finished is False
    assert bar.eta_known is False
    assert bar.current_item is None
    assert bar._completed_intervals == 0
    assert bar.avg == []
    assert isinstance(bar.start, float)
    assert isinstance(bar.last_eta, float)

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
