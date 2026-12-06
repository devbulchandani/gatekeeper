import pytest
import time
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_basic():
    bar = click.progressbar(range(10))
    assert hasattr(bar, "format_elapsed")
    elapsed = bar.format_elapsed()
    assert isinstance(elapsed, str)
    assert len(elapsed) > 0


@pytest.mark.tier2
def test_progressbar_format_elapsed_method():
    bar = click.progressbar(range(10))
    result = bar.format_elapsed()
    assert isinstance(result, str)
    assert "00:00:0" in result or "00:00:" in result


@pytest.mark.tier3
def test_progressbar_format_elapsed_timing_and_formatting(monkeypatch):
    bar = click.progressbar(range(10))
    # Test initial zero/low elapsed
    assert bar.format_elapsed() == "00:00:00"

    # Test simulated elapsed time for hours/minutes/seconds (e.g. 3661 seconds = 01:01:01)
    original_start = bar.start
    monkeypatch.setattr(time, "time", lambda: original_start + 3661)
    assert bar.format_elapsed() == "01:01:01"

    # Test days formatting when elapsed > 86400 seconds (e.g., 1 day, 2 hours, 3 minutes, 4 seconds)
    monkeypatch.setattr(time, "time", lambda: original_start + 86400 + 7384)
    assert bar.format_elapsed() == "1d 02:03:04"
