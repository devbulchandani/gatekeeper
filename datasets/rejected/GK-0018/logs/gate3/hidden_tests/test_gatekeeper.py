import pytest
import humanize


@pytest.mark.tier1
def test_ordinal_default_behaviour():
    assert humanize.ordinal(1) == "1st"
    assert humanize.ordinal(2) == "2nd"
    assert humanize.ordinal(3) == "3rd"
    assert humanize.ordinal(4) == "4th"
    assert humanize.ordinal(11) == "11th"
    assert humanize.ordinal(12) == "12th"
    assert humanize.ordinal(13) == "13th"
    assert humanize.ordinal(21) == "21st"


@pytest.mark.tier2
def test_ordinal_custom_suffix_sets():
    custom_suffixes = (
        ("0 (custom)", "-th"),
        ("1 (custom)", "-st"),
        ("2 (custom)", "-nd"),
        ("3 (custom)", "-rd"),
        ("4 (custom)", "-th"),
        ("5 (custom)", "-th"),
        ("6 (custom)", "-th"),
        ("7 (custom)", "-th"),
        ("8 (custom)", "-th"),
        ("9 (custom)", "-th"),
    )
    assert humanize.ordinal(1, gender=custom_suffixes) == "1-st"
    assert humanize.ordinal(2, gender=custom_suffixes) == "2-nd"
    assert humanize.ordinal(3, gender=custom_suffixes) == "3-rd"
    assert humanize.ordinal(4, gender=custom_suffixes) == "4-th"


@pytest.mark.tier3
def test_ordinal_custom_suffixes_edge_cases_and_exceptions():
    custom_suffixes = (
        ("0 (custom)", "th"),
        ("1 (custom)", "st"),
        ("2 (custom)", "nd"),
        ("3 (custom)", "rd"),
        ("4 (custom)", "th"),
        ("5 (custom)", "th"),
        ("6 (custom)", "th"),
        ("7 (custom)", "-th"),
        ("9 (custom)", "th"),
        ("8 (custom)", "th"),
    )
    # Numbers ending in 11, 12, 13 map to index 0
    assert humanize.ordinal(11, gender=custom_suffixes) == "11th"
    assert humanize.ordinal(12, gender=custom_suffixes) == "12th"
    assert humanize.ordinal(13, gender=custom_suffixes) == "13th"

    # Non-integer inputs and non-finite numbers return correctly without error
    assert humanize.ordinal("something else", gender=custom_suffixes) == "something else"
    assert humanize.ordinal(float("nan"), gender=custom_suffixes) == "NaN"
