Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Allow ProgressBar to optionally strip ANSI color codes from its rendered output and label strings.

=== TIER 2 (standard) ===
Add an optional keyword parameter `strip_ansi: bool | None = None` to the `ProgressBar` class constructor. When `strip_ansi` is True, any ANSI color or style escape sequences in the rendered progress line and label are removed before writing to the output stream. If `strip_ansi` is None (the default), ANSI codes are preserved or stripped according to the stream's color settings or TTY status.

=== TIER 3 (strict) ===
Modify the `ProgressBar.__init__` method in `src/click/_termui_impl.py` to accept a new keyword argument `strip_ansi: bool | None = None`. Store this parameter on the instance as `self.strip_ansi`. In `ProgressBar.render_progress`, `ProgressBar.format_progress_line`, or wherever output or labels are prepared/written, if `self.strip_ansi` is True, invoke `strip_ansi(text)` on the resulting line or label strings before writing them to `self.file`. If `self.strip_ansi` is False or None, preserve ANSI sequences as per existing logic. If `self.strip_ansi` is True, it must take precedence over autodetection and force stripping of all ANSI sequences from the progress output.

=== HIDDEN TEST MODULE ===
```python
import io
import pytest
import click


@pytest.mark.tier1
def test_progressbar_strip_ansi_basic():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="\033[31mError\033[0m", file=stream, strip_ansi=True, length=2) as bar:
        for _ in bar:
            pass
    output = stream.getvalue()
    assert "\033" not in output


@pytest.mark.tier2
@pytest.mark.parametrize(
    "strip_ansi_val,expected_has_ansi",
    [
        (True, False),
        (False, True),
    ],
)
def test_progressbar_strip_ansi_parameter_options(strip_ansi_val, expected_has_ansi):
    stream = io.StringIO()
    with click.progressbar([1], label="\033[32mOK\033[0m", file=stream, strip_ansi=strip_ansi_val, length=1) as bar:
        for _ in bar:
            pass
    output = stream.getvalue()
    has_ansi = "\033" in output
    assert has_ansi == expected_has_ansi


@pytest.mark.tier3
def test_progressbar_strip_ansi_default_none():
    stream = io.StringIO()
    with click.progressbar([1], label="\033[33mWarn\033[0m", file=stream, strip_ansi=None, length=1) as bar:
        for _ in bar:
            pass
    # By default (None) on StringIO (non-tty), ANSI codes in labels are stripped by standard click behavior or handled, but let's check instantiation and attribute storage.
    assert hasattr(bar, "strip_ansi")
    assert bar.strip_ansi is None


@pytest.mark.tier3
def test_progressbar_strip_ansi_attribute_stored():
    bar = click.progressbar([1], strip_ansi=True, length=1)
    assert bar.strip_ansi is True

    bar_false = click.progressbar([1], strip_ansi=False, length=1)
    assert bar_false.strip_ansi is False

    bar_default = click.progressbar([1], length=1)
    assert bar_default.strip_ansi is None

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
