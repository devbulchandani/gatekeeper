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
### FILE: src/click/shell_completion.py
```python
from __future__ import annotations

import collections.abc as cabc
import os
import re
import typing as t
from gettext import gettext as _

from .core import Argument
from .core import Command
from .core import Context
from .core import Group
from .core import Option
from .core import Parameter
from .core import ParameterSource
from .utils import echo


def shell_complete(
    cli: Command,
    ctx_args: cabc.MutableMapping[str, t.Any],
    prog_name: str,
    complete_var: str,
    instruction: str,
) -> t.Literal[0, 1]:
    """Perform shell completion for the given CLI program.

    :param cli: Command being called.
    :param ctx_args: Extra arguments to pass to
        ``cli.make_context``.
    :param prog_name: Name of the executable in the shell.
    :param complete_var: Name of the environment variable that holds
        the completion instruction.
    :param instruction: Value of ``complete_var`` with the completion
        instruction and shell, in the form ``instruction_shell``.
    :return: Status code to exit with.
    """
    shell, _, instruction = instruction.partition("_")
    comp_cls = get_completion_class(shell)

    if comp_cls is None:
        return 1

    comp = comp_cls(cli, ctx_args, prog_name, complete_var)

    # Write bytes, otherwise Windows text stdout translates LF to CRLF and breaks.
    if instruction == "source":
        echo(comp.source().encode(), nl=False)
        return 0

    if instruction == "complete":
        echo(comp.complete().encode())
        return 0

    return 1


if t.TYPE_CHECKING:
    from typing_extensions import TypeVar

    # `Any` is used as default for backwards compatibility (instead of e.g. `str`)
    _ValueT_co = TypeVar("_ValueT_co", covariant=True, default=t.Any)
else:
    _ValueT_co = t.TypeVar("_ValueT_co", covariant=True)


class CompletionItem(t.Generic[_ValueT_co]):
    """Represents a completion value and metadata about the value. The
    default metadata is ``type`` to indicate special shell handling,
    and ``help`` if a shell supports showing a help string next to the
    value.

    Arbitrary parameters can be passed when creating the object, and
    accessed using ``item.attr``. If an attribute wasn't passed,
    accessing it returns ``None``.

    :param value: The completion suggestion.
    :param type: Tells the shell script to provide special completion
        support for the type. Click uses ``"dir"`` and ``"file"``.
    :param help: String shown next to the value if supported.
    :param kwargs: Arbitrary metadata. The built-in implementations
        don't use this, but custom type completions paired with custom
        shell support could use it.
    """

    __slots__ = ("value", "type", "help", "_info")

    def __init__(
        self,
        value: _ValueT_co,
        type: str = "plain",
        help: str | None = None,
        **kwargs: t.Any,
    ) -> None:
        self.value: _ValueT_co = value
        self.type: str = type
        self.help: str | None = help
        self._info = kwargs

    def __getattr__(self, name: str) -> t.Any:
        return self._info.get(name)


# Only Bash >= 4.4 has the nosort option.
_SOURCE_BASH = """\
%(complete_func)s() {
    local IFS=$'\\n'
    local response

    response=$(env COMP_WORDS="${COMP_WORDS[*]}" COMP_CWORD=$COMP_CWORD \
%(complete_var)s=bash_complete $1)

    for completion in $response; do
        IFS=',' read type value <<< "$completion"

        if [[ $type == 'dir' ]]; then
            COMPREPLY=()
            compopt -o dirnames
        elif [[ $type == 'file' ]]; then
            COMPREPLY=()
            compopt -o default
        elif [[ $type == 'plain' ]]; then
            COMPREPLY+=($value)
        fi
    done

    return 0
}

%(complete_func)s_setup() {
    complete -o nosort -F %(complete_func)s %(prog_name)s
}

%(complete_func)s_setup;
"""

# See ZshComplete.format_completion below, and issue #2703, before
# changing this script.
#
# (TL;DR: _describe is picky about the format, but this Zsh script snippet
# is already widely deployed.  So freeze this script, and use clever-ish
# handling of colons in ZshComplet.format_completion.)
_SOURCE_ZSH = """\
#compdef %(prog_name)s

%(complete_func)s() {
    local -a completions
    local -a completions_with_descriptions
    local -a response
    (( ! $+commands[%(prog_name)s] )) && return 1

    response=("${(@f)$(env COMP_WORDS="${words[*]}" COMP_CWORD=$((CURRENT-1)) \
%(complete_var)s=zsh_complete %(prog_name)s)}")

    for type key descr in ${response}; do
        if [[ "$type" == "plain" ]]; then
            if [[ "$descr" == "_" ]]; then
                completions+=("$key")
            else
                completions_with_descriptions+=("$key":"$descr")
            fi
        elif [[ "$type" == "dir" ]]; then
            _path_files -/
        elif [[ "$type" == "file" ]]; then
            _path_files -f
        fi
    done

    if [ -n "$completions_with_descriptions" ]; then
        _describe -V unsorted completions_with_descriptions -U
    fi

    if [ -n "$completions" ]; then
        compadd -U -V unsorted -a completions
    fi
}

if [[ $zsh_eval_context[-1] == loadautofunc ]]; then
    # autoload from fpath, call function directly
    %(complete_func)s "$@"
else
    # eval/source/. command, register function for later
    compdef %(complete_func)s %(prog_name)s
fi
"""

_SOURCE_FISH = """\
function %(complete_func)s;
    set -l response (env %(complete_var)s=fish_complete COMP_WORDS=(commandline -cp) \
COMP_CWORD=(commandline -t) %(prog_name)s);

    for completion in $response;
        set -l metadata (string split "," $completion);

        if test $metadata[1] = "dir";
            __fish_complete_directories $metadata[2];
        else if test $metadata[1] = "file";
            __fish_complete_path $metadata[2];
        else if test $metadata[1] = "plain";
            echo $metadata[2];
        end;
    end;
end;

complete --no-files --command %(prog_name)s --arguments \
"(%(complete_func)s)";
"""


class _SourceVarsDict(t.TypedDict):
    complete_func: str
    complete_var: str
    prog_name: str


class ShellComplete:
    """Base class for providing shell completion support. A subclass for
    a given shell will override attributes and methods to implement the
    completion instructions (``source`` and ``complete``).

    :param cli: Command being called.
    :param prog_name: Name of the executable in the shell.
    :param complete_var: Name of the environment variable that holds
        the completion instruction.

    .. versionadded:: 8.0
    """

    name: t.ClassVar[str]
    """Name to register the shell as with :func:`add_completion_class`.
    This is used in completion instructions (``{name}_source`` and
    ``{name}_complete``).
    """

    source_template: t.ClassVar[str]
    """Completion script template formatted by :meth:`source`. This must
    be provided by subclasses.
    """

    cli: Command
    ctx_args: cabc.MutableMapping[str, t.Any]
    prog_name: str
    complete_var: str

    def __init__(
        self,
        cli: Command,
        ctx_args: cabc.MutableMapping[str, t.Any],
        prog_name: str,
        complete_var: str,
    ) -> None:
        self.cli = cli
        self.ctx_args = ctx_args
        self.prog_name = prog_name
        self.complete_var = complete_var

    @property
    def func_name(self) -> str:
        """The name of the shell function defined by the completion
        script.
        """
        safe_name = re.sub(r"\W*", "", self.prog_name.replace("-", "_"), flags=re.ASCII)
        return f"_{safe_name}_completion"

    def source_vars(self) -> _SourceVarsDict:
        """Vars for formatting :attr:`source_template`.

        By default this provides ``complete_func``, ``complete_var``,
        and ``prog_name``.
        """
        return {
            "complete_func": self.func_name,
            "complete_var": self.complete_var,
            "prog_name": self.prog_name,
        }

    def source(self) -> str:
        """Produce the shell script that defines the completion
        function. By default this ``%``-style formats
        :attr:`source_template` with the dict returned by
        :meth:`source_vars`.
        """
        return self.source_template % self.source_vars()

    def get_completion_args(self) -> tuple[list[str], str]:
        """Use the env vars defined by the shell script to return a
        tuple of ``args, incomplete``. This must be implemented by
        subclasses.
        """
        raise NotImplementedError

    def get_completions(
        self, args: list[str], incomplete: str
    ) -> list[CompletionItem[str]]:
        """Determine the context and last complete command or parameter
        from the complete args. Call that object's ``shell_complete``
        method to get the completions for the incomplete value.

        :param args: List of complete args before the incomplete value.
        :param incomplete: Value being completed. May be empty.
        """
        ctx = _resolve_context(self.cli, self.ctx_args, self.prog_name, args)
        obj, incomplete = _resolve_incomplete(ctx, args, incomplete)
        return obj.shell_complete(ctx, incomplete)

    def format_completion(self, item: CompletionItem[str]) -> str:
        """Format a completion item into the form recognized by the
        shell script. This must be implemented by subclasses.

        :param item: Completion item to format.
        """
        raise NotImplementedError

    def complete(self) -> str:
        """Produce the completion data to send back to the shell.

        By default this calls :meth:`get_completion_args`, gets the
        completions, then calls :meth:`format_completion` for each
        completion.
        """
        args, incomplete = self.get_completion_args()
        completions = self.get_completions(args, incomplete)
        out = [self.format_completion(item) for item in completions]
        return "\n".join(out)


class BashComplete(ShellComplete):
    """Shell completion for Bash."""

    name: t.ClassVar[str] = "bash"
    source_template: t.ClassVar[str] = _SOURCE_BASH

    @staticmethod
    def _check_version() -> None:
        import shutil
        import subprocess

        bash_exe = shutil.which("bash")

        if bash_exe is None:
            match = None
        else:
            output = subprocess.run(
                [bash_exe, "--norc", "-c", 'echo "${BASH_VERSION}"'],
                stdout=subprocess.PIPE,
            )
            match = re.search(r"^(\d+)\.(\d+)\.\d+", output.stdout.decode())

        if match is not None:
            major, minor = match.groups()

            if major < "4" or major == "4" and minor < "4":
                echo(
                    _(
                        "Shell completion is not supported for Bash"
                        " versions older than 4.4."
                    ),
                    err=True,
                )
        else:
            echo(
                _("Couldn't detect Bash version, shell completion is not supported."),
                err=True,
            )

    def source(self) -> str:
        self._check_version()
        return super().source()

    def get_completion_args(self) -> tuple[list[str], str]:
        cwords = split_arg_string(os.environ["COMP_WORDS"])
        cword = int(os.environ["COMP_CWORD"])
        args = cwords[1:cword]

        try:
            incomplete = cwords[cword]
        except IndexError:
            incomplete = ""

        return args, incomplete

    def format_completion(self, item: CompletionItem[t.Any]) -> str:
        return f"{item.type},{item.value}"


class ZshComplete(ShellComplete):
    """Shell completion for Zsh."""

    name: t.ClassVar[str] = "zsh"
    source_template: t.ClassVar[str] = _SOURCE_ZSH

    def get_completion_args(self) -> tuple[list[str], str]:
        cwords = split_arg_string(os.environ["COMP_WORDS"])
        cword = int(os.environ["COMP_CWORD"])
        args = cwords[1:cword]

        try:
            incomplete = cwords[cword]
        except IndexError:
            incomplete = ""

        return args, incomplete

    def format_completion(self, item: CompletionItem[str]) -> str:
        help_ = item.help or "_"
        # The zsh completion script uses `_describe` on items with help
        # texts (which splits the item help from the item value at the
        # first unescaped colon) and `compadd` on items without help
        # text (which uses the item value as-is and does not support
        # colon escaping).  So escape colons in the item value if and
        # only if the item help is not the sentinel "_" value, as used
        # by the completion script.
        #
        # (The zsh completion script is potentially widely deployed, and
        # thus harder to fix than this method.)
        #
        # See issue #1812 and issue #2703 for further context.
        value = item.value.replace(":", r"\:") if help_ != "_" else item.value
        return f"{item.type}\n{value}\n{help_}"


class FishComplete(ShellComplete):
    """Shell completion for Fish."""

    name: t.ClassVar[str] = "fish"
    source_template: t.ClassVar[str] = _SOURCE_FISH

    def get_completion_args(self) -> tuple[list[str], str]:
        cwords = split_arg_string(os.environ["COMP_WORDS"])
        incomplete = os.environ["COMP_CWORD"]
        if incomplete:
            incomplete = split_arg_string(incomplete)[0]
        args = cwords[1:]

        # Fish stores the partial word in both COMP_WORDS and
        # COMP_CWORD, remove it from complete args.
        if incomplete and args and args[-1] == incomplete:
            args.pop()

        return args, incomplete

    def format_completion(self, item: CompletionItem[str]) -> str:
        """
        .. versionchanged:: 8.4.2
            Escape newlines and replace tabs with spaces in the help text to
            fix completion errors with multi-line help strings.
        """
        # According to https://fishshell.com/docs/current/cmds/complete.html
        # Command substitutions found in ARGUMENTS should return a newline-
        # separated list of arguments, and each argument may optionally have a tab
        # character followed by the argument description.
        if item.help:
            help_ = item.help.replace("\n", "\\n").replace("\t", " ")
            return f"{item.type},{item.value}\t{help_}"

        return f"{item.type},{item.value}"


_available_shells: t.Final[dict[str, type[ShellComplete]]] = {
    "bash": BashComplete,
    "fish": FishComplete,
    "zsh": ZshComplete,
}

_ShellCompleteT = t.TypeVar("_ShellCompleteT", bound="ShellComplete")


def add_completion_class(
    cls: type[_ShellCompleteT], name: str | None = None
) -> type[_ShellCompleteT]:
    """Register a :class:`ShellComplete` subclass under the given name.
    The name will be provided by the completion instruction environment
    variable during completion.

    :param cls: The completion class that will handle completion for the
        shell.
    :param name: Name to register the class under. Defaults to the
        class's ``name`` attribute.
    """
    if name is None:
        name = cls.name

    _available_shells[name] = cls

    return cls


@t.overload
def get_completion_class(shell: t.Literal["bash"]) -> type[BashComplete]: ...
@t.overload
def get_completion_class(shell: t.Literal["fish"]) -> type[FishComplete]: ...
@t.overload
def get_completion_class(shell: t.Literal["zsh"]) -> type[ZshComplete]: ...
@t.overload
def get_completion_class(shell: str) -> type[ShellComplete] | None: ...
def get_completion_class(shell: str) -> type[ShellComplete] | None:
    """Look up a registered :class:`ShellComplete` subclass by the name
    provided by the completion instruction environment variable. If the
    name isn't registered, returns ``None``.

    :param shell: Name the class is registered under.
    """
    return _available_shells.get(shell)


def split_arg_string(string: str) -> list[str]:
    """Split an argument string as with :func:`shlex.split`, but don't
    fail if the string is incomplete. Ignores a missing closing quote or
    incomplete escape sequence and uses the partial token as-is.

    .. code-block:: python

        split_arg_string("example 'my file")
        ["example", "my file"]

        split_arg_string("example my\\")
        ["example", "my"]

    :param string: String to split.

    .. versionchanged:: 8.2
        Moved to ``shell_completion`` from ``parser``.
    """
    import shlex

    lex = shlex.shlex(string, posix=True)
    lex.whitespace_split = True
    lex.commenters = ""
    out = []

    try:
        for token in lex:
            out.append(token)
    except ValueError:
        # Raised when end-of-string is reached in an invalid state. Use
        # the partial token as-is. The quote or escape character is in
        # lex.state, not lex.token.
        out.append(lex.token)

    return out


def _is_incomplete_argument(ctx: Context, param: Parameter) -> bool:
    """Determine if the given parameter is an argument that can still
    accept values.

    :param ctx: Invocation context for the command represented by the
        parsed complete args.
    :param param: Argument object being checked.
    """
    if not isinstance(param, Argument):
        return False

    value = ctx.params.get(param.name)
    return (
        param.nargs == -1
        or ctx.get_parameter_source(param.name) is not ParameterSource.COMMANDLINE
        or (
            param.nargs > 1
            and isinstance(value, (tuple, list))
            and len(value) < param.nargs
        )
    )


def _start_of_option(ctx: Context, value: str) -> bool:
    """Check if the value looks like the start of an option."""
    if not value:
        return False

    c = value[0]
    return c in ctx._opt_prefixes


def _is_incomplete_option(ctx: Context, args: list[str], param: Parameter) -> bool:
    """Determin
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
Add support for filtering completion items in shell completion classes by supplying a custom predicate function.

TIER 2 (standard):
Extend the ShellComplete base class and its subclasses to optionally accept a filter predicate function when instantiating or invoking completion retrieval. This predicate takes a CompletionItem and returns a boolean indicating whether the item should be kept in the generated completion list.

TIER 3 (strict):
Modify the ShellComplete class constructor in src/click/shell_completion.py to accept an optional keyword argument `item_filter: t.Callable[[CompletionItem[t.Any]], bool] | None = None`. Store this callable on the instance as `self.item_filter`. In `ShellComplete.get_completions(self, args: list[str], incomplete: str) -> list[CompletionItem[str]]`, after obtaining the list of completion items from `obj.shell_complete(ctx, incomplete)`, if `self.item_filter` is not None, filter the list of items using `[item for item in completions if self.item_filter(item)]` before returning. When `item_filter` is None or not provided, preserve the exact existing behaviour.

=== CONCRETE BEHAVIOURS THE SPECIFICATION PROMISES ===
- Instantiating ShellComplete or its subclasses (BashComplete, ZshComplete, FishComplete) without specifying item_filter behaves identically to the existing implementation.
- Providing an item_filter callable that returns False for specific completion items causes those items to be excluded from the results returned by get_completions().
- Providing an item_filter callable that returns True for all items keeps all completion items in the results.
- The item_filter callable receives the CompletionItem instance as its argument.
- Filtering correctly applies to completion items generated by any command or parameter shell_complete method.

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
