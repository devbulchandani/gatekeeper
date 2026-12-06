import pytest
import click


@pytest.mark.tier1
def test_progress_bar_reset_basic():
    bar = click.progressbar(range(10))
    bar.pos = 5
    bar.finished = True
    bar.reset()
    assert bar.pos == 0
    assert not bar.finished


@pytest.mark.tier2
def test_progress_bar_reset_clears_metrics():
    bar = click.progressbar(range(10))
    bar.pos = 5
    bar.finished = True
    bar._completed_intervals = 3
    bar.avg = [0.1, 0.2]
    bar.reset()
    assert bar.pos == 0
    assert not bar.finished
    assert bar._completed_intervals == 0
    assert bar.avg == []


@pytest.mark.tier3
def test_progress_bar_reset_full_attributes():
    bar = click.progressbar(range(10))
    bar.pos = 8
    bar.finished = True
    bar.eta_known = True
    bar.current_item = 5
    bar._completed_intervals = 2
    bar.avg = [0.5]
    
    bar.reset()
    
    assert bar.pos == 0
    assert bar.finished is False
    assert bar.eta_known is False
    assert bar.current_item is None
    assert bar._completed_intervals == 0
    assert bar.avg == []
    assert isinstance(bar.start, float)
    assert isinstance(bar.last_eta, float)
