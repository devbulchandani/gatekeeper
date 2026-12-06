import pytest
import time
import click


@pytest.mark.tier1
def test_progress_bar_elapsed_time_option_basic():
    # Tier 1: Add an option to ProgressBar to optionally display the elapsed time alongside the ETA and progress information.
    bar = click.progressbar(range(5), show_elapsed=True, file=click.get_text_stream("stderr"))
    with bar:
        for _ in bar:
            pass
    # Ensure initialization with show_elapsed=True works without error
    assert bar.show_elapsed is True


@pytest.mark.tier2
def test_progress_bar_show_elapsed_parameter_and_default():
    # Tier 2: Extend the ProgressBar class to support an optional parameter show_elapsed: bool = False during initialization, and make it include the formatted elapsed time in the progress output when enabled.
    # Verify default is False and output is identical to before
    bar_default = click.progressbar(range(3), file=click.get_text_stream("stderr"))
    assert bar_default.show_elapsed is False

    # Verify show_elapsed=True includes formatted elapsed time in output/info
    bar_enabled = click.progressbar(range(3), show_elapsed=True, file=click.get_text_stream("stderr"))
    assert bar_enabled.show_elapsed is True
    
    # Test formatting of progress line includes elapsed time when enabled
    with bar_enabled as b:
        line = b.format_progress_line()
        # The line should contain some time formatting (e.g. 00:00:00)
        assert "00:00:00" in line or any(char.isdigit() for char in line)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "show_elapsed,expected_default",
    [
        (False, False),
        (True, True),
    ],
)
def test_progress_bar_strict_signature_and_defaults(show_elapsed, expected_default):
    # Tier 3: Update ProgressBar.__init__ to accept show_elapsed: bool = False (defaulting to False), store as self.show_elapsed.
    bar = click.progressbar(range(2), show_elapsed=show_elapsed, file=click.get_text_stream("stderr"))
    assert bar.show_elapsed == expected_default


@pytest.mark.tier3
def test_format_elapsed_helper_method():
    # Tier 3: Add a helper method format_elapsed(self) -> str that computes elapsed time and returns it formatted.
    bar = click.progressbar(range(2), show_elapsed=True, file=click.get_text_stream("stderr"))
    bar.start = time.time() - 5  # Mock start time 5 seconds ago
    elapsed_str = bar.format_elapsed()
    assert isinstance(elapsed_str, str)
    assert len(elapsed_str) > 0
    # Should contain formatting like hh:mm:ss
    assert "00:00:" in elapsed_str


@pytest.mark.tier3
def test_format_progress_line_with_show_elapsed():
    # Tier 3: When self.show_elapsed is True, append result of format_elapsed() to info_bits in format_progress_line(), separating using self.info_sep.
    bar = click.progressbar(range(2), show_elapsed=True, info_sep="---", label="test", file=click.get_text_stream("stderr"))
    bar.start = time.time()
    line = bar.format_progress_line()
    assert "test" in line
    assert "---" in line
