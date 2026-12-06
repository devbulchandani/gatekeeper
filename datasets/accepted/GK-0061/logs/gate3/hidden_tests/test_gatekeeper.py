import pytest
import time
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_format_rate_exists_tier1():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_rate")
    assert callable(bar.format_rate)

@pytest.mark.tier2
def test_progressbar_format_rate_empty_or_string_tier2():
    bar = ProgressBar([1, 2, 3])
    # Before any progress / time per iteration zero, should return empty string
    assert bar.format_rate() == ""
    
    # Simulate some progress and elapsed time
    bar.pos = 5
    bar.avg = [0.1]
    rate_str = bar.format_rate()
    assert isinstance(rate_str, str)
    if rate_str:
        assert rate_str.endswith("it/s")

@pytest.mark.tier3
def test_progressbar_format_rate_boundaries_and_formatting_tier3():
    # Boundary: pos is 0
    bar1 = ProgressBar([1, 2, 3])
    bar1.pos = 0
    bar1.avg = [0.5]
    assert bar1.format_rate() == ""

    # Boundary: time_per_iteration is 0.0
    bar2 = ProgressBar([1, 2, 3])
    bar2.pos = 5
    bar2.avg = [0.0]
    assert bar2.format_rate() == ""

    # Non-zero pos and non-zero time_per_iteration
    bar3 = ProgressBar([1, 2, 3])
    bar3.pos = 10
    bar3.avg = [0.2] # time_per_iteration = 0.2 -> rate = 1.0 / 0.2 = 5.0
    assert bar3.format_rate() == "5.0it/s"

    bar4 = ProgressBar([1, 2, 3])
    bar4.pos = 2
    bar4.avg = [0.1] # time_per_iteration = 0.1 -> rate = 1.0 / 0.1 = 10.0
    assert bar4.format_rate() == "10.0it/s"
