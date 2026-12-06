import pytest
import click

@pytest.mark.tier1
def test_progressbar_reset_basic():
    with click.progressbar(range(5)) as bar:
        bar.update(3)
        assert bar.pos == 3
        bar.reset()
        assert bar.pos == 0
        assert not bar.finished

@pytest.mark.tier2
def test_progressbar_reset_thorough():
    with click.progressbar(range(10)) as bar:
        bar.update(5, current_item="test")
        assert bar.pos == 5
        bar.finished = True
        bar.reset()
        assert bar.pos == 0
        assert not bar.finished
        assert bar.eta == 0.0
        assert bar.avg == []

@pytest.mark.tier3
@pytest.mark.parametrize(
    "new_length,expected_length",
    [
        (None, 10),
        (50, 50),
        (1, 1),
    ],
)
def test_progressbar_reset_strict_parameters(new_length, expected_length):
    with click.progressbar(range(10)) as bar:
        bar.update(3, current_item="item")
        if new_length is not None:
            bar.reset(length=new_length)
        else:
            bar.reset()
        assert bar.pos == 0
        assert not bar.finished
        assert bar.eta_known is False
        assert bar.avg == []
        assert bar._completed_intervals == 0
        assert bar.current_item is None
        assert bar.length == expected_length

@pytest.mark.tier3
def test_progressbar_reset_reusability():
    bar = click.progressbar(range(3))
    with bar:
        bar.update(3)
        assert bar.finished
    bar.reset()
    assert not bar.finished
    assert bar.pos == 0
    with bar:
        assert bar.pos == 0
        bar.update(3)
        assert bar.finished
