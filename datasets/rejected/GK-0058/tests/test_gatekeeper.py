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
