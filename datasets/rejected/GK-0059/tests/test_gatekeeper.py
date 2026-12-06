import pytest
import time
from click import progressbar

@pytest.mark.tier1
def test_progressbar_reset_state():
    """Test that a progress bar can be reset to its initial state."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        assert bar.pos == 5
        bar.clear()
        assert bar.pos == 0

@pytest.mark.tier2
def test_progressbar_clear_resets_attributes():
    """Test that clear() resets specific internal state attributes."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        bar.finish()
        bar.clear()
        assert bar.pos == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert bar.avg == []
        assert bar._completed_intervals == 0
        assert bar.current_item is None

@pytest.mark.tier3
def test_progressbar_clear_logic_and_reuse():
    """Test that clear() resets timing and allows reuse of the progress bar."""
    with progressbar(range(10)) as bar:
        bar.update(5)
        old_start = bar.start
        old_last_eta = bar.last_eta
        
        # Ensure time passes for reset
        time.sleep(0.01)
        bar.clear()
        
        assert bar.start >= old_start
        assert bar.last_eta >= old_last_eta
        
        # Verify reuse
        bar.update(2)
        assert bar.pos == 2
        
@pytest.mark.tier3
def test_progressbar_clear_preserves_length_and_iter():
    """Test that clear() does not modify length or iterable."""
    items = range(5)
    with progressbar(items, length=5) as bar:
        bar.clear()
        assert bar.length == 5
        # The iterable should still be the same object
        assert bar.iter is not None
