Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to the progress bar implementation that allows stripping carriage return characters when rendering or finishing the progress bar.

=== TIER 2 (standard) ===
Sometimes progress bars are used in environments where carriage returns (`\r`) cause unwanted artifacts or where plain newline-separated progress updates are desired. Add a `strip_progress: bool = False` parameter to the `ProgressBar` constructor. When `strip_progress` is set to `True`, any carriage return character (`\r`) in rendered progress strings or output sequences should be stripped out.

=== TIER 3 (strict) ===
Modify the `ProgressBar.__init__` method in `src/click/_termui_impl.py` to accept an additional keyword-only or positional/keyword parameter `strip_progress: bool = False`, and store it as `self.strip_progress = strip_progress`. When `self.strip_progress` is `True`, modify `render_progress` and `render_finish` (or wherever `BEFORE_BAR` or carriage returns are written to `self.file`) such that any output text containing `\r` has the `\r` characters removed or replaced with empty strings before writing to `self.file`. When `strip_progress` is `False` (the default), existing behavior where `BEFORE_BAR` contains `\r` must be preserved exactly.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from io import StringIO

@pytest.mark.tier1
def test_progress_bar_strip_option_basic():
    stream = StringIO()
    with click.progressbar([1, 2], label="Loading", file=stream, strip_progress=True) as bar:
        for _ in bar:
            pass
    assert "\r" not in stream.getvalue()

@pytest.mark.tier2
@pytest.mark.parametrize("strip_val,expect_cr", [
    (False, True),
    (True, False),
])
def test_progress_bar_strip_behavior(strip_val, expect_cr):
    stream = StringIO()
    with click.progressbar([1, 2], label="Loading", file=stream, strip_progress=strip_val) as bar:
        for _ in bar:
            pass
    has_cr = "\r" in stream.getvalue()
    assert has_cr == expect_cr

@pytest.mark.tier3
@pytest.mark.parametrize("strip_val", [False, True])
def test_progress_bar_strict_init_and_output(strip_val):
    stream = StringIO()
    bar = click.progressbar([1], label="Test", file=stream, strip_progress=strip_val)
    assert bar.strip_progress == strip_val
    with bar as b:
        for _ in b:
            pass
    output = stream.getvalue()
    if strip_val:
        assert "\r" not in output
    else:
        assert "\r" in output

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
