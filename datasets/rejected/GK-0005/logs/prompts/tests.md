Write an independent pytest module for the task below. You are writing the hidden
acceptance suite: the feature is NOT implemented yet in the repository shown, and a
correct implementation must make your tests pass.

=== REPOSITORY SUMMARY ===
Python files: 7
Total lines of code: 1147
Test files: testing/test_fuzz.py, testing/test_iniconfig.py
Package roots: src
Dependency files: pyproject.toml
Entry points: none

Top-level module structure:
- src/iniconfig/__init__.py (253 LOC) classes=['SectionWrapper', 'IniConfig'] functions=['SectionWrapper.__init__', 'SectionWrapper.lineof', 'SectionWrapper.get', 'SectionWrapper.get', 'SectionWrapper.get', 'SectionWrapper.get', 'SectionWrapper.get', 'SectionWrapper.get', 'SectionWrapper.__getitem__', 'SectionWrapper.__iter__', 'SectionWrapper.items', 'IniConfig.__init__']
- src/iniconfig/_parse.py (183 LOC) classes=['ParsedLine'] functions=['parse_ini_data', 'split_lines', 'parse_lines', '_parseline', 'iscommentline']
- testing/typing/check_get.py (52 LOC) functions=['check_iniconfig_get', 'check_section_get', 'check_explicit_none', 'check_optional_convert']
- src/iniconfig/exceptions.py (17 LOC) classes=['ParseError'] functions=['ParseError.__init__', 'ParseError.__str__']
- testing/conftest.py (2 LOC)

Repository files:
CHANGELOG
LICENSE
MANIFEST.in
README.rst
example.ini
pyproject.toml
src/iniconfig/__init__.py
src/iniconfig/_parse.py
src/iniconfig/_version.py
src/iniconfig/exceptions.py
src/iniconfig/py.typed
src/iniconfig.egg-info/PKG-INFO
src/iniconfig.egg-info/SOURCES.txt
src/iniconfig.egg-info/dependency_links.txt
src/iniconfig.egg-info/scm_file_list.json
src/iniconfig.egg-info/scm_version.json
src/iniconfig.egg-info/top_level.txt
testing/conftest.py
testing/test_fuzz.py
testing/test_iniconfig.py
testing/typing/check_get.py
uv.lock

=== IMPORT CONTEXT ===
These packages are importable after the task is implemented: `import iniconfig`

