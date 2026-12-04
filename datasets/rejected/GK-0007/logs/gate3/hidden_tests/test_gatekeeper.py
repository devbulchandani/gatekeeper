import pytest
import humanize

@pytest.mark.tier1
def test_natural_list_basic_capitalization() -> None:
    res = humanize.natural_list(['apple', 'banana', 'cherry'], titlecase=True)
    assert res == 'Apple, Banana and Cherry'

@pytest.mark.tier2
def test_natural_list_two_items_titlecase() -> None:
    res = humanize.natural_list(['apple', 'banana'], titlecase=True)
    assert res == 'Apple and Banana'

@pytest.mark.tier3
def test_natural_list_single_item_titlecase() -> None:
    res = humanize.natural_list(['apple'], titlecase=True)
    assert res == 'Apple'

@pytest.mark.tier3
def test_natural_list_false_titlecase() -> None:
    res = humanize.natural_list(['apple', 'banana'], titlecase=False)
    assert res == 'apple and banana'

@pytest.mark.tier3
def test_natural_list_empty_iterable() -> None:
    res1 = humanize.natural_list([], titlecase=True)
    res2 = humanize.natural_list([], titlecase=False)
    res3 = humanize.natural_list([])
    assert res1 == ''
    assert res2 == ''
    assert res3 == ''
