You previously produced the implementation of `src/humanize/lists.py` shown below. Re-read the strict
specification and verify the file criterion by criterion, then return the corrected COMPLETE
file content.

=== TASK ===
Add title case option to natural_list

=== STRICT SPECIFICATION ===
Modify the signature and behavior of `natural_list` in `src/humanize/lists.py` to be: `def natural_list(items: Iterable[Any], titlecase: bool = False) -> str:`. When `titlecase` is `True`, each item converted via `str(item)` must have its first character capitalized (i.e. `str(item).capitalize()`) before being joined. If `titlecase` is `False`, the original string representation is used unmodified.

=== ACCEPTANCE CRITERIA ===
- Calling `natural_list(['apple', 'banana', 'cherry'], titlecase=True)` returns `'Apple, Banana and Cherry'`.
- Calling `natural_list(['apple', 'banana'], titlecase=True)` returns `'Apple and Banana'`.
- Calling `natural_list(['apple'], titlecase=True)` returns `'Apple'`.
- Calling `natural_list(['apple', 'banana'], titlecase=False)` returns `'apple and banana'`.
- Calling `natural_list([])` returns `''` regardless of the `titlecase` argument.

=== CURRENT CONTENT OF src/humanize/lists.py ===
```python
"""Lists related humanization."""

from __future__ import annotations

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

__all__ = ["natural_list"]


def natural_list(items: Iterable[Any], titlecase: bool = False) -> str:
    """Natural list.

    Convert an iterable of items into a human-readable string with commas and 'and'.

    Examples:
        >>> natural_list(["one", "two", "three"])
        'one, two and three'
        >>> natural_list(["one", "two"])
        'one and two'
        >>> natural_list(["one"])
        'one'

    Args:
        items (Iterable): An iterable of items.
        titlecase (bool): Whether to capitalize the first character of each item.

    Returns:
        str: A string with commas and 'and' in the right places.
    """
    item_list = [
        str(item).capitalize() if titlecase else str(item)
        for item in items
    ]
    if not item_list:
        return ""
    if len(item_list) == 1:
        return item_list[0]
    elif len(item_list) == 2:
        return f"{item_list[0]} and {item_list[1]}"
    else:
        return ", ".join(item_list[:-1]) + f" and {item_list[-1]}"

```

Fix every gap (missing case, wrong boundary, missing error, wrong return type). If nothing
needs fixing, return the same content unchanged.

Return JSON with keys: files (a list with exactly one object for `src/humanize/lists.py`), notes (what you
corrected, or "no change needed").
