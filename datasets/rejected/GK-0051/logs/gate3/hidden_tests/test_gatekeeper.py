import pytest
import time
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_tier1_elapsed_time_support():
    bar = ProgressBar([1, 2, 3], show_elapsed=True)
    assert hasattr(bar, "show_elapsed")

@pytest.mark.tier2
def test_tier2_show_elapsed_parameter_and_helper():
    bar_default = ProgressBar([1, 2, 3])
    assert bar_default.show_elapsed is False
    bar_enabled = ProgressBar([1, 2, 3], show_elapsed=True)
    assert bar_enabled.show_elapsed is True
    assert hasattr(bar_enabled, "format_elapsed")
    elapsed_str = bar_enabled.format_elapsed()
    assert isinstance(elapsed_str, str)

@pytest.mark.tier3
@pytest.mark.parametrize(
    "elapsed_seconds, expected_format_pattern",
    [
        (5, "00:05"),
        (65, "01:05"),
        (3665, "01:01:05"),
    ],
)
def test_tier3_format_elapsed_boundaries_and_values(elapsed_seconds, expected_format_pattern):
    bar = ProgressBar([1, 2, 3], show_elapsed=True)
    bar.start = time.time() - elapsed_seconds
    formatted = bar.format_elapsed()
    assert formatted == expected_format_pattern

@pytest.mark.tier3
def test_tier3_render_progress_line_with_elapsed():
    bar = ProgressBar([1, 2, 3], show_elapsed=True, length=3)
    bar.start = time.time() - 10
    line = bar.format_progress_line()
    assert "00:10" in line

@pytest.mark.tier3
def test_tier3_backward_compatibility_default():
    bar = ProgressBar([1, 2, 3])
    bar.start = time.time() - 15
    line = bar.format_progress_line()
    assert "00:15" not in line
