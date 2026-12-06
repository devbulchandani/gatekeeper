import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_format_elapsed_basic():
    with click.progressbar(range(10)) as bar:
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert len(elapsed) > 0


@pytest.mark.tier2
def test_progressbar_format_elapsed_duration():
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - 5
        elapsed = bar.format_elapsed()
        assert isinstance(elapsed, str)
        assert "00:00:" in elapsed


@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_offset,expected_pattern",
    [
        (5, "00:00:05"),
        (3600, "01:00:00"),
        (86400 + 5, "1d 00:00:05"),
    ],
)
def test_progressbar_format_elapsed_strict_formatting(elapsed_offset, expected_pattern):
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - elapsed_offset
        res = bar.format_elapsed()
        assert res == expected_pattern


@pytest.mark.tier3
def test_progressbar_format_elapsed_no_side_effects():
    with click.progressbar(range(10)) as bar:
        bar.start = time.time() - 10
        pos_before = bar.pos
        finished_before = bar.finished
        res1 = bar.format_elapsed()
        assert bar.pos == pos_before
        assert bar.finished == finished_before
        res2 = bar.format_elapsed()
        assert res1 == res2