=== STARTER CODE (the files the implementer may change) ===
### FILE: src/iniconfig/__init__.py
```python
"""brain-dead simple parser for ini-style files.
(C) Ronny Pfannschmidt, Holger Krekel -- MIT licensed
"""

import os
from collections.abc import Callable
from collections.abc import Iterator
from collections.abc import Mapping
from typing import Final
from typing import TypeVar
from typing import overload

__all__ = ["COMMENTCHARS", "IniConfig", "ParseError", "iscommentline"]

from . import _parse
from ._parse import COMMENTCHARS
from ._parse import iscommentline
from .exceptions import ParseError

_D = TypeVar("_D")
_T = TypeVar("_T")


class SectionWrapper:
    config: Final["IniConfig"]
    name: Final[str]

    def __init__(self, config: "IniConfig", name: str) -> None:
        self.config = config
        self.name = name

    def lineof(self, name: str) -> int | None:
        return self.config.lineof(self.name, name)

    @overload
    def get(self, key: str, *, convert: None = None) -> str | None: ...

    @overload
    def get(
        self,
        key: str,
        *,
        convert: Callable[[str], _T],
    ) -> _T | None: ...

    @overload
    def get(
        self,
        key: str,
        default: None,
        convert: Callable[[str], _T],
    ) -> _T | None: ...

    @overload
    def get(self, key: str, default: _D, convert: None = None) -> str | _D: ...

    @overload
    def get(
        self,
        key: str,
        default: _D,
        convert: Callable[[str], _T],
    ) -> _T | _D: ...

    def get(
        self,
        key: str,
        default: _D | None = None,
        convert: Callable[[str], _T] | None = None,
    ) -> _D | _T | str | None:
        return self.config.get(self.name, key, convert=convert, default=default)

    def __getitem__(self, key: str) -> str:
        return self.config.sections[self.name][key]

    def __iter__(self) -> Iterator[str]:
        section: Mapping[str, str] = self.config.sections.get(self.name, {})

        def lineof(key: str) -> int:
            return self.config.lineof(self.name, key)  # type: ignore[return-value]

        yield from sorted(section, key=lineof)

    def items(self) -> Iterator[tuple[str, str]]:
        for name in self:
            yield name, self[name]


class IniConfig:
    path: Final[str]
    sections: Final[Mapping[str, Mapping[str, str]]]
    _sources: Final[Mapping[tuple[str, str | None], int]]

    def __init__(
        self,
        path: str | os.PathLike[str],
        data: str | None = None,
        encoding: str = "utf-8",
        *,
        _sections: Mapping[str, Mapping[str, str]] | None = None,
        _sources: Mapping[tuple[str, str | None], int] | None = None,
    ) -> None:
        self.path = os.fspath(path)

        # Determine sections and sources
        if _sections is not None and _sources is not None:
            # Use provided pre-parsed data (called from parse())
            sections_data = _sections
            sources = _sources
        else:
            # Parse the data (backward compatible path)
            if data is None:
                with open(self.path, encoding=encoding) as fp:
                    data = fp.read()

            # Use old behavior (no stripping) for backward compatibility
            sections_data, sources = _parse.parse_ini_data(
                self.path, data, strip_inline_comments=False
            )

        # Assign once to Final attributes
        self._sources = sources
        self.sections = sections_data

    @classmethod
    def parse(
        cls,
        path: str | os.PathLike[str],
        data: str | None = None,
        encoding: str = "utf-8",
        *,
        strip_inline_comments: bool = True,
        strip_section_whitespace: bool = False,
    ) -> "IniConfig":
        """Parse an INI file.

        Args:
            path: Path to the INI file (used for error messages)
            data: Optional INI content as string. If None, reads from path.
            encoding: Encoding to use when reading the file (default: utf-8)
            strip_inline_comments: Whether to strip inline comments from values
                (default: True). When True, comments starting with # or ; are
                removed from values, matching the behavior for section comments.
            strip_section_whitespace: Whether to strip whitespace from section and key names
                (default: False). When True, strips Unicode whitespace from section and key names,
                addressing issue #4. When False, preserves existing behavior for backward compatibility.

        Returns:
            IniConfig instance with parsed configuration

        Example:
            # With comment stripping (default):
            config = IniConfig.parse("setup.cfg")
            # value = "foo" instead of "foo # comment"

            # Without comment stripping (old behavior):
            config = IniConfig.parse("setup.cfg", strip_inline_comments=False)
            # value = "foo # comment"

            # With section name stripping (opt-in for issue #4):
            config = IniConfig.parse("setup.cfg", strip_section_whitespace=True)
            # section names and keys have Unicode whitespace stripped
        """
        fspath = os.fspath(path)

        if data is None:
            with open(fspath, encoding=encoding) as fp:
                data = fp.read()

        sections_data, sources = _parse.parse_ini_data(
            fspath,
            data,
            strip_inline_comments=strip_inline_comments,
            strip_section_whitespace=strip_section_whitespace,
        )

        # Call constructor with pre-parsed sections and sources
        return cls(path=fspath, _sections=sections_data, _sources=sources)

    def lineof(self, section: str, name: str | None = None) -> int | None:
        lineno = self._sources.get((section, name))
        return None if lineno is None else lineno + 1

    @overload
    def get(
        self,
        section: str,
        name: str,
        *,
        convert: None = None,
    ) -> str | None: ...

    @overload
    def get(
        self,
        section: str,
        name: str,
        *,
        convert: Callable[[str], _T],
    ) -> _T | None: ...

    @overload
    def get(
        self,
        section: str,
        name: str,
        default: None,
        convert: Callable[[str], _T],
    ) -> _T | None: ...

    @overload
    def get(
        self, section: str, name: str, default: _D, convert: None = None
    ) -> str | _D: ...

    @overload
    def get(
        self,
        section: str,
        name: str,
        default: _D,
        convert: Callable[[str], _T],
    ) -> _T | _D: ...

    def get(
        self,
        section: str,
        name: str,
        default: _D | None = None,
        convert: Callable[[str], _T] | None = None,
    ) -> _D | _T | str | None:
        try:
            value: str = self.sections[section][name]
        except KeyError:
            return default
        else:
            if convert is not None:
                return convert(value)
            else:
                return value

    def __getitem__(self, name: str) -> SectionWrapper:
        if name not in self.sections:
            raise KeyError(name)
        return SectionWrapper(self, name)

    def __iter__(self) -> Iterator[SectionWrapper]:
        for name in sorted(self.sections, key=self.lineof):  # type: ignore
            yield SectionWrapper(self, name)

    def __contains__(self, arg: str) -> bool:
        return arg in self.sections

```

