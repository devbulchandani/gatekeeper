Write an independent pytest module for the task below. You are writing the hidden
acceptance suite: the feature is NOT implemented yet in the repository shown, and a
correct implementation must make your tests pass.

=== REPOSITORY SUMMARY ===
Python files: 63
Total lines of code: 26765
Test files: tests/conftest.py, tests/test_arguments.py, tests/test_basic.py, tests/test_chain.py, tests/test_command_decorators.py, tests/test_commands.py, tests/test_compat.py, tests/test_context.py, tests/test_custom_classes.py, tests/test_defaults.py
Package roots: src
Dependency files: pyproject.toml
Entry points: examples/complex/complex/cli.py

Top-level module structure:
- src/click/core.py (3640 LOC) classes=['ParameterSource', 'Context', 'Command', '_FakeSubclassCheck', '_BaseCommand', 'Group', '_MultiCommand', 'CommandCollection', 'Parameter', 'Option', 'Argument'] functions=['_complete_visible_commands', '_check_nested_chain', '_format_deprecated_label', '_format_deprecated_suffix', 'batch', 'augment_usage_errors', 'iter_params_for_processing', 'Context.__init__', 'Context.protected_args', 'Context.to_info_dict', 'Context.__enter__', 'Context.__exit__']
- src/click/types.py (1375 LOC) classes=['ParamTypeInfoDict', 'ParamType', 'CompositeParamType', 'FuncParamType', 'UnprocessedParamType', 'StringParamType', 'Choice', 'DateTimeInfoDict', 'DateTime', '_NumberParamTypeBase', '_NumberRangeBase', 'IntParamType', 'IntRange', 'FloatParamType', 'FloatRange', 'BoolParamType', 'UUIDParameterType', 'FileInfoDict', 'File', 'PathInfoDict', 'Path', 'TupleInfoDict', 'Tuple', 'OptionHelpExtra'] functions=['ParamType.to_info_dict', 'ParamType.__call__', 'ParamType.get_metavar', 'ParamType.get_missing_message', 'ParamType.convert', 'ParamType.split_envvar_value', 'ParamType.fail', 'ParamType.shell_complete', 'CompositeParamType.arity', 'FuncParamType.__init__', 'FuncParamType.to_info_dict', 'FuncParamType.convert']
- src/click/_termui_impl.py (946 LOC) classes=['_BufferedTextPagerStream', 'ProgressBar', 'MaybeStripAnsi', 'Editor'] functions=['_has_binary_buffer', 'ProgressBar.__init__', 'ProgressBar.__enter__', 'ProgressBar.__exit__', 'ProgressBar.__iter__', 'ProgressBar.__next__', 'ProgressBar.render_finish', 'ProgressBar.pct', 'ProgressBar.time_per_iteration', 'ProgressBar.eta', 'ProgressBar.format_eta', 'ProgressBar.format_pos']
- src/click/termui.py (946 LOC) functions=['_mask_hidden_input', 'hidden_prompt_func', '_readline_prompt', '_build_prompt', '_format_default', 'prompt', 'confirm', 'get_pager_file', 'echo_via_pager', 'progressbar', 'progressbar', 'progressbar']
- src/click/testing.py (773 LOC) classes=['EchoingStdin', '_FDCapture', 'BytesIOCopy', 'StreamMixer', '_NamedTextIOWrapper', 'Result', 'CliRunner'] functions=['EchoingStdin.__init__', 'EchoingStdin.__getattr__', 'EchoingStdin._echo', 'EchoingStdin.read', 'EchoingStdin.read1', 'EchoingStdin.readline', 'EchoingStdin.readlines', 'EchoingStdin.__iter__', 'EchoingStdin.__repr__', '_pause_echo', '_FDCapture.__init__', '_FDCapture.start']
- src/click/shell_completion.py (706 LOC) classes=['CompletionItem', '_SourceVarsDict', 'ShellComplete', 'BashComplete', 'ZshComplete', 'FishComplete'] functions=['shell_complete', 'CompletionItem.__init__', 'CompletionItem.__getattr__', 'ShellComplete.__init__', 'ShellComplete.func_name', 'ShellComplete.source_vars', 'ShellComplete.source', 'ShellComplete.get_completion_args', 'ShellComplete.get_completions', 'ShellComplete.format_completion', 'ShellComplete.complete', 'BashComplete._check_version']
- src/click/utils.py (654 LOC) classes=['LazyFile', 'KeepOpenFile', 'PacifyFlushWrapper'] functions=['_posixify', 'safecall', 'make_str', 'make_default_short_help', 'LazyFile.__init__', 'LazyFile.__getattr__', 'LazyFile.__repr__', 'LazyFile.open', 'LazyFile.close', 'LazyFile.close_intelligently', 'LazyFile.__enter__', 'LazyFile.__exit__']
- src/click/_compat.py (627 LOC) classes=['_NonClosingTextIOWrapper', '_FixupStream', '_AtomicFile'] functions=['_make_text_stream', 'is_ascii_encoding', 'get_best_encoding', '_NonClosingTextIOWrapper.__init__', '_NonClosingTextIOWrapper.__del__', '_NonClosingTextIOWrapper.isatty', '_FixupStream.__init__', '_FixupStream.__getattr__', '_FixupStream.read1', '_FixupStream.readable', '_FixupStream.writable', '_FixupStream.seekable']
- src/click/decorators.py (576 LOC) functions=['pass_context', 'pass_obj', 'make_pass_decorator', 'pass_meta_key', 'command', 'command', 'command', 'command', 'command', 'group', 'group', 'group']

