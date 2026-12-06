You previously produced the implementation of `src/humanize/lists.py` shown below. Re-read the strict
specification and fix every gap criterion by criterion.

You may only return MINIMAL exact find/replace edits. Each `find` must occur EXACTLY ONCE in the
content below.

=== TASK ===
Add a custom separator argument to natural_list

=== STRICT SPECIFICATION ===
Modify the public function `natural_list` in `src/humanize/lists.py` to accept an optional keyword argument `and_word: str = 'and'`. The signature becomes `natural_list(items: Iterable[Any], and_word: str = 'and') -> str`. When the iterable contains two items, they should be joined as f"{item_list[0]} {and_word} {item_list[1]}". When the iterable contains three or more items, the last two items should be joined using f"{and_word} {item_list[-1]}" (preceded by commas). If the iterable is empty, return an empty string. If it contains a single item, return that item as a string without using `and_word`.

=== ACCEPTANCE CRITERIA ===
- Calling natural_list(['one', 'two', 'three']) returns 'one, two and three'
- Calling natural_list(['one', 'two', 'three'], and_word='or') returns 'one, two or three'
- Calling natural_list(['one', 'two'], and_word='&') returns 'one & two'
- Calling natural_list(['one']) returns 'one'
- Calling natural_list([]) returns ''

=== CURRENT CONTENT OF src/humanize/lists.py ===
```python
"""Lists related humanization."""

from __future__ import annotations

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

__all__ = ["natural_list"]


def natural_list(items: Iterable[Any], and_word: str = 'and') -> str:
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
        and_word (str): Word to use before the last item.

    Returns:
        str: A string with commas and 'and' in the right places.
    """
    item_list = [str(item) for item in items]
    if not item_list:
        return ""
    if len(item_list) == 1:
        return item_list[0]
    elif len(item_list) == 2:
        return f"{item_list[0]} {and_word} {item_list[1]}"
    else:
        return ", ".join(item_list[:-1]) + f" {and_word} {item_list[-1]}"

```

If nothing needs fixing, return an edit that makes a harmless documentation-only clarification.

Return JSON with keys: edits (list of {"path": "src/humanize/lists.py", "find": "...", "replace": "..."}),
notes (what you corrected).
