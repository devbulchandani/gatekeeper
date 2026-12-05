"""Exact text-edit application (find/replace protocol).

Rewriting a large file in one model response is fragile: a single misplaced brace produces an
unparseable file and the whole generation fails. The edit protocol asks for small, exact
find/replace operations instead, which are applied here under strict rules:

* the ``find`` text must occur exactly once in the file (otherwise the edit is ambiguous),
* edits are applied in order, and
* the result must still parse (checked by the caller with ``ast.parse``).
"""

from __future__ import annotations

from dataclasses import dataclass


class EditError(ValueError):
    """Raised when an edit set cannot be applied unambiguously."""


@dataclass(frozen=True)
class TextEdit:
    find: str
    replace: str


def apply_text_edits(source: str, edits: list[TextEdit]) -> str:
    if not edits:
        raise EditError("no edits supplied")
    result = source
    for index, edit in enumerate(edits, start=1):
        if not edit.find:
            raise EditError(f"edit {index}: find text is empty")
        occurrences = result.count(edit.find)
        if occurrences == 0:
            raise EditError(
                f"edit {index}: find text does not occur in the file "
                f"(first line: {edit.find.splitlines()[0][:80]!r})"
            )
        if occurrences > 1:
            raise EditError(
                f"edit {index}: find text occurs {occurrences} times; include more surrounding "
                f"context so the edit is unambiguous (first line: {edit.find.splitlines()[0][:80]!r})"
            )
        result = result.replace(edit.find, edit.replace, 1)
    if result == source:
        raise EditError("edits produced no change")
    return result
