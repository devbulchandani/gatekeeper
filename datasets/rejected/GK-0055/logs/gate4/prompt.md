Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add support for showing the number of remaining steps in progress bars.

=== TIER 2 (standard) ===
Add a show_remaining boolean parameter to ProgressBar that, when enabled alongside a known length, appends the count of remaining items to the progress information bits.

=== TIER 3 (strict) ===
Modify the `ProgressBar.__init__` method in `src/click/_termui_impl.py` to accept a new optional keyword argument `show_remaining: bool = False`. Add a helper method `format_remaining(self) -> str` to `ProgressBar` that returns a string representation of the remaining steps (e.g. `remaining: int = self.length - self.pos` when `self.length is not None`, otherwise `""`). When `show_remaining` is True and `self.length is not None` and not `self.finished`, include `self.format_remaining()` in the rendered info bits (separated by `self.info_sep`). If `self.length` is None or `self.finished`, `format_remaining()` must return an empty string. The default behavior when `show_remaining` is not specified must preserve existing output exactly.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click.termui import progressbar
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_remaining_steps_support():
    with progressbar(range(5), show_remaining=True) as bar:
        for _ in bar:
            pass

@pytest.mark.tier2
def test_progress_bar_show_remaining_parameter():
    import io
    buf = io.StringIO()
    with progressbar(range(3), show_remaining=True, file=buf, color=False) as bar:
        for _ in bar:
            bar.update(1)
    output = buf.getvalue()
    assert "2" in output or "1" in output or "0" in output

@pytest.mark.tier3
@pytest.mark.parametrize(
    "show_remaining,length,finished,expected_empty",
    [
        (False, 5, False, True),
        (True, None, False, True),
        (True, 5, True, True),
    ],
)
def test_format_remaining_empty_conditions(show_remaining, length, finished, expected_empty):
    bar = ProgressBar(range(5) if length is not None else None, length=length, show_remaining=show_remaining)
    bar.finished = finished
    assert bar.format_remaining() == ""

@pytest.mark.tier3
def test_format_remaining_active():
    bar = ProgressBar(range(10), length=10, show_remaining=True)
    bar.pos = 3
    assert bar.format_remaining() == "7"

@pytest.mark.tier3
def test_progressbar_default_show_remaining():
    bar = ProgressBar(range(5))
    assert bar.show_remaining is False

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
