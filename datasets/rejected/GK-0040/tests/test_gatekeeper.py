import time
from unittest import mock
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "format_elapsed")
    assert callable(bar.format_elapsed)


@pytest.mark.tier2
def test_progressbar_format_elapsed_string_format():
    bar = click.progressbar(range(5))
    bar.start = time.time() - 65  # 1 minute and 5 seconds elapsed
    res = bar.format_elapsed()
    assert isinstance(res, str)
    assert res == "00:01:05"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_seconds, expected",
    [
        (0, "00:00:00"),
        (5, "00:00:05"),
        (65, "00:01:05"),
        (3665, "01:01:05"),
        (90065, "1d 01:01:05"),
    ],
)
def test_progressbar_format_elapsed_breakdown(elapsed_seconds, expected):
    bar = click.progressbar(range(5))
    bar.start = time.time() - elapsed_seconds
    assert bar.format_elapsed() == expected


@pytest.mark.tier3
def test_progressbar_format_elapsed_does_not_modify_state():
    bar = click.progressbar(range(10), length=10)
    bar.start = time.time() - 10
    pos_before = bar.pos
    finished_before = bar.finished
    eta_before = bar.eta
    
    res1 = bar.format_elapsed()
    res2 = bar.format_elapsed()
    
    assert res1 == res2
    assert bar.pos == pos_before
    assert bar.finished == finished_before
    assert bar.eta == eta_before
