Write an independent pytest module for the task below. You are writing the hidden
acceptance suite: the feature is NOT implemented yet in the repository shown, and a
correct implementation must make your tests pass.

=== REPOSITORY SUMMARY ===
Python files: 13
Total lines of code: 3719
Test files: tests/__init__.py, tests/test_benchmarks.py, tests/test_filesize.py, tests/test_i18n.py, tests/test_lists.py, tests/test_number.py, tests/test_time.py
Package roots: src, tests
Dependency files: pyproject.toml
Entry points: none

Top-level module structure:
- src/humanize/time.py (702 LOC) classes=['Unit'] functions=['Unit.__lt__', '_now', '_abs_timedelta', '_date_and_delta', 'naturaldelta', 'naturaltime', '_convert_aware_datetime', 'naturalday', 'naturaldate', '_quotient_and_remainder', '_suitable_minimum_unit', '_suppress_lower_units']
- src/humanize/number.py (615 LOC) functions=['_format_not_finite', 'ordinal', 'intcomma', 'intword', 'apnumber', 'fractional', 'scientific', 'clamp', 'metric']
- src/humanize/i18n.py (214 LOC) functions=['_get_default_locale_path', 'get_translation', 'activate', 'deactivate', '_gettext', '_pgettext', '_ngettext', '_gettext_noop', '_ngettext_noop', '_pgettext_noop', 'thousands_separator', 'decimal_separator']
- src/humanize/filesize.py (112 LOC) functions=['naturalsize']
- src/humanize/__init__.py (59 LOC)
- src/humanize/lists.py (41 LOC) functions=['natural_list']

Repository files:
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

=== IMPORT CONTEXT ===
These packages are importable after the task is implemented: `import humanize`, `import tests`

=== STARTER CODE (the files the implementer may change) ===
### FILE: src/humanize/filesize.py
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
        return _("%d Byte") % int(bytes_)

    if abs_bytes < base:
        return f"{int(bytes_)}B" if gnu else _("%d Bytes") % int(bytes_)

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
    return ret

```

=== TESTING CONVENTIONS IN THIS REPOSITORY ===
Existing test files (follow their style where sensible, but write a standalone pytest module):

### tests/__init__.py
```python

```

### tests/test_benchmarks.py
```python
"""Benchmarks run via pytest-codspeed."""

from __future__ import annotations

import datetime as dt

import pytest

import humanize

TYPE_CHECKING = False
if TYPE_CHECKING:
    from pytest_codspeed import BenchmarkFixture


@pytest.fixture(scope="session", autouse=True)
def _warmup_i18n() -> None:
    # Touch i18n-backed functions once so lazy gettext catalog loading
    # is not attributed to the first benchmarked call.
    humanize.naturaltime(dt.datetime.now() - dt.timedelta(seconds=1))
    humanize.naturalday(dt.date.today())


def test_apnumber(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.apnumber, 7)


def test_clamp(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.clamp, 0.5, "{:.0%}", 0.1, 0.9)


def test_fractional(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.fractional, 1.5)


def test_intcomma(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.intcomma, 1_234_567_890)


def test_intword(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.intword, 1_234_567_890)


def test_metric(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.metric, 1500, "W")


def test_natural_list(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.natural_list, ["one", "two", "three", "four"])


def test_naturaldate(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.naturaldate, dt.date.today() - dt.timedelta(days=30))


def test_naturalday(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.naturalday, dt.date.today() - dt.timedelta(days=1))


def test_naturaldelta(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.naturaldelta, dt.timedelta(hours=3, minutes=27))


def test_naturalsize(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.naturalsize, 1_234_567_890)


def test_naturaltime(benchmark: BenchmarkFixture) -> None:
    when = dt.datetime.now() - dt.timedelta(hours=3, minutes=27)
    benchmark(humanize.naturaltime, when)


def test_ordinal(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.ordinal, 123)


def test_precisedelta(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.precisedelta, dt.timedelta(days=2, hours=3, seconds=4))


def test_scientific(benchmark: BenchmarkFixture) -> None:
    benchmark(humanize.scientific, -1.234e-50)

