import pytest
import datetime as dt
import humanize

@pytest.mark.tier1
def test_naturaldelta_without_omit_zero_backwards_compatible() -> None:
    delta = dt.timedelta(days=365)
    res = humanize.time.naturaldelta(delta)
    assert isinstance(res, str)
    assert len(res) > 0

@pytest.mark.tier2
def test_naturaldelta_omit_zero_multi_unit_cleanup() -> None:
    delta = dt.timedelta(days=365)
    res = humanize.time.naturaldelta(delta, omit_zero=True)
    assert "0" not in res

@pytest.mark.tier3
@pytest.mark.parametrize(
    "td, expected_default, expected_omitted",
    [
        (dt.timedelta(days=365), "1 year, 0 days", "1 year"),
        (dt.timedelta(seconds=30), "30 seconds", "30 seconds"),
        (dt.timedelta(0), "a moment", "a moment"),
    ],
)
def test_naturaldelta_omit_zero_strict_cases(td, expected_default, expected_omitted) -> None:
    assert humanize.time.naturaldelta(td, omit_zero=False) == expected_default
    assert humanize.time.naturaldelta(td, omit_zero=True) == expected_omitted
