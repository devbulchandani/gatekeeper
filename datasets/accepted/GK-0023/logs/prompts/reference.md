Implement the task below by returning MINIMAL exact text edits to one file.

=== TASK ===
Add a custom separator argument to natural_list

=== STRICT SPECIFICATION (the acceptance contract) ===
Modify the public function `natural_list` in `src/humanize/lists.py` to accept a new keyword-only or optional parameter `and_word: str = 'and'`. The updated signature must be `natural_list(items: Iterable[Any], and_word: str = 'and') -> str`. When `items` contains an iterable, the conjunction connecting the last two elements when there are two or more items must be `f" {and_word} "` instead of hardcoded `' and '`. If `items` has 1 item, it returns the item string as before. If `items` is empty, it returns `''`. If `and_word` is passed as a custom string (e.g. `'or'` or `'&'`), it must be correctly interpolated into the resulting string separating the final two elements.

=== ACCEPTANCE CRITERIA ===
- Calling `natural_list(['one', 'two', 'three'])` without arguments returns `'one, two and three'`, preserving existing default behaviour.
- Calling `natural_list(['one', 'two', 'three'], and_word='or')` returns `'one, two or three'.
- Calling `natural_list(['one', 'two'], and_word='&')` returns `'one & two'.
- Calling `natural_list(['one'])` returns `'one'`, regardless of `and_word` argument value.
- Calling `natural_list([])` returns `''`, regardless of `and_word` argument value.

=== FILE TO EDIT: src/humanize/lists.py ===
```python
"""Lists related humanization."""

from __future__ import annotations

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable
    from typing import Any

__all__ = ["natural_list"]


def natural_list(items: Iterable[Any]) -> str:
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

    Returns:
        str: A string with commas and 'and' in the right places.
    """
    item_list = [str(item) for item in items]
    if not item_list:
        return ""
    if len(item_list) == 1:
        return item_list[0]
    elif len(item_list) == 2:
        return f"{item_list[0]} and {item_list[1]}"
    else:
        return ", ".join(item_list[:-1]) + f" and {item_list[-1]}"

```

=== RULES ===
- Return edits as exact find/replace pairs. `find` must be a substring that occurs EXACTLY ONCE
  in the file above — include 2-4 lines of surrounding context so it is unambiguous.
- Keep each `find` block small (under ~40 lines). Do not rewrite the whole file, do not reorder
  functions, do not reformat unrelated code, and do not change comments unless required.
- `replace` is the new text for exactly that region. Preserve indentation and line endings.
- Add imports as their own edit if needed.
- Do not add third-party dependencies, network access, or test files.
- Implement every acceptance criterion that this file participates in.

Return JSON with keys: edits (list of {"path": "src/humanize/lists.py", "find": "...", "replace": "..."}),
notes (short summary).
