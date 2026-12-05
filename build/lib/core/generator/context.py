"""Repository context assembly for prompts.

Context is deliberately targeted: a repository summary plus the source of a handful of
candidate files. Gatekeeper never sends a whole repository in a single prompt.
"""

from __future__ import annotations

from pathlib import Path

from core.models import RepoAnalysis
from core.repo.analyzer import is_test_file, repository_tree, source_excerpt

MAX_TARGET_FILE_CHARS = 18000


def repo_summary(analysis: RepoAnalysis, root: Path) -> str:
    lines = [
        f"Python files: {analysis.python_files}",
        f"Total lines of code: {analysis.total_loc}",
        f"Test files: {', '.join(analysis.test_files[:10]) or 'none'}",
        f"Package roots: {', '.join(analysis.package_roots) or '(repository root)'}",
        f"Dependency files: {', '.join(analysis.dependency_files) or 'none'}",
        f"Entry points: {', '.join(analysis.entry_points[:8]) or 'none'}",
        "",
        "Top-level module structure:",
    ]
    for module in analysis.modules[:20]:
        if is_test_file(module.path):
            continue
        classes = f" classes={module.classes}" if module.classes else ""
        functions = f" functions={module.functions[:12]}" if module.functions else ""
        lines.append(f"- {module.path} ({module.loc} LOC){classes}{functions}")
    tree = repository_tree(root, limit=80)
    if tree:
        lines += ["", "Repository files:", tree]
    return "\n".join(lines)


def candidate_files(analysis: RepoAnalysis, preferred: list[str] | None = None, limit: int = 6) -> list[str]:
    """Choose a small set of source files the task generator may target."""
    candidates: list[str] = []
    for path in preferred or []:
        if path in {m.path for m in analysis.modules} and not is_test_file(path):
            candidates.append(path)
    ranked = sorted(
        (m for m in analysis.modules if not is_test_file(m.path)),
        key=lambda m: (m.loc < 20, -len(m.functions), m.path),
    )
    for module in ranked:
        if module.path not in candidates and module.loc < 1200:
            candidates.append(module.path)
        if len(candidates) >= limit:
            break
    return candidates[:limit]


def file_block(root: Path, paths: list[str], budget: int = 60000) -> str:
    """Render up to ``budget`` characters of source for the given paths."""
    chunks: list[str] = []
    used = 0
    for rel in paths:
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if len(text) > MAX_TARGET_FILE_CHARS:
            text = text[:MAX_TARGET_FILE_CHARS] + "\n# ... truncated by Gatekeeper ...\n"
        block = f"### FILE: {rel}\n```python\n{text}\n```"
        if used + len(block) > budget:
            break
        chunks.append(block)
        used += len(block)
    return "\n\n".join(chunks)


def existing_tests_conventions(analysis: RepoAnalysis, root: Path) -> str:
    """Short description of how this repository writes tests (for the test generator)."""
    test_files = analysis.test_files[:3]
    if not test_files:
        return "This repository has no existing tests; use plain pytest style."
    excerpt = source_excerpt(root, test_files, max_chars=6000)
    return (
        "Existing test files (follow their style where sensible, but write a standalone "
        f"pytest module):\n\n{excerpt}"
    )


def import_hints(analysis: RepoAnalysis, root: Path) -> str:
    """Describe how the package(s) are imported once the workspace is on PYTHONPATH."""
    names: list[str] = []
    src = root / "src"
    if src.is_dir():
        for child in sorted(src.iterdir()):
            if child.is_dir() and (child / "__init__.py").exists():
                names.append(child.name)
    for root_name in analysis.package_roots:
        if root_name == "src":
            continue
        names.append(root_name)
    if not names:
        for child in sorted(root.iterdir()):
            if child.is_dir() and (child / "__init__.py").exists() and not child.name.startswith("."):
                names.append(child.name)
    if not names:
        return "The repository root is on PYTHONPATH; import modules directly (e.g. `from module import x`)."
    return "These packages are importable after the task is implemented: " + ", ".join(
        f"`import {name}`" for name in dict.fromkeys(names)
    )
