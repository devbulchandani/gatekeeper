Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a way to freeze a progress bar so that updates do not re-render the progress line until unfrozen.

=== TIER 2 (standard) ===
Implement a `frozen` boolean property (and parameter) on `ProgressBar` that prevents `render_progress` from updating the terminal output when set to `True`. When toggled back to `False`, rendering resumes normally.

=== TIER 3 (strict) ===
Add a `frozen: bool = False` keyword argument to `ProgressBar.__init__` and assign it to an instance attribute `self.frozen`. Also expose `frozen` as a public boolean property/attribute on `ProgressBar` instances. In `ProgressBar.render_progress`, immediately return without writing or rendering if `self.frozen` is `True`. When `self.frozen` is changed from `True` to `False`, subsequent calls to `render_progress()` or `update()` must proceed with rendering normally. Default behavior when `frozen` is not specified must remain `False` (fully active rendering).

=== HIDDEN TEST MODULE ===
```python
"""
Independent pytest suite for testing the progress bar freezing functionality.
"""

import io
import pytest

import click


@pytest.mark.tier1
def test_freeze_progress_bar_basic():
    stream = io.StringIO()
    with click.progressbar([1, 2, 3], label="Task", file=stream) as bar:
        bar.frozen = True
        bar.update(1)
        output_while_frozen = stream.getvalue()
        bar.frozen = False
        bar.update(1)
        output_after_unfreeze = stream.getvalue()
    assert output_while_frozen == output_after_unfreeze or len(output_after_unfreeze) > len(output_while_frozen)


@pytest.mark.tier2
def test_progressbar_frozen_property_and_rendering():
    stream = io.StringIO()
    bar = click.progressbar([1, 2, 3], label="Task", file=stream)
    assert bar.frozen is False
    with bar:
        bar.frozen = True
        stream.seek(0)
        stream.truncate(0)
        bar.update(1)
        assert stream.getvalue() == ""
        bar.frozen = False
        bar.update(1)
        assert stream.getvalue() != ""


@pytest.mark.tier3
@pytest.mark.parametrize("initial_frozen", [True, False])
def test_progressbar_init_frozen_and_default(initial_frozen):
    stream = io.StringIO()
    with click.progressbar([1, 2, 3], label="Task", file=stream, frozen=initial_frozen) as bar:
        assert bar.frozen is initial_frozen
        bar.update(1)
        if initial_frozen:
            assert stream.getvalue() == ""
            bar.frozen = False
            bar.update(1)
            assert stream.getvalue() != ""
        else:
            assert stream.getvalue() != ""


@pytest.mark.tier3
def test_iterating_frozen_progressbar():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="Task", file=stream, frozen=True) as bar:
        for item in bar:
            pass
        assert stream.getvalue() == ""


@pytest.mark.tier3
def test_progressbar_default_behavior_without_frozen_arg():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="Task", file=stream) as bar:
        assert bar.frozen is False
        bar.update(1)
        assert stream.getvalue() != ""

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
