import datetime as dt
import pytest
import humanize


@pytest.mark.tier1
def test_precisedelta_omits_zero_units():
    delta = dt.timedelta(days=1, seconds=0)
    res = humanize.precisedelta(delta)
    assert "0" not in res


@pytest.mark.tier2
def test_precisedelta_omit_zero_parameter_behavior():
    delta = dt.timedelta(days=1, seconds=0)
    res_false = humanize.precisedelta(delta, omit_zero=False)
    res_true = humanize.precisedelta(delta, omit_zero=True)
    assert res_false != res_true


@pytest.mark.tier3
def test_precisedelta_all_zero_returns_valid_zero():
    delta = dt.timedelta(seconds=0)
    res = humanize.precisedelta(delta, omit_zero=True)
    assert isinstance(res, str)
    assert len(res) > 0


@pytest.mark.tier3
def test_precisedelta_non_zero_units_unaffected():
    delta = dt.timedelta(days=2, hours=3)
    res_default = humanize.precisedelta(delta)
    res_explicit = humanize.precisedelta(delta, omit_zero=True)
    assert res_default == res_explicit
    assert "2 days" in res_default
    assert "3 hours" in res_default
