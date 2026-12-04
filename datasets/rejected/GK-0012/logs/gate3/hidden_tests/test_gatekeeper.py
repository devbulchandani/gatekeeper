import pytest
import datetime as dt
import humanize

@pytest.mark.tier1
def test_precisedelta_without_new_arguments():
    delta = dt.timedelta(days=2, hours=3, minutes=33)
    res = humanize.precisedelta(delta)
    assert isinstance(res, str)
    assert len(res) > 0

@pytest.mark.tier2
def test_precisedelta_fine_tuning_or_bounding():
    delta = dt.timedelta(days=2, hours=3, minutes=33, seconds=12)
    res_default = humanize.precisedelta(delta)
    res_granular = humanize.precisedelta(delta, minimum_unit="seconds")
    assert isinstance(res_default, str)
    assert isinstance(res_granular, str)

@pytest.mark.tier3
def test_precisedelta_max_units_two():
    delta = dt.timedelta(days=2, hours=3, minutes=33, seconds=12)
    res = humanize.precisedelta(delta, max_units=2)
    assert res == "2 days and 3 hours"

@pytest.mark.tier3
def test_precisedelta_max_units_one():
    delta = dt.timedelta(days=2, hours=3, minutes=33, seconds=12)
    res = humanize.precisedelta(delta, max_units=1)
    assert res == "2 days"

@pytest.mark.tier3
def test_precisedelta_invalid_max_units():
    delta = dt.timedelta(days=2, hours=3, minutes=33, seconds=12)
    with pytest.raises((ValueError, TypeError)):
        humanize.precisedelta(delta, max_units="invalid")

@pytest.mark.tier3
def test_precisedelta_max_units_formatting_and_conjunctions():
    delta = dt.timedelta(days=1, hours=2, minutes=3)
    res = humanize.precisedelta(delta, max_units=3)
    assert " and " in res
