Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to reset its progress counter and associated internal state back to zero.

=== TIER 2 (standard) ===
Implement a `clear()` method on the `ProgressBar` class in `src/click/_termui_impl.py` that resets the current position (`pos`), completed intervals (`_completed_intervals`), finished flag (`finished`), and eta states, allowing the progress bar to be restarted or reused.

=== TIER 3 (strict) ===
Add a public method `clear(self) -> None` to the `ProgressBar` class located in `src/click/_termui_impl.py`. When called, this method must set `self.pos = 0`, `self._completed_intervals = 0`, `self.finished = False`, `self.eta_known = False`, `self.current_item = None`, reset `self.start` and `self.last_eta` to the current time via `time.time()`, and clear `self.avg` to an empty list `[]`. It must also reset `self._last_line = None`. The method must return `None` and have no parameters other than `self`.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progress_bar_reset_counter():
    with click.progressbar([1, 2, 3]) as bar:
        bar.update(2)
        assert bar.pos == 2
        bar.clear()
        assert bar.pos == 0

@pytest.mark.tier2
def test_progress_bar_reuse_states():
    with click.progressbar([1, 2, 3], length=3) as bar:
        bar.update(3)
        assert bar.finished is True
        bar.clear()
        assert bar.finished is False
        assert bar.pos == 0
        assert bar._completed_intervals == 0
        assert bar.avg == []

@pytest.mark.tier3
def test_progress_bar_clear_full_strict_reset():
    with click.progressbar([10, 20], length=2) as bar:
        bar.update(2, current_item=20)
        bar.finish()
        assert bar.finished is True
        assert bar.current_item == 20
        
        res = bar.clear()
        assert res is None
        assert bar.pos == 0
        assert bar._completed_intervals == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert bar.current_item is None
        assert bar.avg == []
        assert bar._last_line is None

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
