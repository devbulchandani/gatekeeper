import pytest
import click

@pytest.mark.tier1
def test_progress_bar_finished_method_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "is_finished")

@pytest.mark.tier2
def test_is_finished_initial_state():
    bar = click.progressbar(range(5))
    assert bar.is_finished() is False

@pytest.mark.tier2
def test_is_finished_after_finish():
    bar = click.progressbar(range(5))
    bar.finish()
    assert bar.is_finished() is True

@pytest.mark.tier3
def test_is_finished_when_length_reached():
    bar = click.progressbar(range(2), length=2)
    with bar:
        bar.update(2)
    assert bar.is_finished() is True

@pytest.mark.tier3
def test_is_finished_when_not_reached():
    bar = click.progressbar(range(5), length=5)
    with bar:
        bar.update(1)
    assert bar.is_finished() is False
