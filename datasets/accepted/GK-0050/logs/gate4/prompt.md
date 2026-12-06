Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar to reset its progress counter, timers, and finished status so it can be reused.

=== TIER 2 (standard) ===
Provide a reset method on the ProgressBar class that resets its current position (pos), finished status, eta metrics, and start time, allowing the progress bar instance to be re-run or reused cleanly.

=== TIER 3 (strict) ===
Add a method `reset(self, length: int | None = None) -> None` to the `ProgressBar` class in `src/click/_termui_impl.py`. If a new `length` argument is provided (not `None`), update `self.length` to the new value and reinitialize `self.iter` if appropriate or reset `self.pos = 0`, `self.finished = False`, `self.eta_known = False`, `self.avg = []`, `self._completed_intervals = 0`, `self.start = self.last_eta = time.time()`, and `self.current_item = None`. If `length` is `None`, keep the existing `self.length`. Calling `reset()` must fully restore the progress bar internal state so it can be re-iterated or updated from zero.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progressbar_reset_basic():
    with click.progressbar(range(5)) as bar:
        bar.update(3)
        assert bar.pos == 3
        bar.reset()
        assert bar.pos == 0
        assert not bar.finished

@pytest.mark.tier2
def test_progressbar_reset_thorough():
    with click.progressbar(range(10)) as bar:
        bar.update(5, current_item="test")
        assert bar.pos == 5
        bar.finished = True
        bar.reset()
        assert bar.pos == 0
        assert not bar.finished
        assert bar.eta == 0.0
        assert bar.avg == []

@pytest.mark.tier3
@pytest.mark.parametrize(
    "new_length,expected_length",
    [
        (None, 10),
        (50, 50),
        (1, 1),
    ],
)
def test_progressbar_reset_strict_parameters(new_length, expected_length):
    with click.progressbar(range(10)) as bar:
        bar.update(3, current_item="item")
        if new_length is not None:
            bar.reset(length=new_length)
        else:
            bar.reset()
        assert bar.pos == 0
        assert not bar.finished
        assert bar.eta_known is False
        assert bar.avg == []
        assert bar._completed_intervals == 0
        assert bar.current_item is None
        assert bar.length == expected_length

@pytest.mark.tier3
def test_progressbar_reset_reusability():
    bar = click.progressbar(range(3))
    with bar:
        bar.update(3)
        assert bar.finished
    bar.reset()
    assert not bar.finished
    assert bar.pos == 0
    with bar:
        assert bar.pos == 0
        bar.update(3)
        assert bar.finished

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
