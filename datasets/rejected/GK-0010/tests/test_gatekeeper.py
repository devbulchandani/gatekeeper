import datetime as dt
import pytest
import humanize


@pytest.mark.tier1
def test_naturaltime_compact_option_basic() -> None:
    delta = dt.timedelta(seconds=60)
    res = humanize.naturaltime(delta, compact=True)
    assert isinstance(res, str)
    assert len(res) > 0


@pytest.mark.tier2
def test_naturaltime_compact_abbreviated_strings() -> None:
    delta_m = dt.timedelta(minutes=1)
    delta_h = dt.timedelta(hours=2)
    assert "1m" in humanize.naturaltime(delta_m, compact=True)
    assert "2h" in humanize.naturaltime(delta_h, compact=True)


@pytest.mark.tier3
def test_naturaltime_compact_default_behavior() -> None:
    delta = dt.timedelta(seconds=5)
    res_default = humanize.naturaltime(delta, compact=False)
    res_unspecified = humanize.naturaltime(delta)
    assert res_default == res_unspecified


@pytest.mark.tier3
def test_naturaltime_compact_seconds() -> None:
    delta = dt.timedelta(seconds=5)
    assert humanize.naturaltime(delta, compact=True) == "5s ago"


@pytest.mark.tier3
def test_naturaltime_compact_minutes() -> None:
    delta = dt.timedelta(minutes=1)
    assert humanize.naturaltime(delta, compact=True) == "1m ago"


@pytest.mark.tier3
def test_naturaltime_compact_hours() -> None:
    delta = dt.timedelta(hours=2)
    assert humanize.naturaltime(delta, compact=True) == "2h ago"


@pytest.mark.tier3
def test_naturaltime_compact_days() -> None:
    delta = dt.timedelta(days=3)
    assert humanize.naturaltime(delta, compact=True) == "3d ago"


@pytest.mark.tier3
def test_naturaltime_compact_zero_now() -> None:
    assert humanize.naturaltime(0, compact=True) == "now"
