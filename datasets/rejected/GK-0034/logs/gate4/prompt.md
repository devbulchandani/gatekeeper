Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar that allows resetting its current position and finished state back to the initial values.

=== TIER 2 (standard) ===
Users frequently want to reuse progress bar instances or restart a progress sequence without re-instantiating the object. Add a `clear` or `reset` method on the `ProgressBar` class in `src/click/_termui_impl.py` that resets `pos` to 0, sets `finished` to False, clears timing/eta averages, and resets completion intervals so it can be iterated or updated again.

=== TIER 3 (strict) ===
Add a public method named `reset()` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method signature must be `def reset(self) -> None:`. When called, it must set `self.pos = 0`, `self.finished = False`, `self.eta_known = False`, `self.current_item = None`, `self._completed_intervals = 0`, clear `self.avg` (set it to an empty list `[]`), and update `self.start = self.last_eta = time.time()`. It must also reset `self._last_line = None` so that progress rendering correctly redraws upon subsequent updates. Calling `reset()` on an active progress bar must successfully re-initialize its tracking attributes for reuse.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progressbar_reset_existence():
    with click.progressbar(range(5)) as bar:
        assert hasattr(bar, "reset")
        bar.reset()

@pytest.mark.tier2
def test_progressbar_reuse_after_reset(runner):
    @click.command()
    def cli():
        with click.progressbar(range(3)) as bar:
            for _ in bar:
                pass
            bar.reset()
            for _ in bar:
                pass
    result = runner.invoke(cli)
    assert result.exit_code == 0

@pytest.mark.tier3
def test_progressbar_reset_attributes_and_signature():
    bar = click.progressbar(range(5))
    assert callable(bar.reset)
    bar.pos = 3
    bar.finished = True
    bar.eta_known = True
    bar.current_item = 2
    bar._completed_intervals = 2
    bar.avg = [1.0, 2.0]
    
    bar.reset()
    
    assert bar.pos == 0
    assert bar.finished is False
    assert bar.eta_known is False
    assert bar.current_item is None
    assert bar._completed_intervals == 0
    assert bar.avg == []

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
