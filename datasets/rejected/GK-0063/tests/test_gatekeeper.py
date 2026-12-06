import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_eta_format_customization_basic():
    """Assert that a custom ETA formatter can be provided to the progress bar."""
    def custom_formatter(eta):
        return "custom"
    
    bar = ProgressBar(iterable=range(10), eta_format_func=custom_formatter)
    assert bar.eta_format_func == custom_formatter

@pytest.mark.tier2
def test_eta_format_usage_logic():
    """Assert that the progress bar uses the custom formatter when provided."""
    def custom_formatter(eta):
        return f"ETA:{int(eta)}"
    
    bar = ProgressBar(iterable=range(10), eta_format_func=custom_formatter)
    bar.eta_known = True
    # Manually set eta to a known value
    bar.last_eta = 0
    bar.start = -10.0
    bar.pos = 5
    
    # The format_eta method should return the result of the custom function
    assert bar.format_eta() == "ETA:10"

@pytest.mark.tier3
def test_eta_format_default_behavior():
    """Assert default behavior when no custom formatter is provided."""
    bar = ProgressBar(iterable=range(10))
    assert bar.eta_format_func is None
    
    bar.eta_known = True
    bar.last_eta = 0
    bar.start = -10.0
    bar.pos = 5
    
    # Default formatting logic (e.g., '00:00:05')
    assert bar.format_eta() == "00:00:05"

@pytest.mark.tier3
def test_eta_format_invocation_boundary():
    """Assert the custom formatter is only called when eta_known is True."""
    call_count = 0
    def custom_formatter(eta):
        nonlocal call_count
        call_count += 1
        return "test"
    
    bar = ProgressBar(iterable=range(10), eta_format_func=custom_formatter)
    
    # When eta_known is False, format_eta should return empty string and not call formatter
    bar.eta_known = False
    assert bar.format_eta() == ""
    assert call_count == 0
    
    # When eta_known is True, it should call the formatter
    bar.eta_known = True
    assert bar.format_eta() == "test"
    assert call_count == 1
