import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progressbar_format_completion_percentage_exposed():
    with ProgressBar(range(10)) as bar:
        assert hasattr(bar, "format_percent")
        result = bar.format_percent()
        assert isinstance(result, str)

@pytest.mark.tier2
def test_format_percent_matches_state_and_rules():
    with ProgressBar(range(10)) as bar:
        assert bar.format_percent() == "  0%"
        bar.update(5)
        assert bar.format_percent() == " 50%"
        bar.update(5)
        assert bar.format_percent() == "100%"

@pytest.mark.tier3
@pytest.mark.parametrize(
    "pos, length, finished, expected",
    [
        (0, 10, False, "  0%"),
        (5, 10, False, " 50%"),
        (10, 10, False, "100%"),
        (10, 10, True, "100%"),
        (0, 100, False, "  0%"),
        (1, 100, False, "  1%"),
        (10, 100, False, " 10%"),
        (100, 100, False, "100%"),
    ],
)
def test_format_percent_boundaries_and_exact_values(pos, length, finished, expected):
    bar = ProgressBar(range(length), length=length)
    bar.pos = pos
    bar.finished = finished
    assert bar.format_percent() == expected