Repository files:
CHANGES.md
LICENSE.txt
README.md
docs/_static/click-icon.svg
docs/_static/click-logo.svg
docs/_static/click-name.svg
docs/advanced.md
docs/api.md
docs/arguments.md
docs/changes.md
docs/click-concepts.md
docs/command-line-reference.md
docs/commands-and-groups.md
docs/commands.md
docs/complex.md
docs/conf.py
docs/contrib.md
docs/contributing.md
docs/design-opinions.md
docs/documentation.md
docs/entry-points.md
docs/exceptions.md
docs/extending-click.md
docs/faqs.md
docs/handling-files.md
docs/index.md
docs/license.md
docs/option-decorators.md
docs/options.md
docs/parameter-types.md
docs/parameters.md
docs/prompts.md
docs/quickstart.md
docs/setuptools.md
docs/shell-completion.md
docs/standalone-apps.md
docs/support-multiple-versions.md
docs/testing.md
docs/unicode-support.md
docs/upgrade-guides.md
docs/utils.md
docs/virtualenv.md
docs/why.md
docs/wincmd.md
examples/README
examples/aliases/README
examples/aliases/aliases.ini
examples/aliases/aliases.py
examples/aliases/pyproject.toml
examples/colors/README
examples/colors/colors.py
examples/colors/pyproject.toml
examples/completion/README
examples/completion/completion.py
examples/completion/pyproject.toml
examples/complex/README
examples/complex/complex/__init__.py
examples/complex/complex/cli.py
examples/complex/complex/commands/__init__.py
examples/complex/complex/commands/cmd_init.py
examples/complex/complex/commands/cmd_status.py
examples/complex/pyproject.toml
examples/imagepipe/README
examples/imagepipe/example01.jpg
examples/imagepipe/example02.jpg
examples/imagepipe/imagepipe.py
examples/imagepipe/pyproject.toml
examples/inout/README
examples/inout/inout.py
examples/inout/pyproject.toml
examples/naval/README
examples/naval/naval.py
examples/naval/pyproject.toml
examples/repo/README
examples/repo/pyproject.toml
examples/repo/repo.py
examples/termui/README
examples/termui/pyproject.toml
examples/termui/termui.py
examples/validation/README

=== IMPORT CONTEXT ===
These packages are importable after the task is implemented: `import click`