=== TESTING CONVENTIONS IN THIS REPOSITORY ===
Existing test files (follow their style where sensible, but write a standalone pytest module):

### testing/test_fuzz.py
```python
"""Property-based tests for iniconfig parsing."""

import string

import pytest
from hypothesis import example
from hypothesis import given
from hypothesis import strategies as st

from iniconfig import IniConfig
from iniconfig import ParseError
from iniconfig._parse import split_lines

SEPARATORS = "\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"
NEWLINES = st.sampled_from(["\n", "\r\n", "\r"])

name_text = st.text(
    alphabet=string.ascii_letters + string.digits + "_-.", min_size=1, max_size=10
)
# value lines: printable, no comment chars, no surrounding whitespace
value_line = (
    st.text(
        alphabet=string.ascii_letters + string.digits + " _-./=:",
        min_size=1,
        max_size=20,
    )
    .map(str.strip)
    .filter(bool)
)
values = st.lists(value_line, min_size=0, max_size=4)
config_model = st.dictionaries(
    name_text,
    st.dictionaries(name_text.filter(lambda n: ":" not in n), values, max_size=4),
    max_size=4,
)


def render(model: dict[str, dict[str, list[str]]], nl: str) -> str:
    out = []
    for section, items in model.items():
        out.append(f"[{section}]")
        for key, lines in items.items():
            out.append(f"{key} = {lines[0] if lines else ''}")
            out.extend(f"    {line}" for line in lines[1:])
    return nl.join(out) + nl


@given(config_model, NEWLINES)
def test_roundtrip(model: dict[str, dict[str, list[str]]], nl: str) -> None:
    data = render(model, nl)
    config = IniConfig.parse("x.ini", data=data, strip_inline_comments=False)
    assert {s.name: dict(s.items()) for s in config} == {
        s: {k: "\n".join(v) for k, v in items.items()} for s, items in model.items()
    }
    # lineof agrees with the line the key was written on (1-based)
    rendered = data.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for s, items in model.items():
        for k in items:
            lineno = config.lineof(s, k)
            assert lineno is not None
            assert rendered[lineno - 1].startswith(f"{k} =")


@given(st.text())
@example("[a]\nk = v\n\x0c[b]\n")
@example("[a]\nk = v\n\u2028x = 1\n")
def test_never_crashes(data: str) -> None:
    try:
        IniConfig.parse("x.ini", data=data)
    except ParseError:
        pass


def _normalize(data: str) -> str:
    return data.replace("\r\n", "\n").replace("\r", "\n")


def _is_page_break(line: str) -> bool:
    return line.strip("\x0c") == ""


@given(st.text())
def test_split_lines_invariants(data: str) -> None:
    raw_lines = _normalize(data).split("\n")
    bad = [
        i
        for i, line in enumerate(raw_lines)
        if not _is_page_break(line) and any(c in SEPARATORS for c in line)
    ]
    if bad:
        with pytest.raises(ParseError) as excinfo:
            split_lines("x.ini", data)
        assert excinfo.value.lineno == bad[0]
        return
    lines = split_lines("x.ini", data)
    assert "".join(lines) == _normalize(data)
    assert all(line.endswith("\n") for line in lines[:-1])


@given(config_model, NEWLINES, NEWLINES)
def test_newline_style_invariance(
    model: dict[str, dict[str, list[str]]], a: str, b: str
) -> None:
    pa = IniConfig.parse("x.ini", data=render(model, a))
    pb = IniConfig.parse("x.ini", data=render(model, b))
    assert pa.sections == pb.sections
    assert pa._sources == pb._sources


fragments = st.sampled_from(
    [
        "[",
        "]",
        "=",
        ":",
        "#",
        ";",
        " ",
        "\t",
        "a",
        "b",
        "\n",
        "\r",
        "\r\n",
        "\ufeff",
        "\xa0",
    ]
    + list(SEPARATORS)
)
ini_like = st.lists(fragments, max_size=40).map("".join)


@given(ini_like)
def test_never_crashes_structured(data: str) -> None:
    try:
        c = IniConfig.parse("x.ini", data=data)
    except ParseError:
        return
    for s in c:
        for k in s:
            assert c.lineof(s.name, k) is not None


@given(
    config_model.filter(bool),
    st.sampled_from(SEPARATORS),
    st.integers(min_value=0),
    NEWLINES,
)
def test_injected_separator_errors_or_is_harmless(
    model: dict[str, dict[str, list[str]]], sep: str, pos: int, nl: str
) -> None:
    data = render(model, nl)
    pos %= len(data) + 1
    injected = data[:pos] + sep + data[pos:]
    expected = IniConfig.parse("x.ini", data=data, strip_inline_comments=False)
    try:
        got = IniConfig.parse("x.ini", data=injected, strip_inline_comments=False)
    except ParseError:
        return
    assert got.sections == expected.sections

```

