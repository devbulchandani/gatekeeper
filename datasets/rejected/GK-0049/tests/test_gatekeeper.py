import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_elapsed_exists():
    bar = click.progressbar(range(5))
    assert hasattr(bar, "elapsed")
    assert isinstance(bar.elapsed, float)


@pytest.mark.tier2
def test_progressbar_elapsed_active_and_finished():
    bar = click.progressbar(range(3))
    elapsed_before = bar.elapsed
    assert isinstance(elapsed_before, float)
    with bar:
        for _ in bar:
            pass
    elapsed_after = bar.elapsed
    assert isinstance(elapsed_after, float)
    assert elapsed_after >= elapsed_before


@pytest.mark.tier3
def test_progressbar_elapsed_properties():
    bar = click.progressbar(range(10))
    t1 = bar.elapsed
    t2 = bar.elapsed
    assert t2 >= t1
    assert not bar.entered
    assert isinstance(bar.elapsed, float)
