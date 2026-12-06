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


# ---------------------------------------------------------------------------
# Tier-interface leaks
# ---------------------------------------------------------------------------
TIER_ORDER = {"tier1": 1, "tier2": 2, "tier3": 3}
# Keyword arguments of pytest's own helpers are test plumbing, not the repository interface.
PLUMBING_CALLS = {
    "parametrize",
    "raises",
    "warns",
    "approx",
    "fixture",
    "skip",
    "skipif",
    "xfail",
    "mark",
    "setenv",
    "delenv",
    "chdir",
}
# `**{"a": 1}` style calls have no keyword name; they cannot be checked here.
_PLUMBING_ROOTS = {"pytest", "mark"}


@dataclass(frozen=True)
class TierLeak:
    """A lower-tier test that depends on an interface only a higher tier documents."""

    test_name: str
    tier: str
    keyword: str
    location: str

    def describe(self) -> str:
        return (
            f"{self.tier} test {self.test_name} calls with keyword '{self.keyword}', "
            f"which only a higher tier documents ({self.location})"
        )


def _tier_of(node: ast.FunctionDef) -> str | None:
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        parts = []
        while isinstance(target, ast.Attribute):
            parts.append(target.attr)
            target = target.value
        if isinstance(target, ast.Name):
            parts.append(target.id)
        name = parts[0] if parts else ""
        if name in TIER_ORDER:
            return name
    return None


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _declaration_sentence(keyword: str, text: str) -> str | None:
    """Return the sentence that declares ``keyword`` as an argument, if any.

    A bare mention is not enough: "``'s' for seconds``" names a value, not a parameter. Only a
    type annotation (``strip: bool``) or an explicit "keyword argument/parameter/option X" counts.
    """
    for sentence in re.split(r"(?<=[.;])\s+|\n+", text or ""):
        annotated = re.search(rf"[`'\"]?\b{re.escape(keyword)}\b[`'\"]?\s*:\s*[A-Za-z_]", sentence)
        introduced = re.search(
            rf"(?:keyword argument|parameter|argument|option)\s+[`'\"]?{re.escape(keyword)}[`'\"]?",
            sentence,
            re.IGNORECASE,
        )
        if annotated or introduced:
            return sentence
    return None


def detect_tier_interface_leaks(
    test_source: str, tiers: dict[str, str], *, starter_text: str = ""
) -> list[TierLeak]:
    """Flag lower-tier tests that require a keyword argument only a higher tier declares.

    The tier rule is cumulative: a tier-1 test may only enforce what tier 1 says. A tier-1 test
    that calls ``naturaltime(delta, strip=True)`` while only tier 2 declares ``strip`` cannot be
    satisfied by a correct implementation of tier 1 — it produces a false negative for a reason
    the specification never stated. An LLM judge passed exactly this defect in GK-0019.

    Keyword arguments that already exist in the starter source are ignored: reusing an existing
    public parameter at a low tier is not an unstated requirement.
    """
    try:
        tree = ast.parse(test_source)
    except SyntaxError:
        return []

    leaks: list[TierLeak] = []
    seen: set[tuple[str, str]] = set()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test"):
            continue
        tier = _tier_of(node)
        if tier is None:
            continue
        cumulative = " ".join(
            tiers.get(name, "") for name, order in TIER_ORDER.items() if order <= TIER_ORDER[tier]
        )
        higher = " ".join(
            tiers.get(name, "") for name, order in TIER_ORDER.items() if order > TIER_ORDER[tier]
        )
        if not higher.strip():
            continue
        for call in (child for child in ast.walk(node) if isinstance(child, ast.Call)):
            name = _call_name(call)
            if name in PLUMBING_CALLS:
                continue
            root = call.func
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name) and root.id in _PLUMBING_ROOTS:
                continue
            for keyword in call.keywords:
                arg = keyword.arg
                if not arg or len(arg) < 2:
                    continue
                sentence = _declaration_sentence(arg, higher)
                if sentence is None:
                    continue
                # The declaration must belong to the function this test actually calls; otherwise
                # ``dt.timedelta(seconds=60)`` looks like it depends on a documented argument.
                if name and not re.search(rf"\b{re.escape(name)}\b", sentence):
                    continue
                if re.search(rf"\b{re.escape(arg)}\b", cumulative):
                    continue
                if starter_text and re.search(rf"\b{re.escape(arg)}\b", starter_text):
                    continue
                key = (node.name, arg)
                if key in seen:
                    continue
                seen.add(key)
                leaks.append(
                    TierLeak(
                        test_name=node.name,
                        tier=tier,
                        keyword=arg,
                        location=f"{node.name}:{call.lineno}",
                    )
                )
    return leaks
