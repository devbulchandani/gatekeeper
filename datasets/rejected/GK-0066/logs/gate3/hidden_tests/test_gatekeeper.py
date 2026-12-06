import pytest
import click

@pytest.mark.tier1
def test_progressbar_rate_per_minute_basic():
    with click.progressbar(range(10)) as bar:
        rate = bar.format_rate_per_minute()
        assert isinstance(rate, str)
        assert rate.endswith("/min")

@pytest.mark.tier2
def test_progressbar_format_rate_per_minute_public_method():
    bar = click.progressbar(length=10)
    assert hasattr(bar, "format_rate_per_minute")
    assert callable(bar.format_rate_per_minute)
    rate_str = bar.format_rate_per_minute()
    assert isinstance(rate_str, str)
    assert "/min" in rate_str

@pytest.mark.tier3
@pytest.mark.parametrize(
    "avg_values,expected_rate_prefix",
    [
        ([], "0.0"),
        ([0.0], "0.0"),
        ([0.5], "120.0"),
        ([1.0], "60.0"),
    ],
)
def test_progressbar_format_rate_per_minute_calculations(avg_values, expected_rate_prefix):
    bar = click.progressbar(length=10)
    bar.avg = avg_values
    assert bar.format_rate_per_minute() == f"{expected_rate_prefix}/min"
