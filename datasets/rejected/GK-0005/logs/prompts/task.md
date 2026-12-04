Design ONE coding task for the repository below. The task must be implementable by
modifying only existing files listed under CANDIDATE FILES, in under ~120 changed lines.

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

=== CANDIDATE FILES (you must choose 1-3 of these as target_files) ===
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

### FILE: src/iniconfig/_parse.py
```python
import io
import re
from collections.abc import Mapping
from typing import Final
from typing import NamedTuple

from .exceptions import ParseError

COMMENTCHARS = "#;"
UTF8_BOM: Final = "\N{BYTE ORDER MARK}"
# characters str.splitlines() treats as line breaks besides \n, \r\n and \r
_OTHER_LINE_SEPARATORS: Final = re.compile("[\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")


class ParsedLine(NamedTuple):
    lineno: int
    section: str | None
    name: str | None
    value: list[str] | None


def parse_ini_data(
    path: str,
    data: str,
    *,
    strip_inline_comments: bool,
    strip_section_whitespace: bool = False,
) -> tuple[Mapping[str, Mapping[str, str]], Mapping[tuple[str, str | None], int]]:
    """Parse INI data and return sections and sources mappings.

    Args:
        path: Path for error messages
        data: INI content as string
        strip_inline_comments: Whether to strip inline comments from values
        strip_section_whitespace: Whether to strip whitespace from section and key names
            (default: False). When True, addresses issue #4 by stripping Unicode whitespace.

    Returns:
        Tuple of (sections_data, sources) where:
        - sections_data: mapping of section -> {name -> value}
        - sources: mapping of (section, name) -> line number
    """
    data = data.removeprefix(UTF8_BOM)

    tokens = parse_lines(
        path,
        split_lines(path, data),
        strip_inline_comments=strip_inline_comments,
        strip_section_whitespace=strip_section_whitespace,
    )

    sources: dict[tuple[str, str | None], int] = {}
    sections_data: dict[str, dict[str, str]] = {}

    for lineno, section, name, value in tokens:
        if section is None:
            raise ParseError(path, lineno, "no section header defined")
        sources[section, name] = lineno
        if name is None:
            if section in sections_data:
                raise ParseError(path, lineno, f"duplicate section {section!r}")
            sections_data[section] = {}
        else:
            if name in sections_data[section]:
                raise ParseError(path, lineno, f"duplicate name {name!r}")
            assert value is not None
            sections_data[section][name] = "\n".join(value)

    return sections_data, sources


def split_lines(path: str, data: str) -> list[str]:
    """Split ``data`` into lines on ``\\n``, ``\\r\\n`` and ``\\r`` only.

    A line holding only form feeds (a page break) counts as blank.
    Any other line separator ``str.splitlines()`` knows of raises
    ``ParseError``, as its meaning in an INI file is ambiguous.
    """
    lines = io.StringIO(data, newline=None).readlines()
    for lineno, line in enumerate(lines):
        if line.rstrip("\n").strip("\x0c") == "":
            continue
        if match := _OTHER_LINE_SEPARATORS.search(line):
            raise ParseError(
                path, lineno, f"unexpected line separator U+{ord(match[0]):04X}"
            )
    return lines


def parse_lines(
    path: str,
    line_iter: list[str],
    *,
    strip_inline_comments: bool = False,
    strip_section_whitespace: bool = False,
) -> list[ParsedLine]:
    result: list[ParsedLine] = []
    section = None
    for lineno, line in enumerate(line_iter):
        name, data = _parseline(
            path, line, lineno, strip_inline_comments, strip_section_whitespace
        )
        # new value
        if name is not None and data is not None:
            result.append(ParsedLine(lineno, section, name, [data] if data else []))
        # new section
        elif name is not None and data is None:
            if not name:
                raise ParseError(path, lineno, "empty section name")
            section = name
            result.append(ParsedLine(lineno, section, None, None))
        # continuation
        elif name is None and data is not None:
            value = result[-1].value if result else None
            if value is None:
                raise ParseError(path, lineno, "unexpected value continuation")
            value.append(data)
    return result


def _parseline(
    path: str,
    line: str,
    lineno: int,
    strip_inline_comments: bool,
    strip_section_whitespace: bool,
) -> tuple[str | None, str | None]:
    # blank lines
    if iscommentline(line):
        line = ""
    else:
        line = line.rstrip()
    if not line:
        return None, None
    # section
    if line[0] == "[":
        realline = line
        for c in COMMENTCHARS:
            line = line.split(c)[0].rstrip()
        if line[-1] == "]":
            section_name = line[1:-1]
            # Optionally strip whitespace from section name (issue #4)
            if strip_section_whitespace:
                section_name = section_name.strip()
            return section_name, None
        return None, realline.strip()
    # value
    elif not line[0].isspace():
        try:
            name, value = line.split("=", 1)
            if ":" in name:
                raise ValueError()
        except ValueError:
            try:
                name, value = line.split(":", 1)
            except ValueError:
                raise ParseError(path, lineno, f"unexpected line: {line!r}") from None

        # Strip key name (always for backward compatibility, optionally with unicode awareness)
        key_name = name.strip()

        # Strip value
        value = value.strip()
        # Strip inline comments from values if requested (issue #55)
        if strip_inline_comments:
            for c in COMMENTCHARS:
                value = value.split(c)[0].rstrip()

        return key_name, value
    # continuation
    else:
        line = line.strip()
        # Strip inline comments from continuations if requested (issue #55)
        if strip_inline_comments:
            for c in COMMENTCHARS:
                line = line.split(c)[0].rstrip()
        return None, line


def iscommentline(line: str) -> bool:
    c = line.lstrip()[:1]
    return c in COMMENTCHARS

```