```

### tests/test_filesize.py
```python
"""Tests for filesize humanizing."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.parametrize(
    "test_args, expected",
    [
        ([300], "300 Bytes"),
        (["1000"], "1.0 kB"),
        ([10**3], "1.0 kB"),
        ([10**6], "1.0 MB"),
        ([10**9], "1.0 GB"),
        ([10**12], "1.0 TB"),
        ([10**15], "1.0 PB"),
        ([10**18], "1.0 EB"),
        ([10**21], "1.0 ZB"),
        ([10**24], "1.0 YB"),
        ([10**27], "1.0 RB"),
        ([10**30], "1.0 QB"),
        ([1000**1 * 31], "31.0 kB"),
        ([1000**2 * 32], "32.0 MB"),
        ([1000**3 * 33], "33.0 GB"),
        ([1000**4 * 34], "34.0 TB"),
        ([1000**5 * 35], "35.0 PB"),
        ([1000**6 * 36], "36.0 EB"),
        ([1000**7 * 37], "37.0 ZB"),
        ([1000**8 * 38], "38.0 YB"),
        ([1000**9 * 39], "39.0 RB"),
        ([1000**10 * 40], "40.0 QB"),
        ([300, True], "300 Bytes"),
        ([1024**1 * 31, True], "31.0 KiB"),
        ([1024**2 * 32, True], "32.0 MiB"),
        ([1024**3 * 33, True], "33.0 GiB"),
        ([1024**4 * 34, True], "34.0 TiB"),
        ([1024**5 * 35, True], "35.0 PiB"),
        ([1024**6 * 36, True], "36.0 EiB"),
        ([1024**7 * 37, True], "37.0 ZiB"),
        ([1024**8 * 38, True], "38.0 YiB"),
        ([1024**9 * 39, True], "39.0 RiB"),
        ([1024**10 * 40, True], "40.0 QiB"),
        ([1000**1 * 31, True], "30.3 KiB"),
        ([1000**2 * 32, True], "30.5 MiB"),
        ([1000**3 * 33, True], "30.7 GiB"),
        ([1000**4 * 34, True], "30.9 TiB"),
        ([1000**5 * 35, True], "31.1 PiB"),
        ([1000**6 * 36, True], "31.2 EiB"),
        ([1000**7 * 37, True], "31.3 ZiB"),
        ([1000**8 * 38, True], "31.4 YiB"),
        ([1000**9 * 39, True], "31.5 RiB"),
        ([1000**10 * 40, True], "31.6 QiB"),
        ([1000**1 * 31, False, True], "30.3K"),
        ([1000**2 * 32, False, True], "30.5M"),
        ([1000**3 * 33, False, True], "30.7G"),
        ([1000**4 * 34, False, True], "30.9T"),
        ([1000**5 * 35, False, True], "31.1P"),
        ([1000**6 * 36, False, True], "31.2E"),
        ([1000**7 * 37, False, True], "31.3Z"),
        ([1000**8 * 38, False, True], "31.4Y"),
        ([1000**9 * 39, False, True], "31.5R"),
        ([1000**10 * 40, False, True], "31.6Q"),
        ([300, False, True], "300B"),
        ([3000, False, True], "2.9K"),
        ([3000000, False, True], "2.9M"),
        ([1024, False, True], "1.0K"),
        ([1, False, False], "1 Byte"),
        ([1.0, False, False], "1 Byte"),
        (["1", False, False], "1 Byte"),
        ([3141592, False, False, "%.2f"], "3.14 MB"),
        ([3000, False, True, "%.3f"], "2.930K"),
        ([3000000000, False, True, "%.0f"], "3G"),
        ([10**26 * 30, True, False, "%.3f"], "2.423 RiB"),
        ([1.123456789], "1 Bytes"),
        ([1.123456789 * 10**3], "1.1 kB"),
        ([1.123456789 * 10**6], "1.1 MB"),
        ([1.123456789, False, True], "1B"),
        ([1.123456789 * 10**3, False, True], "1.1K"),
        ([1.123456789 * 10**6, False, True], "1.1M"),
        # Rounding must not leave the mantissa at the base while a larger suffix
        # is available: 999999 is 999.999 kB, which the "%.1f" format rounds to
        # 1000.0 and must carry into 1.0 MB rather than render as "1000.0 kB".
        ([999999], "1.0 MB"),
        ([999999999], "1.0 GB"),
        ([999999999999], "1.0 TB"),
        ([1024**2 - 1, True], "1.0 MiB"),
        ([1024**3 - 1, True], "1.0 GiB"),
        ([1024**2 - 1, False, True], "1.0M"),
    ],
)
def test_naturalsize(
```

=== TASK SPECIFICATIONS (increasing specificity) ===
TIER 1 (vague):
Add an option to naturalsize to use shorter or abbreviated single-character file size suffixes instead of the standard unit strings.

TIER 2 (standard):
Enhance the `naturalsize` function in `src/humanize/filesize.py` by adding an optional keyword argument `abbreviated: bool = False`. When `abbreviated` is set to `True`, file sizes should use shortened single-letter symbols (e.g., 'K', 'M', 'G', 'T') instead of multi-character suffixes like 'kB', 'MB', 'KiB', or 'MiB', while respecting the binary/decimal base rules.

TIER 3 (strict):
Add the keyword argument `abbreviated: bool = False` to the public function `naturalsize(value: float | str, binary: bool = False, gnu: bool = False, format: str = '%.1f', abbreviated: bool = False) -> str` in `src/humanize/filesize.py`. When `abbreviated=True` and `binary=False`, use decimal abbreviation suffixes ('B', 'K', 'M', 'G', 'T', 'P', 'E', 'Z', 'Y', 'R', 'Q'). When `abbreviated=True` and `binary=True`, use binary abbreviation suffixes ('B', 'Ki', 'Mi', 'Gi', 'Ti', 'Pi', 'Ei', 'Zi', 'Yi', 'Ri', 'Qi') or similar standard short forms, or ensure single letter uppercase symbols apply across decimal/binary modes appropriately (e.g. mapping decimal suffixes like kB/MB to K/M when abbreviated, while keeping spacing rules consistent with the gnu/binary parameters). Specifically, if `abbreviated=True`, derive the symbol set such that suffixes become single uppercase letters for decimal/binary (e.g., 'K', 'M', 'G' for decimal or binary if gnu is not requested, or adapting the suffix tuple to single-character forms). Ensure calling `naturalsize` without `abbreviated` retains exact backwards compatibility.

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
- Calling `naturalsize(3000000)` without arguments returns '3.0 MB' (default behaviour preserved).
- Calling `naturalsize(3000000, abbreviated=True)` returns '3.0 M' using the abbreviated decimal suffix.
- Calling `naturalsize(3000, binary=True, abbreviated=True)` returns '2.9 Ki' (or '2.9 K' depending on binary abbreviation mapping).
- Passing an invalid or non-numeric value with `abbreviated=True` handles errors identically to standard `naturalsize`.

=== TIER DISCIPLINE (critical) ===
Each test must be decorated with exactly ONE of @pytest.mark.tier1,
@pytest.mark.tier2 or @pytest.mark.tier3. The tiers are cumulative: a test may only
assert behaviour that is stated in its own tier or a lower tier.
- tier1 tests: only what tier1 states (the basic intended outcome). Do not assert
  function names, parameter names, error messages or edge cases that tier1 does not state.
- tier2 tests: tier1 behaviour plus the behaviour tier2 explicitly documents.
- tier3 tests: anything tier3 explicitly documents, including exact signatures, boundary
  conditions and error types.
Only exercise public functions, classes and methods that the tier you are asserting actually
names. If the specification does not mention a method, do not test that method's behaviour.
Be conservative: assert only the documented input -> output behaviour. Do NOT assert side
effects that the specification does not state (state removal, cache invalidation, ordering,
re-creation, exact repr, or "the old behaviour must be gone") unless it is written down.
Never assert an error *message* unless the specification states that message.
Never assert private attributes, internal helpers, log output, or file layout unless the
specification requires it. A more precise tier must not make a lower-tier test fail.

=== HARD REQUIREMENTS ===
- The module is `tests/test_gatekeeper.py`. Use `import pytest` and import the repository
  package through its public API only.
- Write EXACTLY ONE test per acceptance criterion listed above, and do not test behaviour
  that is not in that list. Each criterion gets its own test function with a descriptive
  `test_...` name. At least one test must be marked tier1, at least one tier2 and at least
  one tier3; mark each test with the LOWEST tier whose text states that criterion.
- Tests must be deterministic and fast (< 2 seconds total).
- If the change adds an optional argument or a new default, include a test that calls the API
  exactly as it was called before the change (no new argument) on non-trivial input, so the
  default value itself is pinned, plus a test using the non-default value.
- No network, subprocess, threads, sleeps, or third-party libraries beyond the repository's
  own dependencies and pytest.
- Tests must FAIL on the current starter code because the feature is missing, and PASS on a
  correct implementation.
- Do not create fixtures that hide assertions; keep each test independent.

=== EXAMPLE SHAPE ===
import pytest
from <package> import <public name>

@pytest.mark.tier1
def test_<behaviour>():
    ...
Return JSON with keys: content (the complete Python module as a string), notes.
