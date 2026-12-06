You previously produced the implementation of `src/humanize/filesize.py` shown below. Re-read the strict
specification and fix every gap criterion by criterion.

You may only return MINIMAL exact find/replace edits. Each `find` must occur EXACTLY ONCE in the
content below.

=== TASK ===
Add a padding width option to naturalsize

=== STRICT SPECIFICATION ===
Modify the `naturalsize` function signature in `src/humanize/filesize.py` to accept an optional keyword-only argument `width: int | None = None`. If `width` is specified as an integer, the final returned filesize string should be left- or right-padded with spaces to reach at least `width` characters. Specifically, right-align the string within the specified width (or pad on the left side) so that values align nicely when displayed in tables. If `width` is `None` or smaller than the natural string length, return the string unpadded.

=== ACCEPTANCE CRITERIA ===
- Calling naturalsize without the width argument behaves exactly as before.
- Passing width=10 to naturalsize(100) returns a string of length at least 10.
- Passing a width smaller than the natural string length leaves the string unmodified.
- Negative values with width correctly include the negative sign in the padding width calculation.

=== CURRENT CONTENT OF src/humanize/filesize.py ===
```python
"""Bits and bytes related humanization."""

from __future__ import annotations

__lazy_modules__ = {"humanize.i18n"}

from humanize.i18n import _gettext as _
from humanize.i18n import _gettext_noop as N_

suffixes = {
    "decimal": (
        N_("kB"),
        N_("MB"),
        N_("GB"),
        N_("TB"),
        N_("PB"),
        N_("EB"),
        N_("ZB"),
        N_("YB"),
        N_("RB"),
        N_("QB"),
    ),
    "binary": (
        N_("KiB"),
        N_("MiB"),
        N_("GiB"),
        N_("TiB"),
        N_("PiB"),
        N_("EiB"),
        N_("ZiB"),
        N_("YiB"),
        N_("RiB"),
        N_("QiB"),
    ),
    "gnu": "KMGTPEZYRQ",
}


def naturalsize(
    value: float | str,
    binary: bool = False,
    gnu: bool = False,
    format: str = "%.1f",
    *,
    width: int | None = None,
) -> str:
    """Format a number of bytes like a human-readable filesize (e.g. 10 kB).

    By default, decimal suffixes (kB, MB) are used.

    Non-GNU modes are compatible with jinja2's `filesizeformat` filter.

    Examples:
        ```pycon
        >>> naturalsize(3000000)
        '3.0 MB'
        >>> naturalsize(300, False, True)
        '300B'
        >>> naturalsize(3000, False, True)
        '2.9K'
        >>> naturalsize(3000, False, True, "%.3f")
        '2.930K'
        >>> naturalsize(3000, True)
        '2.9 KiB'
        >>> naturalsize(10**28)
        '10.0 RB'
        >>> naturalsize(10**34 * 3)
        '30000.0 QB'
        >>> naturalsize(-4096, True)
        '-4.0 KiB'

        ```

    Args:
        value (int, float, str): Integer to convert.
        binary (bool): If `True`, uses binary suffixes (KiB, MiB) with base
            2<sup>10</sup> instead of 10<sup>3</sup>.
        gnu (bool): If `True`, the binary argument is ignored and GNU-style
            (`ls -sh` style) prefixes are used (K, M) with the 2**10 definition.
        format (str): Custom formatter.

    Returns:
        str: Human readable representation of a filesize.
    """
    if gnu:
        suffix = suffixes["gnu"]
    elif binary:
        suffix = suffixes["binary"]
    else:
        suffix = suffixes["decimal"]

    base = 1024 if (gnu or binary) else 1000
    bytes_ = float(value)
    abs_bytes = abs(bytes_)

    if abs_bytes == 1 and not gnu:
        ret = _("%d Byte") % int(bytes_)
        return ret.rjust(width) if width is not None else ret

    if abs_bytes < base:
        ret = f"{int(bytes_)}B" if gnu else _("%d Bytes") % int(bytes_)
        return ret.rjust(width) if width is not None else ret

    from math import log

    exp = int(min(log(abs_bytes, base), len(suffix)))
    # The suffix is chosen from the unrounded byte count, but `format` rounds the
    # mantissa afterward; rounding can push it up to `base` (e.g. 999999 is
    # 999.999 kB, which formats to "1000.0 kB"). When that happens and a larger
    # suffix is available, step up one suffix so the result reads "1.0 MB".
    if exp < len(suffix) and abs(float(format % (abs_bytes / (base**exp)))) >= base:
        exp += 1
    space = "" if gnu else " "
    ret: str = format % (bytes_ / (base**exp)) + space + _(suffix[exp - 1])
    return ret.rjust(width) if width is not None else ret

```

If nothing needs fixing, return an edit that makes a harmless documentation-only clarification.

Return JSON with keys: edits (list of {"path": "src/humanize/filesize.py", "find": "...", "replace": "..."}),
notes (what you corrected).
