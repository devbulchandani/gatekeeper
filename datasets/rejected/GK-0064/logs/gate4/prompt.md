Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a way to retrieve the elapsed time in seconds from a ProgressBar instance.

=== TIER 2 (standard) ===
Expose an elapsed property or method on the ProgressBar class that calculates and returns the number of seconds elapsed since the progress bar started or was instantiated.

=== TIER 3 (strict) ===
Add an `elapsed` property to the `ProgressBar` class in `src/click/_termui_impl.py`. The `elapsed` property must return a `float` representing the total seconds elapsed from `self.start` to the current time (`time.time()`). If the progress bar is finished or running, it calculates `time.time() - self.start`. It must not require any arguments and must be accessible as a public property on any `ProgressBar` instance.

=== HIDDEN TEST MODULE ===
```python
import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_elapsed_basic():
    with click.progressbar(range(3)) as bar:
        elapsed = bar.elapsed
        assert isinstance(elapsed, float)


@pytest.mark.tier2
def test_progressbar_elapsed_property():
    with click.progressbar(range(5)) as bar:
        val1 = bar.elapsed
        time.sleep(0.01)
        val2 = bar.elapsed
        assert val2 >= val1
        assert val1 >= 0.0


@pytest.mark.tier3
def test_progressbar_elapsed_strict():
    with click.progressbar([1, 2, 3]) as bar:
        assert hasattr(bar, "elapsed")
        start_time = bar.start
        assert isinstance(bar.elapsed, float)
        assert bar.elapsed >= 0.0
        time.sleep(0.02)
        assert bar.elapsed >= (time.time() - start_time - 0.001)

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