### FILE: testing/typing/check_get.py
```python
"""Static type checks for IniConfig.get / SectionWrapper.get overloads.

Never executed; checked by mypy only.
"""

from __future__ import annotations

from collections.abc import Callable

from typing_extensions import assert_type

from iniconfig import IniConfig
from iniconfig import SectionWrapper


def check_iniconfig_get(c: IniConfig) -> None:
    assert_type(c.get("s", "k"), str | None)
    assert_type(c.get("s", "k", convert=int), int | None)
    assert_type(c.get("s", "k", None, int), int | None)
    assert_type(c.get("s", "k", default=None, convert=int), int | None)
    assert_type(c.get("s", "k", "d"), str)
    assert_type(c.get("s", "k", 0), str | int)
    assert_type(c.get("s", "k", default=0), str | int)
    assert_type(c.get("s", "k", 0, int), int)
    assert_type(c.get("s", "k", 0.5, convert=int), int | float)
    # A callable passed positionally is the default, not convert.
    assert_type(c.get("s", "k", int), str | type[int])


def check_section_get(s: SectionWrapper) -> None:
    assert_type(s.get("k"), str | None)
    assert_type(s.get("k", convert=int), int | None)
    assert_type(s.get("k", None, int), int | None)
    assert_type(s.get("k", "d"), str)
    assert_type(s.get("k", 0), str | int)
    assert_type(s.get("k", 0, int), int)
    assert_type(s.get("k", 0.5, convert=int), int | float)
    # A callable passed positionally is the default, not convert.
    assert_type(s.get("k", int), str | type[int])


def check_explicit_none(c: IniConfig, s: SectionWrapper) -> None:
    assert_type(c.get("s", "k", convert=None), str | None)
    assert_type(s.get("k", convert=None), str | None)


def check_optional_convert(
    c: IniConfig, s: SectionWrapper, conv: Callable[[str], int] | None
) -> None:
    assert_type(c.get("s", "k", convert=conv), int | str | None)
    assert_type(s.get("k", convert=conv), int | str | None)

```

### FILE: src/iniconfig/exceptions.py
```python
from typing import Final


class ParseError(Exception):
    path: Final[str]
    lineno: Final[int]
    msg: Final[str]

    def __init__(self, path: str, lineno: int, msg: str) -> None:
        super().__init__(path, lineno, msg)
        self.path = path
        self.lineno = lineno
        self.msg = msg

    def __str__(self) -> str:
        return f"{self.path}:{self.lineno + 1}: {self.msg}"

```

### FILE: testing/conftest.py
```python
option_doctestglob = "README.txt"

```

