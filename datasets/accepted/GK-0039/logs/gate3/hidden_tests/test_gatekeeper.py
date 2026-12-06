import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_duration_exists():
    with click.progressbar(range(5)) as bar:
        assert hasattr(bar, "format_duration")
        duration_str = bar.format_duration()
        assert isinstance(duration_str, str)


@pytest.mark.tier2
def test_progressbar_format_duration_output_format():
    with click.progressbar(range(5)) as bar:
        bar.start = time.time() - 5
        assert bar.format_duration() == "00:00:05"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_seconds,expected",
    [
        (5, "00:00:05"),
        (3661, "01:01:01"),
        (86400, "1d 00:00:00"),
        (90061, "1d 01:01:01"),
        (172800, "2d 00:00:00"),
    ],
)
def test_progressbar_format_duration_rules(elapsed_seconds, expected):
    with click.progressbar(range(5)) as bar:
        bar.start = time.time() - elapsed_seconds
        assert bar.format_duration() == expected
        # Ensure self.start was not modified by format_duration itself
        assert bar.start is not None
