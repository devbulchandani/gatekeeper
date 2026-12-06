Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add support for customizing the percentage decimal precision displayed by progress bars.

=== TIER 2 (standard) ===
Enhance the ProgressBar class to accept a configuration option or method parameter specifying decimal places for percentage rendering, while maintaining standard whole-number integer percentage formatting by default.

=== TIER 3 (strict) ===
Add an optional keyword argument `percent_format` or `show_percent` modifier, or specifically add a `pct_digits` integer parameter (defaulting to 0) to `ProgressBar.__init__`. When `pct_digits` is greater than 0, `ProgressBar.format_pct()` must format the percentage as a float string with the specified number of decimal places (e.g., `54.2%` for 1 digit when `pct = 0.542`). If `pct_digits` is 0, preserve exact existing integer formatting behavior (e.g., ` 54%`).

=== HIDDEN TEST MODULE ===
```python
import pytest
import click

@pytest.mark.tier1
def test_progress_bar_customizing_percentage_precision_basic():
    bar = click.progressbar(range(10), length=10)
    bar.pos = 5
    # Tier 1 specifies customizing percentage decimal precision displayed by progress bars.
    # We verify that format_pct is callable and returns a percentage string.
    assert "%" in bar.format_pct()

@pytest.mark.tier2
def test_progress_bar_pct_digits_configuration():
    # Tier 2 specifies enhancing ProgressBar to accept configuration for decimal places while maintaining integer by default.
    bar_default = click.progressbar(range(10), length=10)
    bar_default.pos = 5
    assert bar_default.format_pct().strip() == "50%"

    bar_custom = click.progressbar(range(10), length=10, pct_digits=1)
    bar_custom.pos = 5
    assert bar_custom.format_pct().strip() == "50.0%"

@pytest.mark.tier3
@pytest.mark.parametrize(
    "pct_digits,pos,length,expected",
    [
        (0, 5, 10, " 50%"),
        (1, 5, 10, " 50.0%"),
        (2, 5, 10, " 50.00%"),
    ],
)
def test_progress_bar_pct_digits_strict(pct_digits, pos, length, expected):
    bar = click.progressbar(range(length), length=length, pct_digits=pct_digits)
    bar.pos = pos
    assert bar.format_pct() == expected

@pytest.mark.tier3
def test_progress_bar_pct_digits_default_omitted():
    bar = click.progressbar(range(10), length=10)
    bar.pos = 5
    assert bar.format_pct() == " 50%"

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
