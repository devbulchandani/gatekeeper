import pytest
import humanize

@pytest.mark.tier1
def test_natural_list_default_conjunction_preservation():
    assert humanize.natural_list(['a', 'b', 'c']) == 'a, b and c'

@pytest.mark.tier2
def test_natural_list_custom_conjunction():
    assert humanize.natural_list(['a', 'b', 'c'], conjunction='or') == 'a, b or c'

@pytest.mark.tier3
def test_natural_list_two_items_custom_conjunction():
    assert humanize.natural_list(['a', 'b'], conjunction='or') == 'a or b'

@pytest.mark.tier3
def test_natural_list_single_item_custom_conjunction():
    assert humanize.natural_list(['a'], conjunction='or') == 'a'

@pytest.mark.tier3
def test_natural_list_empty_iterable_custom_conjunction():
    assert humanize.natural_list([], conjunction='or') == ''
