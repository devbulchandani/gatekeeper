Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a property or method to the ProgressBar class to track the peak or maximum rendering width reached during progress rendering.

=== TIER 2 (standard) ===
Enhance ProgressBar so that it records the maximum width or maximum line length encountered during its lifecycle or rendering, exposing it via a public read-only property or method named peak_width.

=== TIER 3 (strict) ===
Add a public property named `peak_width` to the `ProgressBar` class in `src/click/_termui_impl.py`. The `peak_width` property must return an integer representing the maximum line length (`term_len(line)`) or maximum `max_width` seen by the progress bar instance during its rendering lifecycle. If the progress bar has not been rendered yet or has no width/content, `peak_width` should return 0 or the initial `max_width` if set.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click._termui_impl import ProgressBar


@pytest.mark.tier1
def test_progress_bar_peak_width_basic():
    with ProgressBar(iterable=range(5), label="test") as bar:
        assert hasattr(bar, "peak_width")
        assert isinstance(bar.peak_width, int)


@pytest.mark.tier2
def test_progress_bar_peak_width_lifecycle():
    with ProgressBar(iterable=range(5), label="short") as bar:
        initial_peak = bar.peak_width
        bar.update(1)
        assert bar.peak_width >= initial_peak


@pytest.mark.tier3
def test_progress_bar_peak_width_strict_properties():
    bar = ProgressBar(iterable=range(10), label="a" * 50)
    assert bar.peak_width == 0
    
    with bar:
        assert bar.peak_width >= 50
        current = bar.peak_width
        bar.label = "b" * 100
        bar.render_progress()
        assert bar.peak_width >= 100
        assert bar.peak_width >= current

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
