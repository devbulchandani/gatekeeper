"""Diff-scoped AST mutation engine.

Only lines *added by the reference patch* are eligible. Each mutation is a single
textual substitution derived from an AST node that spans a changed line, so the mutant
program stays valid Python and unrelated repository code is byte-identical.
"""

from __future__ import annotations

import ast
import random
from dataclasses import dataclass
from typing import Iterable

COMPARISON_SWAPS: dict[type[ast.cmpop], tuple[str, str]] = {
    ast.Lt: ("<", "<="),
    ast.LtE: ("<=", "<"),
    ast.Eq: ("==", "!="),
    ast.NotEq: ("!=", "=="),
    ast.Gt: (">", ">="),
    ast.GtE: (">=", ">"),
}

ARITHMETIC_SWAPS: dict[type[ast.operator], tuple[str, str]] = {
    ast.Add: ("+", "-"),
    ast.Sub: ("-", "+"),
}

BOOLOP_SWAPS: dict[type[ast.boolop], tuple[str, str]] = {
    ast.And: ("and", "or"),
    ast.Or: ("or", "and"),
}


@dataclass(frozen=True)
class Mutation:
    file: str
    lineno: int
    col: int
    operator: str
    original: str
    mutated: str
    start: int
    end: int

    @property
    def key(self) -> str:
        return f"{self.file}:{self.lineno}:{self.col}:{self.operator}:{self.mutated}"


