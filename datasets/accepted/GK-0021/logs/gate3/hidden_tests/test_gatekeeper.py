import pytest
import humanize

@pytest.mark.tier1
def test_natural_list_basic():
    assert humanize.natural_list(['one', 'two', 'three']) == 'one, two and three'

@pytest.mark.tier2
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        (['one', 'two', 'three'], 'or', 'one, two or three'),
        (['one', 'two'], '&', 'one & two'),
    ],
)
def test_natural_list_custom_and_word(items, and_word, expected):
    assert humanize.natural_list(items, and_word=and_word) == expected

@pytest.mark.tier3
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        ([], 'and', ''),
        (['one'], 'and', 'one'),
        (['one', 'two'], 'and', 'one and two'),
        (['one', 'two', 'three'], 'and', 'one, two and three'),
        (['one', 'two', 'three'], 'or', 'one, two or three'),
    ],
)
def test_natural_list_strict_behaviour(items, and_word, expected):
    assert humanize.natural_list(items, and_word=and_word) == expected
