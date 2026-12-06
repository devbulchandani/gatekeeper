import pytest
import datetime as dt
import humanize

@pytest.mark.tier1
def test_naturaltime_strip_basic() -> None:
    delta = dt.timedelta(hours=2)
    res = humanize.naturaltime(delta, strip=True)
    assert "ago" not in res
    assert "from now" not in res

@pytest.mark.tier2
@pytest.mark.parametrize(
    "input_val, expected_without_strip, expected_with_strip",
    [
        (dt.timedelta(seconds=30), "30 seconds ago", "30 seconds"),
        (dt.timedelta(seconds=-30), "30 seconds from now", "30 seconds"),
        (dt.timedelta(0), "now", "a moment"),
    ],
)
def test_naturaltime_strip_variants(input_val: dt.timedelta, expected_without_strip: str, expected_with_strip: str) -> None:
    assert humanize.naturaltime(input_val, strip=False) == expected_without_strip
    assert humanize.naturaltime(input_val, strip=True) == expected_with_strip

@pytest.mark.tier3
def test_naturaltime_strict_signature_and_invalid() -> None:
    # Default value check (strip=False)
    delta = dt.timedelta(hours=1)
    res_default = humanize.naturaltime(delta)
    res_explicit_false = humanize.naturaltime(delta, strip=False)
    assert res_default == res_explicit_false

    # Invalid value passed through as str(value)
    invalid_val = "not-a-date"
    assert humanize.naturaltime(invalid_val, strip=True) == "not-a-date"
    assert humanize.naturaltime(invalid_val, strip=False) == "not-a-date"
