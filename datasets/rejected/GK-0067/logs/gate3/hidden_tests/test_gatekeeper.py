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