=== REQUIREMENTS FOR THE TASK ===
1. Pick a concrete, useful behaviour that fits naturally in the repository: a new public
   function/class method, an option on an existing API, or a bug fix whose expected
   behaviour can be checked with plain pytest assertions. Keep the change SMALL: it must be
   implementable in at most ~60 added/modified lines, touching at most 2 public entry points.
   Prefer one new function or one new optional keyword argument with fully determined
   behaviour over a cross-cutting refactor. The behaviour must contain real logic that a
   test can distinguish: at least one conditional/comparison, numeric or string
   transformation, or a value that can be wrong. Pure delegation methods (a method that only
   forwards to another) are not acceptable tasks because they cannot be audited meaningfully.
2. The task must be observable through the public API. Do not require the agent to write
   tests, docs, or configuration files.
3. Do not request new dependencies, network access, filesystem side effects outside
   tmp_path, or changes to existing test files.
4. Three specifications of the SAME task must be produced, in increasing specificity:
   - tier1 (vague): 1-2 sentences describing the desired outcome only. No function names,
     no parameter names, no error messages, no edge cases.
   - tier2 (standard): a practical engineering spec: the intent, the observable behaviour,
     and the important invalid-input behaviour. May name the public entry point. No
     implementation internals, no exact error strings, no full edge-case catalogue.
   - tier3 (strict): a precise spec: exact public signature(s) and types, input/output
     formats, boundary conditions, invalid-input behaviour (including the exception type
     where relevant), and any explicit constraint an implementer must respect.
   Every tier must describe the SAME feature; tier3 must not introduce a different feature,
   and no tier may contradict a lower tier. tier3 must name every public function, class or
   method whose observable behaviour changes (including lookups, accessors and error types),
   so a diligent implementer can satisfy it without guessing.
5. acceptance_criteria: 3-6 concrete, externally observable statements that a hidden test
   suite could assert, all supported by the tier3 specification.
6. target_files must be chosen from CANDIDATE FILES exactly as written.

Return JSON with keys: title, category (feature|bugfix|refactor|performance|robustness),
difficulty (easy|medium|hard), target_files, tier1, tier2, tier3, acceptance_criteria,
rationale.

=== ALREADY GENERATED FOR THIS REPOSITORY (choose a different area/behaviour) ===
- Add case-insensitive key lookup option via case_sensitive parameter in IniConfig.parse
- Add case-insensitive key and section lookup support to IniConfig and SectionWrapper
- Add a keys() method to SectionWrapper and IniConfig
- Add case-insensitive key lookup option via case_sensitive parameter


Respond with a single JSON object conforming to this JSON Schema (no prose, no markdown fences):
{
  "additionalProperties": false,
  "description": "What the task generator must return.",
  "properties": {
    "title": {
      "maxLength": 120,
      "minLength": 5,
      "title": "Title",
      "type": "string"
    },
    "category": {
      "enum": [
        "feature",
        "bugfix",
        "refactor",
        "performance",
        "robustness"
      ],
      "title": "Category",
      "type": "string"
    },
    "difficulty": {
      "enum": [
        "easy",
        "medium",
        "hard"
      ],
      "title": "Difficulty",
      "type": "string"
    },
    "target_files": {
      "items": {
        "type": "string"
      },
      "maxItems": 3,
      "minItems": 1,
      "title": "Target Files",
      "type": "array"
    },
    "tier1": {
      "minLength": 20,
      "title": "Tier1",
      "type": "string"
    },
    "tier2": {
      "minLength": 40,
      "title": "Tier2",
      "type": "string"
    },
    "tier3": {
      "minLength": 60,
      "title": "Tier3",
      "type": "string"
    },
    "acceptance_criteria": {
      "items": {
        "type": "string"
      },
      "maxItems": 10,
      "minItems": 2,
      "title": "Acceptance Criteria",
      "type": "array"
    },
    "rationale": {
      "default": "",
      "title": "Rationale",
      "type": "string"
    }
  },
  "required": [
    "title",
    "category",
    "difficulty",
    "target_files",
    "tier1",
    "tier2",
    "tier3",
    "acceptance_criteria"
  ],
  "title": "TaskDraft",
  "type": "object"
}