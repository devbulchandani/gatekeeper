"""Helpers for inspecting and installing the generated pytest module.

The tier markers are registered through a tiny pytest plugin injected via the
``PYTEST_PLUGINS`` environment variable, so neither the repository's own configuration
nor its conftest files are modified.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

TIER_MARKERS = ("tier1", "tier2", "tier3")
TEST_FILE_REL = "tests/test_gatekeeper.py"
TIER_PLUGIN_NAME = "gk_tier_plugin"

FORBIDDEN_IMPORTS = {
    "socket",
    "requests",
    "httpx",
    "aiohttp",
    "http.client",
    "urllib.request",
    "subprocess",
}

TIER_PLUGIN_SOURCE = '''"""Gatekeeper tier-marker registration plugin (injected, not part of the repo)."""


def pytest_configure(config):
    for tier in ("tier1", "tier2", "tier3"):
        config.addinivalue_line("markers", f"{tier}: Gatekeeper specificity tier {tier}")
'''


@dataclass
class TestInfo:
    name: str
    lineno: int
    tier: str = ""
    markers: list[str] = field(default_factory=list)


@dataclass
class TestModuleInfo:
    tests: list[TestInfo] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    syntax_error: str = ""

    def tier_counts(self) -> dict[str, int]:
        counts = {tier: 0 for tier in TIER_MARKERS}
        for test in self.tests:
            if test.tier in counts:
                counts[test.tier] += 1
        return counts

    def tier_of(self) -> dict[str, str]:
        return {test.name: test.tier for test in self.tests if test.tier}


def _decorator_markers(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[list[str], str]:
    markers: list[str] = []
    tier = ""
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if not isinstance(target, ast.Attribute):
            continue
        markers.append(target.attr)
        if target.attr in TIER_MARKERS:
            tier = target.attr
    return markers, tier


def parse_test_module(source: str) -> TestModuleInfo:
    info = TestModuleInfo()
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        info.syntax_error = f"{exc.msg} (line {exc.lineno})"
        return info
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            info.imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            info.imports.append(node.module)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            markers, tier = _decorator_markers(node)
            info.tests.append(TestInfo(name=node.name, lineno=node.lineno, tier=tier, markers=markers))
    return info


def validate_test_module(source: str) -> list[str]:
    """Deterministic structural checks applied before any LLM judge sees the module."""
    problems: list[str] = []
    info = parse_test_module(source)
    if info.syntax_error:
        return [f"test module does not parse: {info.syntax_error}"]
    if len(info.tests) < 3:
        problems.append(f"expected at least 3 tests, found {len(info.tests)}")
    for tier, count in info.tier_counts().items():
        if count == 0:
            problems.append(f"no test carries the @pytest.mark.{tier} marker")
    for test in info.tests:
        if not test.tier:
            problems.append(f"test {test.name} has no tier marker")
        elif sum(1 for marker in test.markers if marker in TIER_MARKERS) > 1:
            problems.append(f"test {test.name} carries more than one tier marker")
    for module in info.imports:
        base = module.split(".")[0] if module else ""
        if module in FORBIDDEN_IMPORTS or base in {m.split(".")[0] for m in FORBIDDEN_IMPORTS}:
            if module == "shutil":
                continue
            problems.append(f"test module imports forbidden module: {module}")
    if "solution.patch" in source or "reference/" in source:
        problems.append("test module references reference artifacts")
    return problems


def install_test_file(workspace: Path, source: str, dest_rel: str = TEST_FILE_REL) -> Path:
    target = Path(workspace) / dest_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source if source.endswith("\n") else source + "\n")
    return target


def install_tier_plugin(workspace: Path) -> str:
    (Path(workspace) / f"{TIER_PLUGIN_NAME}.py").write_text(TIER_PLUGIN_SOURCE)
    return TIER_PLUGIN_NAME


def marker_expression(tier: str) -> str:
    """Cumulative marker filter for an evaluation tier."""
    order = {"tier1": 1, "tier2": 2, "tier3": 3}
    if tier not in order:
        raise ValueError(f"unknown tier {tier!r}")
    return " or ".join(marker for marker in TIER_MARKERS if order[marker] <= order[tier])
