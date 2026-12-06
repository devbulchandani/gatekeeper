Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a way to retrieve the total elapsed time in seconds from a progress bar instance.

=== TIER 2 (standard) ===
Expose a new public method or property on the `ProgressBar` class in `src/click/_termui_impl.py` that calculates and returns the total elapsed time in seconds from the start of the progress bar.

=== TIER 3 (strict) ===
Add a method `elapsed(self) -> float` (or a property or method returning float) to the `ProgressBar` class in `src/click/_termui_impl.py`. It must return the difference between the current time (`time.time()`) and the progress bar's `start` time attribute as a floating point number representing seconds elapsed since creation or initialization.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progress_bar_elapsed_time_basic():
    with click.progressbar([1, 2, 3]) as bar:
        elapsed = bar.elapsed()
        assert isinstance(elapsed, float)
        assert elapsed >= 0.0

@pytest.mark.tier2
def test_progress_bar_elapsed_method_or_property():
    with click.progressbar([1, 2, 3]) as bar:
        if callable(bar.elapsed):
            val = bar.elapsed()
        else:
            val = bar.elapsed
        assert isinstance(val, float)
        assert val >= 0.0

@pytest.mark.tier3
def test_progress_bar_elapsed_signature_and_behavior():
    with click.progressbar([1, 2, 3]) as bar:
        elapsed_1 = bar.elapsed()
        assert isinstance(elapsed_1, float)
        assert elapsed_1 >= 0.0
        bar.update(1)
        elapsed_2 = bar.elapsed()
        assert isinstance(elapsed_2, float)
        assert elapsed_2 >= elapsed_1
    
    # Test elapsed time remains accessible after finish
    elapsed_finished = bar.elapsed()
    assert isinstance(elapsed_finished, float)
    assert elapsed_finished >= elapsed_2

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
