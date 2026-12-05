"""Deterministic alignment checks that do not depend on a model.

An LLM judge can miss a *logical* contradiction in a hidden test suite. The clearest example found
in this project: the tier-3 specification declares ``subscriber_count(self, sender=ANY)`` and the
suite asserted ``sig.subscriber_count() == 3`` next to ``sig.subscriber_count(ANY) == 1`` — two
calls with identical effective arguments expecting different values. No implementation can pass
that, so the task must be rejected on test quality, not on the implementation.

This module normalises simple ``assert <call>(...) == <constant>`` comparisons, fills in declared
default arguments from the specification, and reports groups where the same effective call is
asserted to return different values.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

SIGNATURE_RE = re.compile(
    r"(?P<name>[A-Za-z_][\w.]*)\s*\((?P<params>[^()]*)\)\s*(?:->\s*[^:\n]+)?", re.DOTALL
)


@dataclass(frozen=True)
class Contradiction:
    function: str
    arguments: str
    expectations: tuple[str, ...]
    locations: tuple[str, ...]

    def describe(self) -> str:
        return (
            f"{self.function}({self.arguments}) is asserted to return "
            f"{' and '.join(self.expectations)} ({', '.join(self.locations)})"
        )


def _signature_params(spec_text: str) -> dict[str, list[tuple[str, str | None]]]:
    """Map function name -> [(param, default_source)] parsed from the specification text."""
    signatures: dict[str, list[tuple[str, str | None]]] = {}
    for match in SIGNATURE_RE.finditer(spec_text or ""):
        name = match.group("name").split(".")[-1]
        raw = match.group("params").strip()
        if not raw or name in signatures:
            continue
        try:
            parsed = ast.parse(f"def _f({raw}):\n    pass\n").body[0]
        except SyntaxError:
            continue
        assert isinstance(parsed, ast.FunctionDef)
        params: list[tuple[str, str | None]] = []
        positional = [*parsed.args.posonlyargs, *parsed.args.args]
        defaults = [None] * (len(positional) - len(parsed.args.defaults)) + list(parsed.args.defaults)
        for arg, default in zip(positional, defaults):
            params.append((arg.arg, ast.unparse(default) if default is not None else None))
        if params and params[0][0] in {"self", "cls"}:
            params = params[1:]
        signatures[name] = params
    return signatures


def _normalise_call(
    call: ast.Call, params: list[tuple[str, str | None]]
) -> tuple[str, tuple[tuple[str, str], ...]] | None:
    """Return (function_name, normalised args) with declared defaults filled in."""
    func = call.func
    if isinstance(func, ast.Attribute):
        name = func.attr
    elif isinstance(func, ast.Name):
        name = func.id
    else:
        return None
    if not params:
        return None
    values: dict[str, str] = {}
    for index, arg in enumerate(call.args):
        if index >= len(params):
            return None
        values[params[index][0]] = ast.unparse(arg)
    for keyword in call.keywords:
        if keyword.arg is None:
            return None
        values[keyword.arg] = ast.unparse(keyword.value)
    for param_name, default in params:
        if param_name not in values:
            if default is None:
                return None  # required argument missing: not comparable
            values[param_name] = default
    ordered = tuple((param_name, values[param_name]) for param_name, _ in params if param_name in values)
    return name, ordered


def detect_contradictions(test_source: str, spec_text: str) -> list[Contradiction]:
    """Return groups where one effective call is asserted to have different results."""
    try:
        tree = ast.parse(test_source)
    except SyntaxError:
        return []
    signatures = _signature_params(spec_text)
    if not signatures:
        return []

    observations: dict[tuple[str, tuple[tuple[str, str], ...]], dict[str, list[str]]] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test"):
            continue
        # Only consecutive assertions with no intermediate statement are compared: connecting a
        # receiver, deleting one or collecting garbage legitimately changes later counts.
        epoch = 0
        for statement in node.body:
            if not isinstance(statement, ast.Assert):
                epoch += 1
                continue
            if not isinstance(statement.test, ast.Compare):
                epoch += 1
                continue
            compare = statement.test
            if len(compare.ops) != 1 or not isinstance(compare.ops[0], ast.Eq):
                epoch += 1
                continue
            left, right = compare.left, compare.comparators[0]
            if not isinstance(left, ast.Call) or not isinstance(right, ast.Constant):
                epoch += 1
                continue
            func_name = left.func.attr if isinstance(left.func, ast.Attribute) else getattr(left.func, "id", "")
            normalised = _normalise_call(left, signatures.get(func_name, []))
            if normalised is None:
                epoch += 1
                continue
            expected = ast.unparse(right)
            key = (normalised[0], normalised[1], epoch)  # type: ignore[assignment]
            observations.setdefault(key, {}).setdefault(expected, []).append(
                f"{node.name}:{statement.lineno}"
            )

    contradictions: list[Contradiction] = []
    for key, expectations in observations.items():
        func_name, arguments = key[0], key[1]
        if len(expectations) < 2:
            continue
        contradictions.append(
            Contradiction(
                function=func_name,
                arguments=", ".join(f"{name}={value}" for name, value in arguments),
                expectations=tuple(sorted(expectations)),
                locations=tuple(loc for locs in expectations.values() for loc in locs),
            )
        )
    return contradictions
