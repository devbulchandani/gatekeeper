Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar that clears the currently rendered progress line from the output file.

=== TIER 2 (standard) ===
Implement a public method `strip` on the `ProgressBar` class in `src/click/_termui_impl.py`. When called, it should clear the current progress line and reset internal line tracking so that subsequent renders start fresh, while respecting whether the progress bar is hidden or connected to a TTY.

=== TIER 3 (strict) ===
Add a method `strip(self) -> None` to the `ProgressBar` class located in `src/click/_termui_impl.py`. If `self.hidden` is True or `not self._is_atty`, the method should return immediately without performing any action. Otherwise, it should write an escape sequence / spaces to erase the current progress bar line from `self.file` using carriage return and clearing mechanisms matching `render_finish` or `render_progress`, reset `self._last_line` to `None`, and flush `self.file`.

=== HIDDEN TEST MODULE ===
```python
import io
import pytest
import click


@pytest.mark.tier1
def test_progressbar_clear_rendered_line():
    stream = io.StringIO()
    with click.progressbar(range(3), label="Loading", file=stream) as bar:
        bar.update(1)
        bar.strip()
        assert stream.getvalue() != ""


@pytest.mark.tier2
def test_progressbar_strip_method_public():
    stream = io.StringIO()
    bar = click.progressbar(range(3), label="Loading", file=stream)
    assert hasattr(bar, "strip")
    assert callable(bar.strip)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "hidden, is_atty, expect_written",
    [
        (True, True, False),
        (False, False, False),
        (False, True, True),
    ],
)
def test_progressbar_strip_behavior_matrix(hidden, is_atty, expect_written):
    stream = io.StringIO()
    bar = click.progressbar(
        range(3), label="Loading", file=stream, hidden=hidden
    )
    bar._is_atty = is_atty
    bar.entered = True
    bar._last_line = "some previous line"
    
    stream.seek(0)
    stream.truncate(0)
    
    bar.strip()
    
    if expect_written:
        assert stream.getvalue() != ""
        assert bar._last_line is None
    else:
        assert stream.getvalue() == ""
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