=== STARTER CODE (the files the implementer may change) ===
### FILE: src/click/_termui_impl.py
```python
"""
This module contains implementations for the termui module. To keep the
import time of Click down, some infrequently used functionality is
placed in this module and only imported as needed.
"""

from __future__ import annotations

import collections.abc as cabc
import contextlib
import io
import math
import os
import shlex
import sys
import time
import typing as t
from gettext import gettext as _
from io import StringIO
from pathlib import Path
from types import TracebackType

from ._compat import _default_text_stdout
from ._compat import CYGWIN
from ._compat import get_best_encoding
from ._compat import isatty
from ._compat import strip_ansi
from ._compat import term_len
from ._compat import WIN
from .exceptions import ClickException
from .utils import echo
from .utils import KeepOpenFile

V = t.TypeVar("V")


class _BufferedTextPagerStream(t.Protocol):
    buffer: t.BinaryIO


def _has_binary_buffer(
    stream: t.BinaryIO | t.TextIO,
) -> t.TypeGuard[_BufferedTextPagerStream]:
    # TextIO is wider than TextIOWrapper; text-only streams such as StringIO
    # are valid TextIO values but do not expose a binary buffer to wrap.
    return getattr(stream, "buffer", None) is not None


if os.name == "nt":
    BEFORE_BAR = "\r"
    AFTER_BAR = "\n"
else:
    BEFORE_BAR = "\r\033[?25l"
    AFTER_BAR = "\033[?25h\n"


class ProgressBar(t.Generic[V]):
    def __init__(
        self,
        iterable: cabc.Iterable[V] | None,
        length: int | None = None,
        fill_char: str = "#",
        empty_char: str = " ",
        bar_template: str = "%(bar)s",
        info_sep: str = "  ",
        hidden: bool = False,
        show_eta: bool = True,
        show_percent: bool | None = None,
        show_pos: bool = False,
        item_show_func: t.Callable[[V | None], str | None] | None = None,
        label: str | None = None,
        file: t.TextIO | None = None,
        color: bool | None = None,
        update_min_steps: int = 1,
        width: int = 30,
    ) -> None:
        self.fill_char = fill_char
        self.empty_char = empty_char
        self.bar_template = bar_template
        self.info_sep = info_sep
        self.hidden = hidden
        self.show_eta = show_eta
        self.show_percent = show_percent
        self.show_pos = show_pos
        self.item_show_func = item_show_func
        self.label: str = label or ""

        if file is None:
            file = _default_text_stdout()

            # There are no standard streams attached to write to. For example,
            # pythonw on Windows.
            if file is None:
                file = StringIO()

        self.file = file
        self.color = color
        self.update_min_steps = update_min_steps
        self._completed_intervals = 0
        self.width: int = width
        self.autowidth: bool = width == 0

        if length is None:
            from operator import length_hint

            length = length_hint(iterable, -1)

            if length == -1:
                length = None
        if iterable is None:
            if length is None:
                raise TypeError("iterable or length is required")
            iterable = t.cast("cabc.Iterable[V]", range(length))
        self.iter: cabc.Iterable[V] = iter(iterable)
        self.length = length
        self.pos: int = 0
        self.avg: list[float] = []
        self.last_eta: float
        self.start: float
        self.start = self.last_eta = time.time()
        self.eta_known: bool = False
        self.finished: bool = False
        self.max_width: int | None = None
        self.entered: bool = False
        self.current_item: V | None = None
        self._is_atty = isatty(self.file)
        self._last_line: str | None = None

    def __enter__(self) -> ProgressBar[V]:
        self.entered = True
        self.render_progress()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.render_finish()

    def __iter__(self) -> cabc.Iterator[V]:
        if not self.entered:
            raise RuntimeError("You need to use progress bars in a with block.")
        self.render_progress()
        return self.generator()

    def __next__(self) -> V:
        # Iteration is defined in terms of a generator function,
        # returned by iter(self); use that to define next(). This works
        # because `self.iter` is an iterable consumed by that generator,
        # so it is re-entry safe. Calling `next(self.generator())`
        # twice works and does "what you want".
        return next(iter(self))

    def render_finish(self) -> None:
        if self.hidden or not self._is_atty:
            return
        self.file.write(AFTER_BAR)
        self.file.flush()

    @property
    def pct(self) -> float:
        if self.finished:
            return 1.0
        return min(self.pos / (float(self.length or 1) or 1), 1.0)

    @property
    def time_per_iteration(self) -> float:
        if not self.avg:
            return 0.0
        return sum(self.avg) / float(len(self.avg))

    @property
    def eta(self) -> float:
        if self.length is not None and not self.finished:
            return self.time_per_iteration * (self.length - self.pos)
        return 0.0

    def format_eta(self) -> str:
        if self.eta_known:
            t = int(self.eta)
            seconds = t % 60
            t //= 60
            minutes = t % 60
            t //= 60
            hours = t % 24
            t //= 24
            if t > 0:
                return "{d}{day_label} {h:02}:{m:02}:{s:02}".format(
                    d=t,
                    day_label=_("d"),
                    h=hours,
                    m=minutes,
                    s=seconds,
                )
            else:
                return f"{hours:02}:{minutes:02}:{seconds:02}"
        return ""

    def format_pos(self) -> str:
        pos = str(self.pos)
        if self.length is not None:
            pos += f"/{self.length}"
        return pos

    def format_pct(self) -> str:
        return f"{int(self.pct * 100): 4}%"[1:]

    def format_bar(self) -> str:
        if self.length is not None:
            bar_length = int(self.pct * self.width)
            bar = self.fill_char * bar_length
            bar += self.empty_char * (self.width - bar_length)
        elif self.finished:
            bar = self.fill_char * self.width
        else:
            chars = list(self.empty_char * (self.width or 1))
            if self.time_per_iteration != 0:
                chars[
                    int(
                        (math.cos(self.pos * self.time_per_iteration) / 2.0 + 0.5)
                        * self.width
                    )
                ] = self.fill_char
            bar = "".join(chars)
        return bar

    def format_progress_line(self) -> str:
        show_percent = self.show_percent

        info_bits = []
        if self.length is not None and show_percent is None:
            show_percent = not self.show_pos

        if self.show_pos:
            info_bits.append(self.format_pos())
        if show_percent:
            info_bits.append(self.format_pct())
        if self.show_eta and self.eta_known and not self.finished:
            info_bits.append(self.format_eta())
        if self.item_show_func is not None:
            item_info = self.item_show_func(self.current_item)
            if item_info is not None:
                info_bits.append(item_info)

        return (
            self.bar_template
            % {
                "label": self.label,
                "bar": self.format_bar(),
                "info": self.info_sep.join(info_bits),
            }
        ).rstrip()

    def render_progress(self) -> None:
        if self.hidden:
            return

        if not self._is_atty:
            # Only output the label once if the output is not a TTY.
            if self._last_line != self.label:
                self._last_line = self.label
                echo(self.label, file=self.file, color=self.color)
            return

        buf = []
        # Update width in case the terminal has been resized
        if self.autowidth:
            import shutil

            old_width = self.width
            self.width = 0
            clutter_length = term_len(self.format_progress_line())
            new_width = max(0, shutil.get_terminal_size().columns - clutter_length)
            if new_width < old_width and self.max_width is not None:
                buf.append(BEFORE_BAR)
                buf.append(" " * self.max_width)
                self.max_width = new_width
            self.width = new_width

        clear_width = self.width
        if self.max_width is not None:
            clear_width = self.max_width

        buf.append(BEFORE_BAR)
        line = self.format_progress_line()
        line_len = term_len(line)
        if self.max_width is None or self.max_width < line_len:
            self.max_width = line_len

        buf.append(line)
        buf.append(" " * (clear_width - line_len))
        line = "".join(buf)
        # Render the line only if it changed.

        if line != self._last_line:
            self._last_line = line
            echo(line, file=self.file, color=self.color, nl=False)
            self.file.flush()

    def make_step(self, n_steps: int) -> None:
        self.pos += n_steps
        if self.length is not None and self.pos >= self.length:
            self.finished = True

        if (time.time() - self.last_eta) < 1.0:
            return

        self.last_eta = time.time()

        # self.avg is a rolling list of length <= 7 of steps where steps are
        # defined as time elapsed divided by the total progress through
        # self.length.
        if self.pos:
            step = (time.time() - self.start) / self.pos
        else:
            step = time.time() - self.start

        self.avg = self.avg[-6:] + [step]

        self.eta_known = self.length is not None

    def update(self, n_steps: int, current_item: V | None = None) -> None:
        """Update the progress bar by advancing a specified number of
        steps, and optionally set the ``current_item`` for this new
        position.

        :param n_steps: Number of steps to advance.
        :param current_item: Optional item to set as ``current_item``
            for the updated position.

        .. versionchanged:: 8.0
            Added the ``current_item`` optional parameter.

        .. versionchanged:: 8.0
            Only render when the number of steps meets the
            ``update_min_steps`` threshold.
        """
        if current_item is not None:
            self.current_item = current_item

        self._completed_intervals += n_steps

        if self._completed_intervals >= self.update_min_steps:
            self.make_step(self._completed_intervals)
            self.render_progress()
            self._completed_intervals = 0

    def finish(self) -> None:
        self.eta_known = False
        self.current_item = None
        self.finished = True

    def generator(self) -> cabc.Iterator[V]:
        """Return a generator which yields the items added to the bar
        during construction, and updates the progress bar *after* the
        yielded block returns.
        """
        # WARNING: the iterator interface for `ProgressBar` relies on
        # this and only works because this is a simple generator which
        # doesn't create or manage additional state. If this function
        # changes, the impact should be evaluated both against
        # `iter(bar)` and `next(bar)`. `next()` in particular may call
        # `self.generator()` repeatedly, and this must remain safe in
        # order for that interface to work.
        if not self.entered:
            raise RuntimeError("You need to use progress bars in a with block.")

        if not self._is_atty:
            yield from self.iter
        else:
            for rv in self.iter:
                self.current_item = rv

                # This allows show_item_func to be updated before the
                # item is processed. Only trigger at the beginning of
                # the update interval.
                if self._completed_intervals == 0:
                    self.render_progress()

                yield rv
                self.update(1)

            self.finish()
            self.render_progress()


class MaybeStripAnsi(io.TextIOWrapper):
    def __init__(self, stream: t.IO[bytes], *, color: bool, **kwargs: t.Any):
        super().__init__(stream, **kwargs)
        self.color = color

    def write(self, text: str) -> int:
        if not self.color:
            text = strip_ansi(text)
        return super().write(text)


def _pager_contextmanager(
    color: bool | None = None,
) -> t.ContextManager[tuple[t.BinaryIO | t.TextIO, str, bool]]:
    """Decide what method to use for paging through text."""
    stdout = _default_text_stdout()

    # There are no standard streams attached to write to. For example,
    # pythonw on Windows.
    if stdout is None:
        stdout = StringIO()

    if not isatty(sys.stdin) or not isatty(stdout):
        return _nullpager(stdout, color)

    # Split using POSIX mode (the default) so that quote characters are
    # stripped from tokens and quoted Windows paths are preserved.
    # Non-POSIX mode retains quotes in tokens, and wrapping tokens
    # with shlex.quote re-introduces quoting issues on Windows.
    pager_cmd_parts = shlex.split(os.environ.get("PAGER", ""))
    if pager_cmd_parts:
        if WIN:
            return _tempfilepager(pager_cmd_parts, color)
        return _pipepager(pager_cmd_parts, color)

    if os.environ.get("TERM") in ("dumb", "emacs"):
        return _nullpager(stdout, color)
    if WIN or sys.platform.startswith("os2"):
        return _tempfilepager(["more"], color)
    return _pipepager(["less"], color)


@contextlib.contextmanager
def get_pager_file(color: bool | None = None) -> t.Generator[t.TextIO, None, None]:
    """Context manager.

    Yields a writable file-like object which can be used as an output pager.

    .. versionadded:: 8.4.0

    :param color: controls if the pager supports ANSI colors or not.  The
                  default is autodetection.
    """
    with _pager_contextmanager(color=color) as (stream, encoding, color):
        # Split streams by capabilities rather than the abstract TextIO /
        # BinaryIO annotations: buffered text streams can be unwrapped to bytes,
        # while other streams are yielded as-is.
        wrapper: MaybeStripAnsi | None = None
        if _has_binary_buffer(stream):
            # Text stream backed by a binary buffer.
            wrapper = MaybeStripAnsi(stream.buffer, color=color, encoding=encoding)
            stream = wrapper
        try:
            # Narrow the BinaryIO | TextIO union that _pager_contextmanager
            # yields; the caller writes text to the pager.
            yield t.cast(t.TextIO, stream)
        finally:
            try:
                stream.flush()
            finally:
                # Hand the binary buffer back to the pager that produced it
                # rather than letting this TextIOWrapper close it on garbage
                # collection. The pager owns the buffer's lifecycle: subprocess
                # pipes and temp files are closed by their own helpers, while a
                # borrowed stdout must stay open for the caller. detach() runs
                # even if flush() raised, so the buffer is never closed here.
                if wrapper is not None:
                    wrapper.detach()


@contextlib.contextmanager
def _pipepager(
    cmd_parts: list[str], color: bool | None = None
) -> t.Iterator[tuple[t.BinaryIO | t.TextIO, str, bool]]:
    """Page through text by feeding it to another program.

    Invokes the pager via :class:`subprocess.Popen` with an ``argv`` list
    produced by :func:`shlex.split`. The command is resolved to an absolute
    path with :func:`shutil.which` as recommended by the
    :mod:`subprocess` docs for Windows compatibility.

    Invoking a pager through this might support colors: if piping to
    ``less`` and the user hasn't decided on colors, ``LESS=-R`` is set
    automatically.
    """
    # Split the command into the invoked CLI and its parameters.
    if not cmd_parts:
        # No usable pager: fall back to stdout through _nullpager so it gets the
        # same borrowed-stream handling and the caller's stream is not closed.
        stdout = _default_text_stdout() or StringIO()
        with _nullpager(stdout, color) as rv:
            yield rv
        return

    import shutil

    cmd = cmd_parts[0]
    cmd_params = cmd_parts[1:]

    cmd_filepath = shutil.which(cmd)
    if not cmd_filepath:
        # No usable pager: fall back to stdout through _nullpager so it gets the
        # same borrowed-stream handling and the caller's stream is not closed.
        stdout = _default_text_stdout() or StringIO()
        with _nullpager(stdout, color) as rv:
            yield rv
        return

    # Produces a normalized absolute path string.
    # multi-call binaries such as busybox derive their identity from the symlink
    # less -> busybox. resolve() causes them to misbehave. (eg. less becomes busybox)
    cmd_path = Path(cmd_filepath).absolute()
    cmd_name = cmd_path.name

    import subprocess

    # Make a local copy of the environment to not affect the global one.
    env = dict(os.environ)

    # If we're piping to less and the user hasn't decided on colors, we enable
    # them by default we find the -R flag in the command line arguments.
    if color is None and cmd_name == "less":
        less_flags = f"{os.environ.get('LESS', '')}{' '.join(cmd_params)}"
        if not less_flags:
            env["LESS"] = "-R"
            color = True
        elif "r" in less_flags or "R" in less_flags:
            color = True

    if color is None:
# ... truncated by Gatekeeper ...

```

