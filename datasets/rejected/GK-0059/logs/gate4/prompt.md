Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to reset its progress state, including position counters, start times, and completion intervals, so it can be reused.

=== TIER 2 (standard) ===
Implement a `clear()` method on the `ProgressBar` class in `src/click/_termui_impl.py`. When called, this method should reset the internal position `pos` to 0, reset `finished` to `False`, reset `eta_known` to `False`, reset internal timing attributes (`start` and `last_eta`) to the current timestamp, and clear completed intervals and rolling averages.

=== TIER 3 (strict) ===
Add a public method `clear(self) -> None` to the `ProgressBar` class in `src/click/_termui_impl.py`. Specifically, executing `bar.clear()` must perform the following state updates: set `self.pos = 0`, set `self.finished = False`, set `self.eta_known = False`, set `self.current_item = None`, set `self._completed_intervals = 0`, reset `self.start` and `self.last_eta` to `time.time()`, and clear `self.avg` by setting it to an empty list `[]`. Calling `clear()` must not modify `self.length` or `self.iter`. If `bar.clear()` is called while the progress bar is active or finished, subsequent updates or generator iterations will treat the progress bar as if it were newly initialized at position zero.

=== HIDDEN TEST MODULE ===
```python
import pytest
import time
from click import progressbar

@pytest.mark.tier1
def test_progressbar_reset_state():
    """Test that a progress bar can be reset to its initial state."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        assert bar.pos == 5
        bar.clear()
        assert bar.pos == 0

@pytest.mark.tier2
def test_progressbar_clear_resets_attributes():
    """Test that clear() resets specific internal state attributes."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        bar.finish()
        bar.clear()
        assert bar.pos == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert bar.avg == []
        assert bar._completed_intervals == 0
        assert bar.current_item is None

@pytest.mark.tier3
def test_progressbar_clear_logic_and_reuse():
    """Test that clear() resets timing and allows reuse of the progress bar."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        old_start = bar.start
        old_last_eta = bar.last_eta
        
        # Ensure time passes for reset
        time.sleep(0.01)
        bar.clear()
        
        assert bar.start >= old_start
        assert bar.last_eta >= old_last_eta
        
        # Verify reuse
        bar.update(2)
        assert bar.pos == 2
        
@pytest.mark.tier3
def test_progressbar_clear_preserves_length_and_iter():
    """Test that clear() does not modify length or iterable."""
    items = range(5)
    with progressbar(items, length=5) as bar:
        bar.clear()
        assert bar.length == 5
        # The iterable should still be the same object
        assert bar.iter is not None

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
