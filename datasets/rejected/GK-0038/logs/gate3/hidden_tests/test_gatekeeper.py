import time
import pytest
import click
from click.termui import progressbar

@pytest.mark.tier1
def test_progressbar_elapsed_time_formatting():
    with progressbar(range(5)) as bar:
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert len(elapsed) > 0

@pytest.mark.tier2
def test_progressbar_format_elapsed_helper():
    with progressbar(range(5)) as bar:
        assert hasattr(bar, "format_elapsed")
        res = bar.format_elapsed()
        assert isinstance(res, str)
        assert "00:00:0" in res

@pytest.mark.tier3
def test_progressbar_format_elapsed_boundaries_and_values(monkeypatch):
    with progressbar(range(10), length=10) as bar:
        # Test initial zero elapsed time
        monkeypatch.setattr(time, "time", lambda: bar.start)
        assert bar.format_elapsed() == "00:00:00"

        # Test elapsed time within same hour (e.g. 65 seconds -> 00:01:05)
        monkeypatch.setattr(time, "time", lambda: bar.start + 65)
        assert bar.format_elapsed() == "00:01:05"

        # Test elapsed time spanning multiple hours (e.g. 3661 seconds -> 01:01:01)
        monkeypatch.setattr(time, "time", lambda: bar.start + 3661)
        assert bar.format_elapsed() == "01:01:01"

        # Test elapsed time spanning days (> 24 hours, e.g. 90061 seconds -> 1d 01:01:01)
        monkeypatch.setattr(time, "time", lambda: bar.start + 90061)
        assert bar.format_elapsed() == "1d 01:01:01"