class _SourceIndex:
    """Maps ``(lineno, utf8_byte_col)`` to character offsets in the source text."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.lines = source.splitlines(keepends=True)
        self.starts: list[int] = []
        offset = 0
        for line in self.lines:
            self.starts.append(offset)
            offset += len(line)

    def offset(self, lineno: int, col: int) -> int:
        if lineno < 1 or lineno > len(self.lines):
            raise IndexError(f"line {lineno} outside source")
        base = self.starts[lineno - 1]
        line = self.lines[lineno - 1]
        if line.isascii():
            return base + col
        prefix_bytes = line.encode("utf-8")[:col]
        return base + len(prefix_bytes.decode("utf-8", errors="ignore"))

    def line_text(self, lineno: int) -> str:
        return self.lines[lineno - 1].rstrip("\n") if 0 < lineno <= len(self.lines) else ""


def _node_span(index: _SourceIndex, node: ast.AST) -> tuple[int, int]:
    start = index.offset(node.lineno, node.col_offset)
    end = index.offset(node.end_lineno, node.end_col_offset)  # type: ignore[attr-defined]
    return start, end


def _find_token(slice_text: str, candidates: Iterable[str]) -> tuple[int, str] | None:
    """Find the earliest operator token in ``slice_text``, preferring longer tokens."""
    best: tuple[int, str] | None = None
    ordered = sorted(set(candidates), key=len, reverse=True)
    for token in ordered:
        position = slice_text.find(token)
        if position == -1:
            continue
        if best is None or position < best[0]:
            best = (position, token)
    return best


def _add(
    mutations: list[Mutation],
    *,
    file: str,
    index: _SourceIndex,
    lineno: int,
    col: int,
    operator: str,
    start: int,
    end: int,
    mutated: str,
    original: str,
) -> None:
    if start >= end:
        return
    mutations.append(
        Mutation(
            file=file,
            lineno=lineno,
            col=col,
            operator=operator,
            original=original,
            mutated=mutated,
            start=start,
            end=end,
        )
    )


def generate_mutations(source: str, changed_lines: set[int], *, file: str = "") -> list[Mutation]:
    """Return every eligible single-point mutation on the given added lines."""
    index = _SourceIndex(source)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    mutations: list[Mutation] = []

    def eligible(lineno: int) -> bool:
        return lineno in changed_lines

    class Visitor(ast.NodeVisitor):
        def visit_Import(self, node: ast.Import) -> None:  # noqa: N802
            return

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:  # noqa: N802
            return

        def visit_Compare(self, node: ast.Compare) -> None:  # noqa: N802
            left = node.left
            for operator_node, comparator in zip(node.ops, node.comparators):
                swap = COMPARISON_SWAPS.get(type(operator_node))
                if swap:
                    left_end = _node_span(index, left)[1]
                    right_start = _node_span(index, comparator)[0]
                    slice_text = source[left_end:right_start]
                    found = _find_token(slice_text, {swap[0]})
                    if found and eligible(left.end_lineno):
                        token_start = left_end + found[0]
                        _add(
                            mutations,
                            file=file,
                            index=index,
                            lineno=left.end_lineno,
                            col=left.end_col_offset + found[0],
                            operator="comparison",
                            start=token_start,
                            end=token_start + len(swap[0]),
                            mutated=swap[1],
                            original=swap[0],
                        )
                left = comparator
            self.generic_visit(node)

        def visit_BinOp(self, node: ast.BinOp) -> None:  # noqa: N802
            swap = ARITHMETIC_SWAPS.get(type(node.op))
            if swap:
                left_start, left_end = _node_span(index, node.left)
                right_start, _ = _node_span(index, node.right)
                slice_text = source[left_end:right_start]
                found = _find_token(slice_text, {swap[0]})
                if found and eligible(node.left.end_lineno):
                    token_start = left_end + found[0]
                    _add(
                        mutations,
                        file=file,
                        index=index,
                        lineno=node.left.end_lineno,
                        col=node.left.end_col_offset + found[0],
                        operator="arithmetic",
                        start=token_start,
                        end=token_start + len(swap[0]),
                        mutated=swap[1],
                        original=swap[0],
                    )
            self.generic_visit(node)

        def visit_BoolOp(self, node: ast.BoolOp) -> None:  # noqa: N802
            swap = BOOLOP_SWAPS.get(type(node.op))
            if swap:
                first_start, first_end = _node_span(index, node.values[0])
                second_start, _ = _node_span(index, node.values[1])
                slice_text = source[first_end:second_start]
                found = _find_token(slice_text, {swap[0]})
                if found and eligible(node.values[0].end_lineno):
                    token_start = first_end + found[0]
                    _add(
                        mutations,
                        file=file,
                        index=index,
                        lineno=node.values[0].end_lineno,
                        col=node.values[0].end_col_offset + found[0],
                        operator="boolop",
                        start=token_start,
                        end=token_start + len(swap[0]),
                        mutated=swap[1],
                        original=swap[0],
                    )
            self.generic_visit(node)

        def visit_Constant(self, node: ast.Constant) -> None:  # noqa: N802
            if not node.lineno or not eligible(node.lineno):
                return
            start, end = _node_span(index, node)
            if node.value is True:
                _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                     operator="bool_constant", start=start, end=end, mutated="False", original="True")
            elif node.value is False:
                _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                     operator="bool_constant", start=start, end=end, mutated="True", original="False")
            elif type(node.value) in (int, float):
                mutated = type(node.value)(node.value + 1)
                _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                     operator="numeric", start=start, end=end,
                     mutated=repr(mutated), original=repr(node.value))
            elif isinstance(node.value, str) and node.value:
                _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                     operator="string_constant", start=start, end=end,
                     mutated='""', original=repr(node.value)[:60])

        def visit_Return(self, node: ast.Return) -> None:  # noqa: N802
            if node.value is not None and eligible(node.lineno) and node.end_lineno == node.lineno:
                start, end = _node_span(index, node.value)
                if end > start:
                    _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                         operator="return_value", start=start, end=end, mutated="None",
                         original=source[start:end][:60])
            self.generic_visit(node)

        def visit_Expr(self, node: ast.Expr) -> None:  # noqa: N802
            # Statement deletion for a single-line expression statement (e.g. `yield from self`,
            # `self.cache.clear()`). Docstrings and bare literals are skipped: removing them
            # cannot change behaviour, so they would be equivalent mutants.
            if (
                eligible(node.lineno)
                and node.end_lineno == node.lineno
                and not isinstance(node.value, ast.Constant)
            ):
                start, end = _node_span(index, node)
                _add(mutations, file=file, index=index, lineno=node.lineno, col=node.col_offset,
                     operator="statement_deletion", start=start, end=end, mutated="pass",
                     original=source[start:end][:60])
            self.generic_visit(node)

        def visit_If(self, node: ast.If) -> None:  # noqa: N802
            _negate_condition(node.test)
            self.generic_visit(node)

        def visit_While(self, node: ast.While) -> None:  # noqa: N802
            _negate_condition(node.test)
            self.generic_visit(node)

        def visit_IfExp(self, node: ast.IfExp) -> None:  # noqa: N802
            _negate_condition(node.test)
            self.generic_visit(node)

        def _negate(self, test: ast.AST) -> None:
            _negate_condition(test)

    def _negate_condition(test: ast.AST) -> None:
        start, end = _node_span(index, test)
        segment = source[start:end]
        if not segment.strip() or not eligible(test.lineno):
            return
        _add(
            mutations,
            file=file,
            index=index,
            lineno=test.lineno,
            col=test.col_offset,
            operator="condition_negation",
            start=start,
            end=end,
            mutated=f"not ({segment})",
            original=segment,
        )

    Visitor().visit(tree)

    unique: dict[str, Mutation] = {}
    for mutation in mutations:
        unique.setdefault(mutation.key, mutation)
    return sorted(unique.values(), key=lambda m: (m.lineno, m.col, m.operator, m.mutated))


def render_mutant(source: str, mutation: Mutation) -> str:
    """Apply a mutation as a pure textual substitution."""
    return source[: mutation.start] + mutation.mutated + source[mutation.end :]


def is_valid_program(source: str, filename: str = "<mutant>") -> bool:
    try:
        compile(source, filename, "exec")
        return True
    except SyntaxError:
        return False


OPERATOR_PRIORITY = (
    "comparison",
    "arithmetic",
    "condition_negation",
    "boolop",
    "bool_constant",
    "numeric",
    "string_constant",
    "return_value",
    "statement_deletion",
)


def select_mutations(mutations: list[Mutation], limit: int, seed: int = 42) -> list[Mutation]:
    """Deterministically spread a bounded selection across operators and files."""
    if limit <= 0 or len(mutations) <= limit:
        return list(mutations)
    rng = random.Random(seed)
    buckets: dict[str, list[Mutation]] = {}
    for mutation in mutations:
        buckets.setdefault(mutation.operator, []).append(mutation)
    for bucket in buckets.values():
        rng.shuffle(bucket)
    chosen: list[Mutation] = []
    order = [op for op in OPERATOR_PRIORITY if op in buckets] + [op for op in buckets if op not in OPERATOR_PRIORITY]
    while len(chosen) < limit:
        progressed = False
        for operator in order:
            bucket = buckets[operator]
            if bucket:
                chosen.append(bucket.pop())
                progressed = True
                if len(chosen) == limit:
                    break
        if not progressed:
            break
    return sorted(chosen, key=lambda m: (m.file, m.lineno, m.col, m.operator))
