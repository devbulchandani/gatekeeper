Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to naturalsize to use shorter or abbreviated single-character file size suffixes instead of the standard unit strings.

=== TIER 2 (standard) ===
Enhance the `naturalsize` function in `src/humanize/filesize.py` by adding an optional keyword argument `abbreviated: bool = False`. When `abbreviated` is set to `True`, file sizes should use shortened single-letter symbols (e.g., 'K', 'M', 'G', 'T') instead of multi-character suffixes like 'kB', 'MB', 'KiB', or 'MiB', while respecting the binary/decimal base rules.

=== TIER 3 (strict) ===
Add the keyword argument `abbreviated: bool = False` to the public function `naturalsize(value: float | str, binary: bool = False, gnu: bool = False, format: str = '%.1f', abbreviated: bool = False) -> str` in `src/humanize/filesize.py`. When `abbreviated=True` and `binary=False`, use decimal abbreviation suffixes ('B', 'K', 'M', 'G', 'T', 'P', 'E', 'Z', 'Y', 'R', 'Q'). When `abbreviated=True` and `binary=True`, use binary abbreviation suffixes ('B', 'Ki', 'Mi', 'Gi', 'Ti', 'Pi', 'Ei', 'Zi', 'Yi', 'Ri', 'Qi') or similar standard short forms, or ensure single letter uppercase symbols apply across decimal/binary modes appropriately (e.g. mapping decimal suffixes like kB/MB to K/M when abbreviated, while keeping spacing rules consistent with the gnu/binary parameters). Specifically, if `abbreviated=True`, derive the symbol set such that suffixes become single uppercase letters for decimal/binary (e.g., 'K', 'M', 'G' for decimal or binary if gnu is not requested, or adapting the suffix tuple to single-character forms). Ensure calling `naturalsize` without `abbreviated` retains exact backwards compatibility.

=== HIDDEN TEST MODULE ===
```python
"""Independent pytest module for humanize.filesize.naturalsize abbreviated parameter."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_naturalsize_tier1_default_backwards_compatibility() -> None:
    """Calling naturalsize without arguments returns standard output (Tier 1)."""
    assert humanize.naturalsize(3000000) == "3.0 MB"


@pytest.mark.tier2
def test_naturalsize_tier2_abbreviated_decimal() -> None:
    """Calling naturalsize with abbreviated=True returns abbreviated decimal suffix (Tier 2)."""
    assert humanize.naturalsize(3000000, abbreviated=True) == "3.0 M"


@pytest.mark.tier3
def test_naturalsize_tier3_binary_abbreviated() -> None:
    """Calling naturalsize with binary=True and abbreviated=True returns binary abbreviated suffix (Tier 3)."""
    result = humanize.naturalsize(3000, binary=True, abbreviated=True)
    assert result in ("2.9 Ki", "2.9 K")

```

=== CHECKS ===
1. Every assertion must be supported by the tier of the test that makes it (or a lower tier).
   Tests are three-tier cumulative: tier2 tests may use tier1 and tier2 statements; tier3 tests
   may use any tier; tier1 tests may only use tier1 statements.
2. No test may assume an undocumented public signature (name, parameters, defaults, return type).
3. No test may require an exact error *message* unless the specification states one. Error
   *types* are acceptable when the specification states or clearly implies them.
4. No test may assert private attributes, internal helper functions, module layout, or log text.
5. A test must not enforce a requirement that appears only in a higher tier.
6. Tests must not be mutually contradictory.

Report every problematic assertion. Be precise; do not invent problems, but do not ignore
real ones. If the module is fully aligned, pass with an empty issue list.

Return JSON with keys: passed (bool), flagged_assertions (list of short strings),
issues (list of objects with test_name, tier, assertion, issue), summary (one paragraph).
