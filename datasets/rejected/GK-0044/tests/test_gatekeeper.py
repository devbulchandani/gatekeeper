import pytest
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_format_remaining_basic():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_remaining")
    assert isinstance(bar.format_remaining(), str)

@pytest.mark.tier2
@pytest.mark.parametrize(
    "length, finished, pos, expected_empty",
    [
        (None, False, 0, True),
        (3, True, 3, True),
    ],
)
def test_progress_bar_format_remaining_empty_cases(length, finished, pos, expected_empty):
    bar = ProgressBar(None, length=length)
    bar.finished = finished
    bar.pos = pos
    res = bar.format_remaining()
    if expected_empty:
        assert res == ""

@pytest.mark.tier3
@pytest.mark.parametrize(
    "length, finished, eta_known, eta_val, pos, expected",
    [
        (3, True, False, 0.0, 0, ""),
        (None, False, False, 0.0, 0, ""),
        (10, False, True, 45.0, 2, "00:00:45"),
        (10, False, False, 0.0, 3, "7"),
    ],
)
def test_progress_bar_format_remaining_strict(length, finished, eta_known, eta_val, pos, expected):
    bar = ProgressBar(None, length=length)
    bar.finished = finished
    bar.eta_known = eta_known
    bar.pos = pos
    if eta_known:
        bar.avg = [eta_val / (length - pos)] if (length - pos) > 0 else [0.0]
    res = bar.format_remaining()
    assert res == expected
