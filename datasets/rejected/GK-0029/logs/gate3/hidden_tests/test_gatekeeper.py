"""Test module for naturalday capitalization option."""

from __future__ import annotations

import datetime as dt
import pytest

import humanize


@pytest.mark.tier1
def test_naturalday_capitalize_option_basic() -> None:
    # Tier 1: Add an option to capitalize the output of naturalday when returning a default formatted date string.
    # Using a date far enough in the future/past to trigger strftime format.
    d = dt.date.today() + dt.timedelta(days=60)
    res_default = humanize.naturalday(d, "%B %d, %Y")
    res_capitalized = humanize.naturalday(d, "%B %d, %Y", capitalize=True)
    assert res_capitalized == res_default.capitalize()


@pytest.mark.tier2
@pytest.mark.parametrize(
    "days_offset, capitalize, expected_check_func",
    [
        (0, True, lambda res: res == humanize.naturalday(dt.date.today())),  # today remains uncapitalized
        (1, True, lambda res: res == humanize.naturalday(dt.date.today() + dt.timedelta(days=1))),  # tomorrow remains uncapitalized
        (-1, True, lambda res: res == humanize.naturalday(dt.date.today() - dt.timedelta(days=1))),  # yesterday remains uncapitalized
        (60, True, lambda res, orig: res == orig.capitalize()),
        (60, False, lambda res, orig: res == orig),
    ],
)
def test_naturalday_capitalize_rules(days_offset: int, capitalize: bool, expected_check_func) -> None:
    # Tier 2: Add optional boolean argument capitalize: bool = False to naturalday.
    # When capitalize=True and date does not match today/tomorrow/yesterday, result is capitalized.
    # Existing default behavior intact when capitalize=False.
    base_date = dt.date.today() + dt.timedelta(days=days_offset)
    if days_offset in (0, 1, -1):
        res = humanize.naturalday(base_date, capitalize=capitalize)
        assert expected_check_func(res)
    else:
        format_str = "%b %d"
        orig = base_date.strftime(format_str)
        res = humanize.naturalday(base_date, format=format_str, capitalize=capitalize)
        assert expected_check_func(res, orig)


@pytest.mark.tier3
def test_naturalday_strict_signature_and_behaviors() -> None:
    # Tier 3: Strict signature and boundary behavior validation.
    # 1. Calling naturalday without the capitalize argument preserves existing behavior exactly.
    future_date = dt.date.today() + dt.timedelta(days=90)
    default_res = humanize.naturalday(future_date, "%b %d")
    assert humanize.naturalday(future_date, "%b %d", capitalize=False) == default_res

    # 2. Passing capitalize=True on a date that resolves to 'today', 'tomorrow', or 'yesterday' returns lowercase localized string.
    today = dt.date.today()
    tomorrow = today + dt.timedelta(days=1)
    yesterday = today - dt.timedelta(days=1)
    assert humanize.naturalday(today, capitalize=True) == humanize.naturalday(today)
    assert humanize.naturalday(tomorrow, capitalize=True) == humanize.naturalday(tomorrow)
    assert humanize.naturalday(yesterday, capitalize=True) == humanize.naturalday(yesterday)

    # 3. Passing capitalize=True on a date that falls back to strftime returns capitalized string.
    assert humanize.naturalday(future_date, "%b %d", capitalize=True) == future_date.strftime("%b %d").capitalize()

    # 4. Passing capitalize=False on a date that falls back to strftime returns standard formatting casing.
    assert humanize.naturalday(future_date, "%b %d", capitalize=False) == future_date.strftime("%b %d")

    # 5. Non-date inputs and invalid values continue to return str(value) regardless of capitalize parameter.
    invalid_input = "not-a-date"
    assert humanize.naturalday(invalid_input, capitalize=True) == "not-a-date"
    assert humanize.naturalday(invalid_input, capitalize=False) == "not-a-date"
