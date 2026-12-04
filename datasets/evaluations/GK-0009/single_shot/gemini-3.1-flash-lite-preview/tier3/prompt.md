Implement the following task in the repository. Return the COMPLETE new content of every
file you change (not a diff).

=== TASK (specificity tier: tier3) ===
Modify the public function `natural_list(items: Iterable[Any], conjunction: str = "and") -> str` in `src/humanize/lists.py` (and re-export/import appropriately if needed, though `__init__.py` imports functions rather than defining them, ensure public exposure remains correct). If `items` has 1 item, return the item as a string. If 2 items, join them using `f"{item_list[0]} {conjunction} {item_list[1]}"`. If 3 or more items, join all items except the last with commas, and join the last item using `f"{conjunction} {item_list[-1]}"`. If `conjunction` is not provided, it must default to `'and'` exactly preserving previous output.

=== REPOSITORY FILES ===
LICENCE
README.md
RELEASING.md
docs/css/code_select.css
docs/filesize.md
docs/i18n.md
docs/index.md
docs/lists.md
docs/number.md
docs/requirements.txt
docs/time.md
mkdocs.yml
pyproject.toml
requirements-mypy.txt
scripts/update-translations.sh
src/humanize/__init__.py
src/humanize/_version.py
src/humanize/filesize.py
src/humanize/i18n.py
src/humanize/lists.py
src/humanize/locale/ar/LC_MESSAGES/humanize.po
src/humanize/locale/bn_BD/LC_MESSAGES/humanize.po
src/humanize/locale/ca_ES/LC_MESSAGES/humanize.po
src/humanize/locale/da_DK/LC_MESSAGES/humanize.po
src/humanize/locale/de_DE/LC_MESSAGES/humanize.po
src/humanize/locale/el_GR/LC_MESSAGES/humanize.po
src/humanize/locale/eo/LC_MESSAGES/humanize.po
src/humanize/locale/es_ES/LC_MESSAGES/humanize.po
src/humanize/locale/eu/LC_MESSAGES/humanize.po
src/humanize/locale/fa_IR/LC_MESSAGES/humanize.po
src/humanize/locale/fi_FI/LC_MESSAGES/humanize.po
src/humanize/locale/fr_FR/LC_MESSAGES/humanize.po
src/humanize/locale/he_IL/LC_MESSAGES/humanize.po
src/humanize/locale/hu_HU/LC_MESSAGES/humanize.po
src/humanize/locale/id_ID/LC_MESSAGES/humanize.po
src/humanize/locale/it_IT/LC_MESSAGES/humanize.po
src/humanize/locale/ja_JP/LC_MESSAGES/humanize.po
src/humanize/locale/ko_KR/LC_MESSAGES/humanize.po
src/humanize/locale/lv/LC_MESSAGES/humanize.po
src/humanize/locale/nb/LC_MESSAGES/humanize.po
src/humanize/locale/nl_NL/LC_MESSAGES/humanize.po
src/humanize/locale/pl_PL/LC_MESSAGES/humanize.po
src/humanize/locale/pt_BR/LC_MESSAGES/humanize.po
src/humanize/locale/pt_PT/LC_MESSAGES/humanize.po
src/humanize/locale/ru_RU/LC_MESSAGES/humanize.po
src/humanize/locale/si_LK/LC_MESSAGES/humanize.po
src/humanize/locale/sk_SK/LC_MESSAGES/humanize.po
src/humanize/locale/sl_SI/LC_MESSAGES/humanize.po
src/humanize/locale/sv_SE/LC_MESSAGES/humanize.po
src/humanize/locale/tlh/LC_MESSAGES/humanize.po
src/humanize/locale/tr_TR/LC_MESSAGES/humanize.po
src/humanize/locale/uk_UA/LC_MESSAGES/humanize.po
src/humanize/locale/uz/LC_MESSAGES/humanize.po
src/humanize/locale/vi_VN/LC_MESSAGES/humanize.po
src/humanize/locale/zh_CN/LC_MESSAGES/humanize.po
src/humanize/locale/zh_HK/LC_MESSAGES/humanize.po
src/humanize/number.py
src/humanize/py.typed
src/humanize/time.py
tests/__init__.py
tests/test_benchmarks.py
tests/test_filesize.py
tests/test_i18n.py
tests/test_lists.py
tests/test_number.py
tests/test_time.py
tox.ini

=== CURRENT CONTENTS OF THE RELEVANT FILES ===
### FILE: src/humanize/lists.py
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

### FILE: src/humanize/__init__.py
```python
"""Main package for humanize."""

from __future__ import annotations

__lazy_modules__ = {
    "humanize._version",
    "humanize.filesize",
    "humanize.i18n",
    "humanize.lists",
    "humanize.number",
    "humanize.time",
}

from humanize.filesize import naturalsize
from humanize.i18n import activate, deactivate, decimal_separator, thousands_separator
from humanize.lists import natural_list
from humanize.number import (
    apnumber,
    clamp,
    fractional,
    intcomma,
    intword,
    metric,
    ordinal,
    scientific,
)
from humanize.time import (
    naturaldate,
    naturalday,
    naturaldelta,
    naturaltime,
    precisedelta,
)

from ._version import __version__

__all__ = [
    "__version__",
    "activate",
    "apnumber",
    "clamp",
    "deactivate",
    "decimal_separator",
    "fractional",
    "intcomma",
    "intword",
    "metric",
    "natural_list",
    "naturaldate",
    "naturalday",
    "naturaldelta",
    "naturalsize",
    "naturaltime",
    "ordinal",
    "precisedelta",
    "scientific",
    "thousands_separator",
]

```

=== IMPORT CONTEXT ===
These packages are importable after the task is implemented: `import humanize`, `import tests`

=== RULES ===
- Only modify Python source files that already exist in the repository.
- Do not modify or create tests.
- Do not add third-party dependencies or network calls.
- Keep all other behaviour intact.

Return JSON with keys: files (list of {"path": <repository-relative path>, "content":
<complete file content>}), notes (short summary).