=== TESTING CONVENTIONS IN THIS REPOSITORY ===
Existing test files (follow their style where sensible, but write a standalone pytest module):

### tests/conftest.py
```python
import pytest

from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner(request):
    return CliRunner()

```

### tests/test_arguments.py
```python
import sys
from unittest import mock

import pytest

import click
from click._utils import UNSET


def test_nargs_star(runner):
    @click.command()
    @click.argument("src", nargs=-1)
    @click.argument("dst")
    def copy(src, dst):
        click.echo(f"src={'|'.join(src)}")
        click.echo(f"dst={dst}")

    result = runner.invoke(copy, ["foo.txt", "bar.txt", "dir"])
    assert not result.exception
    assert result.output.splitlines() == ["src=foo.txt|bar.txt", "dst=dir"]


def test_nargs_tup(runner):
    @click.command()
    @click.argument("name", nargs=1)
    @click.argument("point", nargs=2, type=click.INT)
    def copy(name, point):
        click.echo(f"name={name}")
        x, y = point
        click.echo(f"point={x}/{y}")

    result = runner.invoke(copy, ["peter", "1", "2"])
    assert not result.exception
    assert result.output.splitlines() == ["name=peter", "point=1/2"]


@pytest.mark.parametrize(
    "opts",
    [
        dict(type=(str, int)),
        dict(type=click.Tuple([str, int])),
        dict(nargs=2, type=click.Tuple([str, int])),
        dict(nargs=2, type=(str, int)),
    ],
)
def test_nargs_tup_composite(runner, opts):
    @click.command()
    @click.argument("item", **opts)
    def copy(item):
        name, id = item
        click.echo(f"name={name} id={id:d}")

    result = runner.invoke(copy, ["peter", "1"])
    assert result.exception is None
    assert result.output.splitlines() == ["name=peter id=1"]


def test_nargs_mismatch_with_tuple_type():
    with pytest.raises(ValueError, match="nargs.*must be 2.*but it was 3"):

        @click.command()
        @click.argument("test", type=(str, int), nargs=3)
        def cli(_):
            pass


def test_nargs_err(runner):
    @click.command()
    @click.argument("x")
    def copy(x):
        click.echo(x)

    result = runner.invoke(copy, ["foo"])
    assert not result.exception
    assert result.output == "foo\n"

    result = runner.invoke(copy, ["foo", "bar"])
    assert result.exit_code == 2
    assert "Got unexpected extra argument (bar)" in result.output


def test_bytes_args(runner, monkeypatch):
    @click.command()
    @click.argument("arg")
    def from_bytes(arg):
        assert isinstance(arg, str), (
            "UTF-8 encoded argument should be implicitly converted to Unicode"
        )

    # Simulate empty locale environment variables
    monkeypatch.setattr(sys, "getfilesystemencoding", lambda: "utf-8")
    monkeypatch.setattr(sys, "getdefaultencoding", lambda: "utf-8")
    # sys.stdin.encoding is readonly, needs some extra effort to patch.
    stdin = mock.Mock(wraps=sys.stdin)
    stdin.encoding = "utf-8"
    monkeypatch.setattr(sys, "stdin", stdin)

    runner.invoke(
        from_bytes,
        ["Something outside of ASCII range: 林".encode()],
        catch_exceptions=False,
    )


def test_file_args(runner):
    @click.command()
    @click.argument("input", type=click.File("rb"))
    @click.argument("output", type=click.File("wb"))
    def inout(input, output):
        while True:
            chunk = input.read(1024)
            if not chunk:
                break
            output.write(chunk)

    with runner.isolated_filesystem():
        result = runner.invoke(inout, ["-", "hello.txt"], input="Hey!")
        assert result.output == ""
        assert result.exit_code == 0
        with open("hello.txt", "rb") as f:
            assert f.read() == b"Hey!"

        result = runner.invoke(inout, ["hello.txt", "-"])
        assert result.output == "Hey!"
        assert result.exit_code == 0


def test_path_allow_dash(runner):
    @click.command()
    @click.argument("input", type=click.Path(allow_dash=True))
    def foo(input):
        click.echo(input)

    result = runner.invoke(foo, ["-"])
    assert result.output == "-\n"
    assert result.exit_code == 0


def test_file_atomics(runner):
    @click.command()
    @click.argument("output", type=click.File("wb", atomic=True))
    def inout(output):
        output.write(b"Foo bar baz\n")
        output.flush()
        with open(output.name, "rb") as f:
            old_content = f.read()
            assert old_content == b"OLD\n"

    with runner.isolated_filesystem():
        with open("foo.txt", "wb") as f:
            f.write(b"OLD\n")
        result = runner.invoke(inout, ["foo.txt"], input="Hey!", catch_exceptions=False)
        assert result.output == ""
        assert result.exit_code == 0
        with open("foo.txt", "rb") as f:
            assert f.read() == b"Foo bar baz\n"


def test_stdout_default(runner):
    @click.command()
    @click.argument("output", type=click.File("w"), default="-")
    def inout(output):
        output.write("Foo bar baz\n")
        output.flush()

    result = runner.invoke(inout, [])
    assert not result.exception
    assert result.output == "Foo bar baz\n"
    assert result.stdout == "Foo bar baz\n"
    assert not result.stderr


@pytest.mark.parametrize(
    ("nargs", "value", "expect"),
    [
        (2, "", None),
        (2, "a", "Takes 2 values but 1 was given."),
        (2, "a b", ("a", "b")),
        (2, "a b c", "Takes 2 values but 3 were given."),
        (-1, "a b c", ("a", "b", "c")),
        (-1, "", ()),
    ],
)
def test_nargs_envvar(runner, nargs, value, expect):
    if nargs == -1:
        param = click.argument("arg", envvar="X", nargs=nargs)
    else:
        param = click.option("--arg", envvar="X", nargs=nargs)

    @click.command()
    @param
    def cmd(arg):
        return arg

    result = runner.invoke(cmd, env={"X": value}, standalone_mode=False)

    if isinstance(expect, str):
        assert isinstance(result.exception, click.BadParameter)
        assert expect in result.exception.format_message()
    else:
        assert result.return_value == expect

```

