import pytest
import click

@pytest.mark.tier1
def test_progress_bar_elapsed_time_basic():
    with click.progressbar([1, 2, 3]) as bar:
        elapsed = bar.elapsed()
        assert isinstance(elapsed, float)
        assert elapsed >= 0.0

@pytest.mark.tier2
def test_progress_bar_elapsed_method_or_property():
    with click.progressbar([1, 2, 3]) as bar:
        if callable(bar.elapsed):
            val = bar.elapsed()
        else:
            val = bar.elapsed
        assert isinstance(val, float)
        assert val >= 0.0

@pytest.mark.tier3
def test_progress_bar_elapsed_signature_and_behavior():
    with click.progressbar([1, 2, 3]) as bar:
        elapsed_1 = bar.elapsed()
        assert isinstance(elapsed_1, float)
        assert elapsed_1 >= 0.0
        bar.update(1)
        elapsed_2 = bar.elapsed()
        assert isinstance(elapsed_2, float)
        assert elapsed_2 >= elapsed_1
    
    # Test elapsed time remains accessible after finish
    elapsed_finished = bar.elapsed()
    assert isinstance(elapsed_finished, float)
    assert elapsed_finished >= elapsed_2
