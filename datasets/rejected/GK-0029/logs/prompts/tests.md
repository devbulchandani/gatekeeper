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
### FILE: src/humanize/time.py
```python
"""Time humanizing functions.

These are largely borrowed from Django's `contrib.humanize`.
"""

from __future__ import annotations

__lazy_modules__ = {"humanize.i18n", "humanize.number"}

from enum import Enum
from functools import total_ordering

from .i18n import _gettext as _
from .i18n import _ngettext
from .number import intcomma

TYPE_CHECKING = False
if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import Iterable
    from typing import Any

__all__ = [
    "naturaldate",
    "naturalday",
    "naturaldelta",
    "naturaltime",
    "precisedelta",
]


@total_ordering
class Unit(Enum):
    MICROSECONDS = 0
    MILLISECONDS = 1
    SECONDS = 2
    MINUTES = 3
    HOURS = 4
    DAYS = 5
    MONTHS = 6
    YEARS = 7

    def __lt__(self, other: Any) -> Any:
        if self.__class__ is other.__class__:
            return self.value < other.value
        return NotImplemented


def _now() -> dt.datetime:
    import datetime as dt

    return dt.datetime.now()  # naive local time is intentional


def _abs_timedelta(delta: dt.timedelta) -> dt.timedelta:
    """Return an "absolute" value for a timedelta, always representing a time distance.

    Args:
        delta (datetime.timedelta): Input timedelta.

    Returns:
        datetime.timedelta: Absolute timedelta.
    """
    return abs(delta)


def _date_and_delta(
    value: Any, *, now: dt.datetime | None = None, precise: bool = False
) -> tuple[Any, Any]:
    """Turn a value into a date and a timedelta which represents how long ago it was.

    If that's not possible, return `(None, value)`.
    """
    import datetime as dt

    if not now:
        now = _now()
    if isinstance(value, dt.datetime):
        date = value
        delta = now - value
    elif isinstance(value, dt.timedelta):
        date = now - value
        delta = value
    else:
        try:
            value = value if precise else round(value)
            delta = dt.timedelta(seconds=value)
            date = now - delta
        except (ValueError, TypeError):
            return None, value
    return date, _abs_timedelta(delta)


def naturaldelta(
    value: dt.timedelta | float,
    months: bool = True,
    minimum_unit: str = "seconds",
) -> str:
    """Return a natural representation of a timedelta or number of seconds.

    This is similar to `naturaltime`, but does not add tense to the result.

    The timedelta will be rounded to the nearest unit that makes sense.

    Args:
        value (datetime.timedelta, int or float): A timedelta or a number of seconds.
        months (bool): If `True`, then a number of months (based on 30.5 days) will be
            used for fuzziness between years.
        minimum_unit (str): The lowest unit that can be used.

    Returns:
        str (str or `value`): A natural representation of the amount of time
            elapsed unless `value` is not datetime.timedelta or cannot be
            converted to int (cannot be float due to 'inf' or 'nan').
            In that case, a `value` is returned unchanged.

    Raises:
        OverflowError: If `value` is too large to convert to datetime.timedelta.

    Examples:
        Compare two timestamps in a custom local timezone::

        ```pycon
        >>> import datetime as dt
        >>> from dateutil.tz import gettz

        >>> berlin = gettz("Europe/Berlin")
        >>> now = dt.datetime.now(tz=berlin)
        >>> later = now + dt.timedelta(minutes=30)

        >>> naturaldelta(later - now)
        '30 minutes'

        ```

    """
    import datetime as dt

    tmp = Unit[minimum_unit.upper()]
    if tmp not in (Unit.SECONDS, Unit.MILLISECONDS, Unit.MICROSECONDS):
        msg = f"Minimum unit '{minimum_unit}' not supported"
        raise ValueError(msg)
    min_unit = tmp

    if isinstance(value, dt.timedelta):
        delta = value
    else:
        try:
            int(value)  # Explicitly don't support string such as "NaN" or "inf"
            value = float(value)
            delta = dt.timedelta(seconds=value)
        except (ValueError, TypeError):
            return str(value)
        except OverflowError:
            # `int(value)` raises OverflowError for non-finite floats (inf/-inf),
            # which, like NaN, are returned unchanged. A too-large *finite* value
            # (whose OverflowError comes from `timedelta`) is still raised, per
            # the documented `OverflowError` contract.
            import math

            if not math.isfinite(value):
                return str(value)
            raise

    use_months = months

    delta = abs(delta)
    years = delta.days // 365
    days = delta.days % 365
    num_months = round(days / 30.5)

    if years == 0 and days < 1:
        if delta.seconds == 0:
            if min_unit == Unit.MICROSECONDS and delta.microseconds < 1000:
                return (
                    _ngettext("%d microsecond", "%d microseconds", delta.microseconds)
                    % delta.microseconds
                )

            if min_unit == Unit.MILLISECONDS or (
                min_unit == Unit.MICROSECONDS and 1000 <= delta.microseconds < 1_000_000
            ):
                milliseconds = delta.microseconds / 1000
                return (
                    _ngettext("%d millisecond", "%d milliseconds", int(milliseconds))
                    % milliseconds
                )
            return _("a moment")

        if delta.seconds == 1:
            return _("a second")

        if delta.seconds < 60:
            return _ngettext("%d second", "%d seconds", delta.seconds) % delta.seconds

        if 60 <= delta.seconds < 3600:
            minutes = round(delta.seconds / 60)
            if minutes == 1:
                return _("a minute")

            if minutes == 60:
                return _("an hour")

            return _ngettext("%d minute", "%d minutes", minutes) % minutes

        if 3600 <= delta.seconds:
            hours = round(delta.seconds / 3600)
            if hours == 1:
                return _("an hour")

            if hours == 24:
                return _("a day")

            return _ngettext("%d hour", "%d hours", hours) % hours

    elif years == 0:
        if days == 1:
            return _("a day")

        if not use_months:
            return _ngettext("%d day", "%d days", days) % days

        if num_months == 0:
            return _ngettext("%d day", "%d days", days) % days

        if num_months == 1:
            return _("a month")

        if num_months == 12:
            return _("a year")

        return _ngettext("%d month", "%d months", num_months) % num_months

    elif years == 1:
        if num_months == 0 and days == 0:
            return _("a year")

        if num_months == 0:
            return _ngettext("1 year, %d day", "1 year, %d days", days) % days

        if use_months:
            if num_months == 1:
                return _("1 year, 1 month")

            if num_months == 12:
                years += 1
                return _ngettext("%d year", "%d years", years) % years

            return (
                _ngettext("1 year, %d month", "1 year, %d months", num_months)
                % num_months
            )

        return _ngettext("1 year, %d day", "1 year, %d days", days) % days

    years = round(delta.days / 365)
    return _ngettext("%d year", "%d years", years).replace("%d", "%s") % intcomma(years)


def naturaltime(
    value: dt.datetime | dt.timedelta | float,
    future: bool = False,
    months: bool = True,
    minimum_unit: str = "seconds",
    when: dt.datetime | None = None,
) -> str:
    """Return a natural representation of a time in a resolution that makes sense.

    This is more or less compatible with Django's `naturaltime` filter.

    The time will be rounded to the nearest unit that makes sense.

    Args:
        value (datetime.datetime, datetime.timedelta, int or float): A `datetime`, a
            `timedelta`, or a number of seconds.
        future (bool): Ignored for `datetime`s and `timedelta`s, where the tense is
            always figured out based on the current time. For integers and floats, the
            return value will be past tense by default, unless future is `True`.
        months (bool): If `True`, then a number of months (based on 30.5 days) will be
            used for fuzziness between years.
        minimum_unit (str): The lowest unit that can be used.
        when (datetime.datetime): Point in time relative to which _value_ is
            interpreted.  Defaults to the current time in the local timezone.

    Returns:
        str: A natural representation of the input in a resolution that makes sense.
    """
    import datetime as dt

    value = _convert_aware_datetime(value)
    when = _convert_aware_datetime(when)

    now = when or _now()

    date, delta = _date_and_delta(value, now=now)
    if date is None:
        return str(value)
    # determine tense by value only if datetime/timedelta were passed
    if isinstance(value, (dt.datetime, dt.timedelta)):
        future = date > now

    ago = _("%s from now") if future else _("%s ago")
    delta = naturaldelta(delta, months, minimum_unit)

    if delta == _("a moment"):
        return _("now")

    return str(ago % delta)


def _convert_aware_datetime(
    value: dt.datetime | dt.timedelta | float | None,
) -> Any:
    """Convert aware datetime to naive datetime and pass through any other type."""
    if value is None:
        return None

    import datetime as dt

    if isinstance(value, dt.datetime) and value.tzinfo is not None:
        value = dt.datetime.fromtimestamp(value.timestamp())
    return value


def naturalday(value: dt.date | dt.datetime, format: str = "%b %d") -> str:
    """Return a natural day.

    For date values that are tomorrow, today or yesterday compared to
    present day return representing string. Otherwise, return a string
    formatted according to `format`.

    """
    import datetime as dt

    try:
        # When value is a tz-aware datetime, compute "today" in that timezone
        # so the comparison uses the correct local date.
        if isinstance(value, dt.datetime) and value.tzinfo is not None:
            today = dt.datetime.now(value.tzinfo).date()
        else:
            today = dt.date.today()
        value = dt.date(value.year, value.month, value.day)
    except AttributeError:
        # Passed value wasn't date-ish
        return str(value)
    except (OverflowError, ValueError):
        # Date arguments out of range
        return str(value)
    delta = value - today

    if delta.days == 0:
        return _("today")

    if delta.days == 1:
        return _("tomorrow")

    if delta.days == -1:
        return _("yesterday")

    return value.strftime(format)


def naturaldate(value: dt.date | dt.datetime) -> str:
    """Like `naturalday`, but append a year for dates more than ~five months away."""
    import datetime as dt

    original_value = value
    try:
        if isinstance(value, dt.datetime) and value.tzinfo is not None:
            today = dt.datetime.now(value.tzinfo).date()
        else:
            today = dt.date.today()
        value = dt.date(value.year, value.month, value.day)
    except AttributeError:
        # Passed value wasn't date-ish
        return str(value)
    except (OverflowError, ValueError):
        # Date arguments out of range
        return str(value)
    delta = _abs_timedelta(value - today)
    if delta.days >= 5 * 365 / 12:
        return naturalday(original_value, "%b %d %Y")
    return naturalday(original_value)


def _quotient_and_remainder(
    value: float,
    divisor: float,
    unit: Unit,
    minimum_unit: Unit,
    suppress: Iterable[Unit],
    format: str,
) -> tuple[float, float]:
    """Divide `value` by `divisor`, returning the quotient and remainder.

    If `unit` is `minimum_unit`, the quotient will be the rounding of `value / divisor`
    according to the `format` string and the remainder will be zero. The rationale is
    that if `unit` is the unit of the quotient, we cannot represent the remainder
    because it would require a unit smaller than the `minimum_unit`.

    >>> from humanize.time import _quotient_and_remainder, Unit
    >>> _quotient_and_remainder(36, 24, Unit.DAYS, Unit.DAYS, [], "%0.2f")
    (1.5, 0)

    If `unit` is in `suppress`, the quotient will be zero and the remainder will be the
    initial value. The idea is that if we cannot use `unit`, we are forced to use a
    lower unit, so we cannot do the division.

    >>> _quotient_and_remainder(36, 24, Unit.DAYS, Unit.HOURS, [Unit.DAYS], "%0.2f")
    (0, 36)

    In other cases, return the quotient and remainder as `divmod` would do it.

    >>> _quotient_and_remainder(36, 24, Unit.DAYS, Unit.HOURS, [], "%0.2f")
    (1, 12)

    """
    if unit == minimum_unit:
        return _rounding_by_fmt(format, value / divisor), 0

    if unit in suppress:
        return 0, value

    # Convert the remainder back to integer is necessary for months. 1 month is 30.5
    # days on average, but if we have 31 days, we want to count is as a whole month,
    # and not as 1 month plus a remainder of 0.5 days.
    q, r = divmod(value, divisor)
    return q, int(r)


def _suitable_minimum_unit(min_unit: Unit, suppress: Iterable[Unit]) -> Unit:
    """Return a minimum unit suitable that is not suppressed.

    If not suppressed, return the same unit:

    >>> from humanize.time import _suitable_minimum_unit, Unit
    >>> _suitable_minimum_unit(Unit.HOURS, []).name
    'HOURS'

    But if suppressed, find a unit greater than the original one that is not
    suppressed:

    >>> _suitable_minimum_unit(Unit.HOURS, [Unit.HOURS]).name
    'DAYS'

    >>> _suitable_minimum_unit(Unit.HOURS, [Unit.HOURS, Unit.DAYS]).name
    'MONTHS'
    """
    if min_unit in suppress:
        for unit in Unit:
            if unit > min_unit and unit not in suppress:
                return unit

        msg = "Minimum unit is suppressed and no suitable replacement was found"
        raise ValueError(msg)

    return min_unit


def _suppress_lower_units(min_unit: Unit, suppress: Iterable[Unit]) -> set[Unit]:
    """Extend suppressed units (if any) with all units lower than the minimum unit.

    >>> from humanize.time import _suppress_lower_units, Unit
    >>> [x.name for x in sorted(_suppress_lower_units(Unit.SECONDS, [Unit.DAYS]))]
    ['MICROSECONDS', 'MILLISECONDS', 'DAYS']
    """
    suppress = set(suppress)
    for unit in Unit:
        if unit == min_unit:
            break
        suppress.add(unit)

    return suppress


def precisedelta(
    value: dt.timedelta | float | None,
    minimum_unit: str = "seconds",
    suppress: Iterable[str] = (),
    format: str = "%0.2f",
) -> str:
    """Return a precise representation of a timedelta or number of seconds.

    ```pycon
    >>> import datetime as dt
    >>> from humanize.time import precisedelta

    >>> delta = dt.timedelta(seconds=3633, days=2, microseconds=123000)
    >>> precisedelta(delta)
    '2 days, 1 hour and 33.12 seconds'

    ```

    A custom `format` can be specified to control how the fractional part
    is represented:

    ```pycon
    >>> precisedelta(delta, format="%0.4f")
    '2 days, 1 hour and 33.1230 seconds'

    ```

    Instead, the `minimum_unit` can be changed to have a better resolution;
    the function will still readjust the unit to use the greatest of the
    units that does not lose precision.

    For example setting microseconds but still representing the date with milliseconds:

    ```pycon
    >>> precisedelta(delta, minimum_unit="microseconds")
    '2 days, 1 hour, 33 seconds and 123 milliseconds'

    ```

    If desired, some units can be suppressed: you will not see them represented and the
    time of the other units will be adjusted to keep representing the same timedelta:

    ```pycon
    >>> precisedelta(delta, suppress=['days'])
    '49 hours and 33.12 seconds'

    ```

    Note that microseconds precision is lost if the seconds and all
    the units below are suppressed:

    ```pycon
    >>> delta = dt.timedelta(seconds=90, microseconds=100)
    >>> precisedelta(delta, suppress=['seconds', 'milliseconds', 'microseconds'])
    '1.50 minutes'

    ```

    If the delta is too small to be represented with the minimum unit,
    a value of zero will be returned:

    ```pycon
    >>> delta = dt.timedelta(seconds=1)
    >>> precisedelta(delta, minimum_unit="minutes")
    '0.02 minutes'

    >>> delta = dt.timedelta(seconds=0.1)
    >>> precisedelta(delta, minimum_unit="minutes")
    '0 minutes'

    ```
    """
    date, delta = _date_and_delta(value, precise=True)
    if date is None:
        return str(value)

    suppress_set = {Unit[s.upper()] for s in suppress}

    # Find a suitable minimum unit (it can be greater than the one that the
    # user gave us, if that one is suppressed).
    min_unit = Unit[minimum_unit.upper()]
    min_unit = _suitable_minimum_unit(min_unit, suppress_set)
    del minimum_unit

    # Expand the suppressed units list/set to include all the units
    # that are below the minimum unit
    suppress_set = _suppress_lower_units(min_unit, suppress_set)

    # handy aliases
    days = delta.days
    secs = delta.seconds
    usecs = delta.microseconds

    MILLISECONDS = Unit.MILLISECONDS
    SECONDS = Unit.SECONDS
    MINUTES = Unit.MINUTES
    HOURS = Unit.HOURS
    DAYS = Unit.DAYS
    MONTHS = Unit.MONTHS
    YEARS = Unit.YEARS

    # Given DAYS compute YEARS and the remainder of DAYS as follows:
    #   if YEARS is the minimum unit, we cannot use DAYS so
    #   we will use a float for YEARS and 0 for DAYS:
    #       years, days = years/days, 0
    #
    #   if YEARS is suppressed, use DAYS:
    #       years, days = 0, days
    #
    #   otherwise:
    #       years, days = divmod(years, days)
    #
    # The same applies for months, hours, minutes and milliseconds below
    years, days = _quotient_and_remainder(
        da
# ... truncated by Gatekeeper ...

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
Add an option to capitalize the output of naturalday when returning a default formatted date string.

TIER 2 (standard):
Add an optional boolean argument `capitalize: bool = False` to the `naturalday` function in `src/humanize/time.py`. When `capitalize=True` and the date does not match today, tomorrow, or yesterday (meaning it falls back to `value.strftime(format)`), the resulting formatted string should have its first letter capitalized using `.capitalize()` (or equivalent string capitalization), while keeping existing default behavior intact when `capitalize=False`.

TIER 3 (strict):
Modify the `naturalday` function signature in `src/humanize/time.py` to `def naturalday(value: dt.date | dt.datetime, format: str = '%b %d', capitalize: bool = False) -> str:`. When `capitalize` is `True`, if the return value of `naturalday` is produced via `value.strftime(format)` (i.e. not 'today', 'tomorrow', 'yesterday', nor the fallback `str(value)` on failure/non-date-ish input), the resulting string must be transformed by calling `.capitalize()` on it. If `capitalize=False` (the default), `naturalday` must behave identically to the existing implementation.

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
- Calling naturalday without the capitalize argument preserves existing behavior exactly.
- Passing capitalize=True on a date that resolves to 'today', 'tomorrow', or 'yesterday' returns the lowercase localized string as usual.
- Passing capitalize=True on a date that falls back to strftime (e.g. a date in a different month) returns a string whose first character is capitalized.
- Passing capitalize=False on a date that falls back to strftime returns the string with standard formatting casing.
- Non-date inputs and invalid values continue to return str(value) regardless of the capitalize parameter.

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
- Write ONE test per acceptance criterion listed above, and do not test behaviour that is
  not in that list. Each criterion gets its own test function with a descriptive
  `test_...` name. At least one test must be marked tier1, at least one tier2 and at least
  one tier3; mark each test with the LOWEST tier whose text states that criterion.
- When a criterion or the strict specification enumerates a concrete set of observable
  values (suffixes, unit symbols, modes, option names, accepted inputs), that test must
  cover EVERY enumerated value — use @pytest.mark.parametrize so one test covers all of
  them. Asserting one example out of a documented set leaves the rest of the stated
  behaviour untested, which is an incomplete suite, not a conservative one.
- Everything the strict specification states explicitly must be asserted by at least one
  tier3 test: the default value, the non-default behaviour, each boundary, and each
  enumerated value. A stated requirement with no test is an untested requirement.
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
