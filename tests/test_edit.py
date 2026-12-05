"""Unit tests for the exact find/replace edit protocol."""

from __future__ import annotations

import pytest

from core.edit import EditError, TextEdit, apply_text_edits


SOURCE = '''\
def greet(name, excited=False):
    return f"hello {name}"


def farewell(name):
    return f"bye {name}"
'''


def test_single_edit_applies_exactly_once() -> None:
    updated = apply_text_edits(
        SOURCE, [TextEdit(find='return f"bye {name}"', replace='return f"goodbye {name}"')]
    )
    assert 'return f"goodbye {name}"' in updated
    assert 'return f"bye {name}"' not in updated


def test_multiple_edits_apply_in_order() -> None:
    updated = apply_text_edits(
        SOURCE,
        [
            TextEdit(find="def greet(name, excited=False):", replace="def greet(name, excited=False, upper=False):"),
            TextEdit(find="return f\"hello {name}\"", replace="return f\"HELLO {name}\""),
        ],
    )
    assert "upper=False" in updated
    assert 'return f"HELLO {name}"' in updated


def test_missing_find_text_is_rejected() -> None:
    with pytest.raises(EditError, match="does not occur"):
        apply_text_edits(SOURCE, [TextEdit(find="def missing():", replace="def found():")])


def test_ambiguous_find_text_is_rejected() -> None:
    with pytest.raises(EditError, match="occurs 2 times"):
        apply_text_edits(SOURCE, [TextEdit(find="return f", replace="X")])


def test_edit_without_change_is_rejected() -> None:
    with pytest.raises(EditError, match="no change"):
        apply_text_edits(SOURCE, [TextEdit(find="def farewell(name):", replace="def farewell(name):")])


def test_empty_find_is_rejected() -> None:
    with pytest.raises(EditError, match="find text is empty"):
        apply_text_edits(SOURCE, [TextEdit(find="", replace="x")])


def test_no_edits_is_rejected() -> None:
    with pytest.raises(EditError, match="no edits"):
        apply_text_edits(SOURCE, [])
