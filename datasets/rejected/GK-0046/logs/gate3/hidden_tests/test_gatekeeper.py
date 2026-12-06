import pytest
import click

@pytest.mark.tier1
def test_progress_bar_reset_counter():
    with click.progressbar([1, 2, 3]) as bar:
        bar.update(2)
        assert bar.pos == 2
        bar.clear()
        assert bar.pos == 0

@pytest.mark.tier2
def test_progress_bar_reuse_states():
    with click.progressbar([1, 2, 3], length=3) as bar:
        bar.update(3)
        assert bar.finished is True
        bar.clear()
        assert bar.finished is False
        assert bar.pos == 0
        assert bar._completed_intervals == 0
        assert bar.avg == []

@pytest.mark.tier3
def test_progress_bar_clear_full_strict_reset():
    with click.progressbar([10, 20], length=2) as bar:
        bar.update(2, current_item=20)
        bar.finish()
        assert bar.finished is True
        assert bar.current_item == 20
        
        res = bar.clear()
        assert res is None
        assert bar.pos == 0
        assert bar._completed_intervals == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert bar.current_item is None
        assert bar.avg == []
        assert bar._last_line is None
