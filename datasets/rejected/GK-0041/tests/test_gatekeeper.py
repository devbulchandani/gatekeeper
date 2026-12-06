import pytest
import click
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_format_eta_exists():
    bar = ProgressBar([1, 2, 3])
    assert hasattr(bar, "format_eta")
    assert callable(bar.format_eta)
    res = bar.format_eta()
    assert isinstance(res, str)

@pytest.mark.tier2
def test_format_eta_known_and_unknown():
    bar = ProgressBar([1, 2, 3])
    bar.eta_known = False
    assert bar.format_eta() == ""

    bar.eta_known = True
    bar.avg = [5.0]
    bar.pos = 0
    bar.length = 3
    # Should return a formatted time string like HH:MM:SS
    eta_str = bar.format_eta()
    assert isinstance(eta_str, str)
    assert len(eta_str) >= 8

@pytest.mark.tier3
@pytest.mark.parametrize(
    ("eta_val", "eta_known", "expected_substr"),
    [
        (10.0, False, ""),
        (3661.0, True, "01:01:01"),
        (90061.0, True, "1d 01:01:01"),
    ],
)
def test_format_eta_exact_rules(eta_val, eta_known, expected_substr):
    bar = ProgressBar([1, 2, 3], length=10)
    bar.eta_known = eta_known
    bar.finished = False
    if eta_known:
        # Directly mock or set internal avg/pos/length such that eta property computes to eta_val
        # Since eta property is time_per_iteration * (length - pos), we can set avg and pos/length
        bar.avg = [eta_val / (10 - 0)]
        bar.pos = 0
        bar.length = 10
    
    res = bar.format_eta()
    if not eta_known:
        assert res == ""
    else:
        assert expected_substr in res
