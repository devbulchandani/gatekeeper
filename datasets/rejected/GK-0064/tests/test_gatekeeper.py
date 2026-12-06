import time
import pytest
import click


@pytest.mark.tier1
def test_progressbar_elapsed_basic():
    with click.progressbar(range(3)) as bar:
        elapsed = bar.elapsed
        assert isinstance(elapsed, float)


@pytest.mark.tier2
def test_progressbar_elapsed_property():
    with click.progressbar(range(5)) as bar:
        val1 = bar.elapsed
        time.sleep(0.01)
        val2 = bar.elapsed
        assert val2 >= val1
        assert val1 >= 0.0


@pytest.mark.tier3
def test_progressbar_elapsed_strict():
    with click.progressbar([1, 2, 3]) as bar:
        assert hasattr(bar, "elapsed")
        start_time = bar.start
        assert isinstance(bar.elapsed, float)
        assert bar.elapsed >= 0.0
        time.sleep(0.02)
        assert bar.elapsed >= (time.time() - start_time - 0.001)
