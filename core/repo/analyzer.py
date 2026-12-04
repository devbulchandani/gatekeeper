"""AST-based repository analysis (no Tree-sitter, stdlib ``ast`` only).

The analysis is deliberately structural: it gives the task generator enough context to
propose a realistic task *without* dumping an entire repository into one prompt.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

from core.models import FunctionInfo, ModuleInfo, RepoAnalysis

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".tox",
    ".nox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "build",
    "dist",
    "node_modules",
    "site-packages",
    ".eggs",
    ".idea",
    ".vscode",
    "datasets",
}

DEPENDENCY_FILES = (
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "Pipfile",
    "poetry.lock",
    "environment.yml",
)


def iter_python_files(root: Path, limit: int = 800) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if any(part.startswith(".") for part in rel.parts):
            continue
        files.append(path)
        if len(files) >= limit:
            break
    return files


def is_test_file(rel: str) -> bool:
    name = Path(rel).name
    parts = Path(rel).parts
    return name.startswith("test_") or name.endswith("_test.py") or "tests" in parts or "test" in parts


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args: list[str] = []
    all_args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
    for arg in all_args:
        args.append(arg.arg)
    if node.args.vararg:
        args.append("*" + node.args.vararg.arg)
    if node.args.kwarg:
        args.append("**" + node.args.kwarg.arg)
    return args


def _docstring(node: ast.AST) -> str:
    doc = ast.get_docstring(node) or ""
    return doc.strip().splitlines()[0][:160] if doc.strip() else ""


def analyze_repository(root: Path) -> RepoAnalysis:
    analysis = RepoAnalysis(
        has_pyproject=(root / "pyproject.toml").exists(),
        has_requirements=(root / "requirements.txt").exists(),
        has_setup_py=(root / "setup.py").exists(),
    )
    analysis.dependency_files = [f for f in DEPENDENCY_FILES if (root / f).exists()]

    for path in iter_python_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:  # pragma: no cover - filesystem race
            analysis.analysis_errors.append(f"{rel}: {exc}")
            continue
        analysis.python_files += 1
        analysis.total_loc += source.count("\n") + 1
        if is_test_file(rel):
            analysis.test_files.append(rel)
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            analysis.analysis_errors.append(f"{rel}:{exc.lineno}: {exc.msg}")
            continue

        module = ModuleInfo(path=rel, loc=source.count("\n") + 1)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                module.functions.append(node.name)
                analysis.functions.append(
                    FunctionInfo(
                        module=rel,
                        name=node.name,
                        qualname=node.name,
                        lineno=node.lineno,
                        args=_signature(node),
                        docstring=_docstring(node),
                        is_async=isinstance(node, ast.AsyncFunctionDef),
                    )
                )
            elif isinstance(node, ast.ClassDef):
                module.classes.append(node.name)
                analysis.classes.append(f"{rel}::{node.name}")
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        module.functions.append(f"{node.name}.{sub.name}")
                        analysis.functions.append(
                            FunctionInfo(
                                module=rel,
                                name=sub.name,
                                qualname=f"{node.name}.{sub.name}",
                                lineno=sub.lineno,
                                args=_signature(sub),
                                docstring=_docstring(sub),
                                is_async=isinstance(sub, ast.AsyncFunctionDef),
                            )
                        )
        analysis.modules.append(module)

        if not is_test_file(rel):
            if Path(rel).name in {"__main__.py", "cli.py", "main.py", "app.py"}:
                analysis.entry_points.append(rel)
            if "__main__" in source and 'if __name__ == "__main__"' in source:
                if rel not in analysis.entry_points:
                    analysis.entry_points.append(rel)

    analysis.package_roots = detect_package_roots(root)
    _console_scripts(root, analysis)
    analysis.modules.sort(key=lambda m: (-m.loc, m.path))
    analysis.test_files.sort()
    return analysis


def detect_package_roots(root: Path) -> list[str]:
    """Directories that must be on PYTHONPATH for the repository to import from a copy."""
    roots: list[str] = []
    if (root / "src").is_dir():
        roots.append("src")
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name in SKIP_DIRS or child.name.startswith("."):
            continue
        if (child / "__init__.py").exists():
            roots.append(child.name)
    return roots


def _console_scripts(root: Path, analysis: RepoAnalysis) -> None:
    pyproject = root / "pyproject.toml"
    if not pyproject.exists():
        return
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8", errors="replace"))
    except tomllib.TOMLDecodeError:
        analysis.analysis_errors.append("pyproject.toml: invalid TOML")
        return
    scripts = (data.get("project", {}) or {}).get("scripts", {}) or {}
    for name, target in scripts.items():
        entry = f"{name} = {target}"
        if entry not in analysis.entry_points:
            analysis.entry_points.append(entry)


def pythonpath_for(root: Path, analysis: RepoAnalysis) -> list[str]:
    """Container paths that must be on ``PYTHONPATH`` when running from ``/workspace``."""
    roots = ["/workspace"] + [f"/workspace/{r}" for r in analysis.package_roots]
    return list(dict.fromkeys(roots))


def source_excerpt(root: Path, paths: list[str], max_chars: int = 24000) -> str:
    """Concatenate selected source files into a bounded prompt block."""
    chunks: list[str] = []
    used = 0
    for rel in paths:
        path = root / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        header = f"### {rel}\n```python\n"
        budget = max_chars - used - len(header) - 8
        if budget <= 0:
            break
        body = text[:budget]
        chunks.append(header + body + "\n```")
        used += len(header) + len(body) + 8
    return "\n\n".join(chunks)


def repository_tree(root: Path, limit: int = 120) -> str:
    lines: list[str] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if path.is_file():
            lines.append(rel.as_posix())
        if len(lines) >= limit:
            break
    return "\n".join(lines)


def propose_target_files(analysis: RepoAnalysis, limit: int = 8) -> list[str]:
    """Rank non-test modules that contain real code and are plausible task targets."""
    scored: list[tuple[int, str]] = []
    for module in analysis.modules:
        if is_test_file(module.path) or module.path in {"setup.py", "conftest.py"}:
            continue
        score = len(module.classes) * 3 + len(module.functions)
        if module.loc < 8:
            score -= 5
        scored.append((score, module.path))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [path for score, path in scored[:limit] if score > 0]
