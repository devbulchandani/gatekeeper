import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_exists():
    bar = click.progressbar(range(10))
    assert hasattr(bar, "format_elapsed")
    elapsed = bar.format_elapsed()
    assert isinstance(elapsed, str)


@pytest.mark.tier2
def test_progressbar_format_elapsed_short():
    bar = click.progressbar(range(10))
    elapsed = bar.format_elapsed()
    assert elapsed == "00:00:00"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "seconds_offset,expected_format",
    [
        (0, "00:00:00"),
        (59, "00:00:59"),
        (65, "00:01:05"),
        (3661, "01:01:01"),
        (86400, "1d 00:00:00"),
        (90061, "1d 10:01:01"),
    ],
)
def test_progressbar_format_elapsed_boundaries(seconds_offset, expected_format):
    bar = click.progressbar(range(10))
    bar.start = time.time() - seconds_offset
    assert bar.format_elapsed() == expected_format


@pytest.mark.tier3
def test_progressbar_existing_methods_unaffected():
    bar = click.progressbar(range(10), label="test")
    assert bar.format_eta() == ""
    assert isinstance(bar.format_progress_line(), str)
