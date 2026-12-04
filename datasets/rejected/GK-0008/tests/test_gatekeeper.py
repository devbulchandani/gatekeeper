import datetime as dt
import pytest

import humanize


@pytest.mark.tier1
def test_naturaldelta_accepts_larger_units_basic() -> None:
    delta = dt.timedelta(days=400)
    res = humanize.time.naturaldelta(delta, minimum_unit="years")
    assert isinstance(res, str)
    assert len(res) > 0


@pytest.mark.tier2
def test_naturaldelta_suppresses_smaller_units_with_large_minimum_unit() -> None:
    delta = dt.timedelta(seconds=90)
    res = humanize.time.naturaldelta(delta, minimum_unit="minutes")
    assert res == "a minute" or res == "2 minutes"


@pytest.mark.tier3
def test_naturaldelta_case_insensitive_and_errors() -> None:
    delta = dt.timedelta(hours=5)
    res_upper = humanize.time.naturaldelta(delta, minimum_unit="HOURS")
    assert isinstance(res_upper, str)
    res_lower = humanize.time.naturaldelta(delta, minimum_unit="days")
    assert isinstance(res_lower, str)

    with pytest.raises((ValueError, KeyError)):
        humanize.time.naturaldelta(delta, minimum_unit="not-a-unit")
