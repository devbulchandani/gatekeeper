Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a property to the ProgressBar class that exposes the total time elapsed since the progress bar started or was entered.

=== TIER 2 (standard) ===
Add an elapsed property to the ProgressBar class in src/click/_termui_impl.py that returns a float representing the number of seconds elapsed from when the progress bar started (using self.start). It should be accessible on active and finished progress bars.

=== TIER 3 (strict) ===
Implement a public read-only property named `elapsed` on the `ProgressBar` class in `src/click/_termui_impl.py`. The property must return a `float` value calculated as `time.time() - self.start`. When accessed on a `ProgressBar` instance, it must reflect the live time difference between the current time and the instance's creation/start time. It must not modify internal state or raise exceptions when called within or outside a context manager block.

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_elapsed_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "elapsed")
    assert isinstance(bar.elapsed, float)


@pytest.mark.tier2
def test_progressbar_elapsed_active_and_finished():
    bar = click.progressbar(range(3))
    elapsed_before = bar.elapsed
    assert isinstance(elapsed_before, float)
    with bar:
        for _ in bar:
            pass
    elapsed_after = bar.elapsed
    assert isinstance(elapsed_after, float)
    assert elapsed_after >= elapsed_before


@pytest.mark.tier3
def test_progressbar_elapsed_properties():
    bar = click.progressbar(range(10))
    t1 = bar.elapsed
    t2 = bar.elapsed
    assert t2 >= t1
    assert not bar.entered
    assert isinstance(bar.elapsed, float)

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
