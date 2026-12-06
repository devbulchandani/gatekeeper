import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_has_format_rate():
    bar = ProgressBar(range(10))
    assert hasattr(bar, "format_rate")
    assert isinstance(bar.format_rate(), str)

@pytest.mark.tier2
def test_progressbar_format_rate_units():
    bar = ProgressBar(range(10))
    # Ensure it returns a string ending in it/s
    assert bar.format_rate().endswith(" it/s")

@pytest.mark.tier3
def test_progressbar_format_rate_zero_cases():
    # Test zero iterations or zero time (time_per_iteration = 0)
    bar = ProgressBar(range(10))
    assert bar.format_rate() == "0.00 it/s"

@pytest.mark.tier3
def test_progressbar_format_rate_calculation():
    bar = ProgressBar(range(10))
    # Manually set state to simulate progress
    # time_per_iteration is avg of steps
    bar.avg = [0.5]  # 0.5 seconds per iteration
    # Rate = 1.0 / 0.5 = 2.00
    assert bar.format_rate() == "2.00 it/s"

    bar.avg = [0.25]
    # Rate = 1.0 / 0.25 = 4.00
    assert bar.format_rate() == "4.00 it/s"

@pytest.mark.tier3
@pytest.mark.parametrize("avg_val, expected", [
    (0.1, "10.00 it/s"),
    (0.01, "100.00 it/s"),
    (2.0, "0.50 it/s"),
])
def test_progressbar_format_rate_precision(avg_val, expected):
    bar = ProgressBar(range(10))
    bar.avg = [avg_val]
    assert bar.format_rate() == expected
