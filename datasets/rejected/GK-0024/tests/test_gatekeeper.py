import pytest
import datetime as dt
import humanize


@pytest.mark.tier1
def test_omit_zero_basic() -> None:
    delta = dt.timedelta(days=0, hours=2, minutes=0, seconds=30)
    res = humanize.precisedelta(delta, omit_zero=True)
    assert "0 days" not in res
    assert "0 minutes" not in res


@pytest.mark.tier2
@pytest.mark.parametrize(
    "omit_val, expected_subset, expected_absent",
    [
        (False, "0 days", None),
        (True, None, "0 days"),
    ],
)
def test_omit_zero_option_behavior(omit_val: bool, expected_subset: str | None, expected_absent: str | None) -> None:
    delta = dt.timedelta(days=0, hours=5)
    res = humanize.precisedelta(delta, omit_zero=omit_val)
    if expected_subset is not None:
        assert expected_subset in res
    if expected_absent is not None:
        assert expected_absent not in res


@pytest.mark.tier3
def test_precisedelta_default_omit_zero() -> None:
    delta = dt.timedelta(days=0, hours=3)
    # Default omit_zero should be False, meaning 0 days/units are included if present
    res_default = humanize.precisedelta(delta)
    res_explicit_false = humanize.precisedelta(delta, omit_zero=False)
    assert res_default == res_explicit_false


@pytest.mark.tier3
def test_precisedelta_omit_zero_multiple_intermediate() -> None:
    # 1 year, 0 months, 0 days, 5 hours, 0 minutes, 10 seconds (approximate via timedelta)
    delta = dt.timedelta(days=365, hours=5, seconds=10)
    res = humanize.precisedelta(delta, omit_zero=True)
    assert "0 months" not in res
    assert "0 days" not in res
    assert "0 minutes" not in res


@pytest.mark.tier3
def test_precisedelta_all_units_zero_omit_zero() -> None:
    delta = dt.timedelta(seconds=0)
    res = humanize.precisedelta(delta, omit_zero=True, minimum_unit="seconds")
    assert res == "0 seconds"