### testing/test_iniconfig.py
```python
from pathlib import Path
from textwrap import dedent

import pytest

from iniconfig import IniConfig
from iniconfig import ParseError
from iniconfig import __all__ as ALL
from iniconfig import iscommentline
from iniconfig._parse import ParsedLine as PL

check_tokens: dict[str, tuple[str, list[PL]]] = {
    "section": ("[section]", [PL(0, "section", None, None)]),
    "value": ("value = 1", [PL(0, None, "value", ["1"])]),
    "value in section": (
        "[section]\nvalue=1",
        [PL(0, "section", None, None), PL(1, "section", "value", ["1"])],
    ),
    "empty value": ("value =", [PL(0, None, "value", [])]),
    "value with continuation": (
        "names =\n Alice\n Bob",
        [PL(0, None, "names", ["Alice", "Bob"])],
    ),
    "value with aligned continuation": (
        "names = Alice\n        Bob",
        [PL(0, None, "names", ["Alice", "Bob"])],
    ),
    "continuations on several values": (
        "a = 1\n 2\n\n 3\n[s]\nb =\n x\n y\nc = z",
        [
            PL(0, None, "a", ["1", "2", "3"]),
            PL(4, "s", None, None),
            PL(5, "s", "b", ["x", "y"]),
            PL(8, "s", "c", ["z"]),
        ],
    ),
    "blank line": (
        "[section]\n\nvalue=1",
        [PL(0, "section", None, None), PL(2, "section", "value", ["1"])],
    ),
    "comment": ("# comment", []),
    "comment on value": ("value = 1", [PL(0, None, "value", ["1"])]),
 
```

=== TASK SPECIFICATIONS (increasing specificity) ===
TIER 1 (vague):
Add a method to retrieve all configuration values within a section.

TIER 2 (standard):
Implement a `values()` method on `SectionWrapper` that returns an iterator over the values of all keys in the section, ordered consistently by their line numbers just like `items()` and iteration over the section.

TIER 3 (strict):
Add a `values(self) -> Iterator[str]` method to the `SectionWrapper` class in `src/iniconfig/__init__.py`. The method must yield the string values for each key in the section in ascending order of their definition line numbers (matching the iteration order over the section keys and `items()`).

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
- SectionWrapper has a public values() method returning an Iterator[str].
- Calling values() on a SectionWrapper instance returns the string values corresponding to the keys in line number order.
- Calling values() on an empty section returns an empty iterator.
- Modifications or parsing options (such as comment stripping) are correctly reflected in the yielded values.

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
Never assert an error *message* unless the specification states that message.
Never assert private attributes, internal helpers, log output, or file layout unless the
specification requires it. A more precise tier must not make a lower-tier test fail.

=== HARD REQUIREMENTS ===
- The module is `tests/test_gatekeeper.py`. Use `import pytest` and import the repository
  package through its public API only.
- Provide at least 2 tests per tier (6+ total), deterministic and fast (< 2 seconds total).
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