=== TASK SPECIFICATIONS (increasing specificity) ===
TIER 1 (vague):
Add support for tracking and formatting elapsed time directly in the ProgressBar class with a new configuration option.

TIER 2 (standard):
Extend the ProgressBar class to accept an optional boolean parameter `show_elapsed` (defaulting to False) and a helper method `format_elapsed()` that formats the running duration since start. When `show_elapsed` is enabled, include the formatted elapsed time string in the progress line info bits separated by the configured info separator.

TIER 3 (strict):
Modify the `ProgressBar.__init__` method in `src/click/_termui_impl.py` to accept a new keyword argument `show_elapsed: bool = False`, and store it as `self.show_elapsed`. Add a public method `format_elapsed(self) -> str` to `ProgressBar` which computes the elapsed time as `time.time() - self.start` and formats it as a string: if the elapsed time is 1 hour or more, format it as '{h:02}:{m:02}:{s:02}' where hours, minutes, and seconds are extracted appropriately; otherwise format it as '{m:02}:{s:02}' for minutes and seconds, or if under a minute, '00:{s:02}' (or standard MM:SS / HH:MM:SS format based on total seconds). Update `format_progress_line` so that if `self.show_elapsed` is True, the formatted elapsed time returned by `self.format_elapsed()` is appended to `info_bits` prior to rendering. Calling existing progress bar usages without `show_elapsed` must retain identical output and default to False.

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
- ProgressBar accepts the `show_elapsed` parameter in its constructor, defaulting to False.
- Calling `bar.format_elapsed()` returns a formatted string representing the elapsed time since the progress bar was created.
- When `show_elapsed=True`, the elapsed time string is included in the rendered progress line output.
- When `show_elapsed=False` (default), the progress bar output remains identical to existing behavior without elapsed time info.
- The format of `format_elapsed()` correctly uses MM:SS for durations under an hour and HH:MM:SS for durations of an hour or more.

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
