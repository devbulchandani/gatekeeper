Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to the progress bar to check whether it has finished running.

=== TIER 2 (standard) ===
Implement a public method `is_finished()` on the `ProgressBar` class in `src/click/_termui_impl.py` that returns a boolean indicating whether the progress bar has completed its iteration or reached its final state.

=== TIER 3 (strict) ===
Add a method `is_finished(self) -> bool` to the `ProgressBar` class in `src/click/_termui_impl.py`. The method must return `True` if `self.finished` is `True` or if `self.length` is not `None` and `self.pos >= self.length`, and `False` otherwise, without altering existing attributes or side effects.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progress_bar_finished_method_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "is_finished")

@pytest.mark.tier2
def test_is_finished_initial_state():
    bar = click.progressbar(range(5))
    assert bar.is_finished() is False

@pytest.mark.tier2
def test_is_finished_after_finish():
    bar = click.progressbar(range(5))
    bar.finish()
    assert bar.is_finished() is True

@pytest.mark.tier3
def test_is_finished_when_length_reached():
    bar = click.progressbar(range(2), length=2)
    with bar:
        bar.update(2)
    assert bar.is_finished() is True

@pytest.mark.tier3
def test_is_finished_when_not_reached():
    bar = click.progressbar(range(5), length=5)
    with bar:
        bar.update(1)
    assert bar.is_finished() is False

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
