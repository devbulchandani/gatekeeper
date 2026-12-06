import pytest
import click

@pytest.mark.tier1
def test_progressbar_format_remaining_basic():
    bar = click.progressbar(range(10), length=10)
    assert hasattr(bar, "format_remaining")
    res = bar.format_remaining()
    assert isinstance(res, str)

@pytest.mark.tier2
def test_progressbar_format_remaining_states():
    bar = click.progressbar(range(10), length=10)
    # When eta_known is False or finished is True, should return empty string
    bar.eta_known = False
    bar.finished = False
    assert bar.format_remaining() == ""

    bar.eta_known = True
    bar.finished = True
    assert bar.format_remaining() == ""

@pytest.mark.tier3
@pytest.mark.parametrize(
    "eta_known, finished, expected_empty",
    [
        (False, False, True),
        (False, True, True),
        (True, True, True),
    ],
)
def test_progressbar_format_remaining_edge_cases(eta_known, finished, expected_empty):
    bar = click.progressbar(range(10), length=10)
    bar.eta_known = eta_known
    bar.finished = finished
    res = bar.format_remaining()
    if expected_empty:
        assert res == ""

@pytest.mark.tier3
def test_progressbar_format_remaining_active():
    bar = click.progressbar(range(10), length=10)
    bar.eta_known = True
    bar.finished = False
    # Artificially set avg and pos to simulate known ETA
    bar.avg = [1.0]
    bar.pos = 5
    res = bar.format_remaining()
    assert isinstance(res, str)
    assert len(res) > 0
