"""Filesystem-backed task store.

The filesystem is the source of truth: every task lives in an immutable bundle
directory and its JSON artifacts are validated on read.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from core.config import Settings
from core.models import AuditReport, GenerationMeta, TaskSpec

TASK_ID_RE = re.compile(r"^GK-(\d{4})$")


class StoreError(RuntimeError):
    pass


@dataclass
class TaskBundle:
    task: TaskSpec
    path: Path

    @property
    def task_id(self) -> str:
        return self.task.task_id

    @property
    def patch_path(self) -> Path:
        return self.path / "reference" / "solution.patch"

    @property
    def tests_path(self) -> Path:
        return self.path / "tests" / "test_gatekeeper.py"

    @property
    def metadata_path(self) -> Path:
        return self.path / "metadata.json"

    @property
    def audit_path(self) -> Path:
        return self.path / "audit.json"

    @property
    def logs_dir(self) -> Path:
        return self.path / "logs"


class TaskStore:
    """Task bundles for one owner.

    ``owner="demo"`` is the shared example store at the top of ``datasets/``; every other owner gets
    ``datasets/users/<owner>/{staging,accepted,rejected,evaluations,campaigns}``.
    """

    def __init__(self, settings: Settings, owner: str = "demo") -> None:
        self.settings = settings
        self.owner = (owner or "demo").strip() or "demo"
        if self.owner == "demo":
            self.root = Path(settings.datasets_dir)
        else:
            slug = re.sub(r"[^a-z0-9._-]+", "-", self.owner.lower()).strip("-") or "user"
            self.root = Path(settings.users_root) / slug

    # -- locations -----------------------------------------------------------
    @property
    def staging_dir(self) -> Path:
        return self.root / "staging"

    @property
    def accepted_dir(self) -> Path:
        return self.root / "accepted"

    @property
    def rejected_dir(self) -> Path:
        return self.root / "rejected"

    @property
    def evaluations_dir(self) -> Path:
        return self.root / "evaluations"

    @property
    def campaigns_dir(self) -> Path:
        return self.root / "campaigns"

    @property
    def exports_dir(self) -> Path:
        return self.root / "exports"

    def ensure_dirs(self) -> None:
        for path in (
            self.staging_dir,
            self.accepted_dir,
            self.rejected_dir,
            self.evaluations_dir,
            self.campaigns_dir,
            self.exports_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    # -- discovery -----------------------------------------------------------
    def all_bundles(self) -> list[TaskBundle]:
        bundles: list[TaskBundle] = []
        for base in (self.accepted_dir, self.rejected_dir, self.staging_dir):
            if not base.exists():
                continue
            for child in sorted(base.iterdir()):
                if child.is_dir() and TASK_ID_RE.match(child.name):
                    task_file = child / "task.json"
                    if not task_file.exists():
                        continue
                    try:
                        task = TaskSpec.model_validate_json(task_file.read_text())
                    except (ValidationError, json.JSONDecodeError):
                        continue
                    bundles.append(TaskBundle(task=task, path=child))
        return bundles

    def find_bundle(self, task_id: str) -> TaskBundle | None:
        self._validate_id(task_id)
        for base in (self.accepted_dir, self.rejected_dir, self.staging_dir):
            candidate = base / task_id
            task_file = candidate / "task.json"
            if task_file.exists():
                return TaskBundle(task=TaskSpec.model_validate_json(task_file.read_text()), path=candidate)
        return None

    def next_task_id(self) -> str:
        used: set[int] = set()
        for base in (self.accepted_dir, self.rejected_dir, self.staging_dir):
            if not base.exists():
                continue
            for child in base.iterdir():
                match = TASK_ID_RE.match(child.name)
                if match:
                    used.add(int(match.group(1)))
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        number = 1
        while True:
            candidate = f"GK-{number:04d}"
            occupied = any(
                (base / candidate).exists()
                for base in (self.staging_dir, self.accepted_dir, self.rejected_dir)
            )
            if occupied:
                number += 1
                continue
            # Reserve the id atomically so two concurrent generators cannot claim it.
            try:
                os.mkdir(self.staging_dir / candidate)
            except FileExistsError:
                number += 1
                continue
            return candidate

    def counts(self) -> dict[str, int]:
        def _count(path: Path) -> int:
            if not path.exists():
                return 0
            return sum(1 for c in path.iterdir() if c.is_dir() and TASK_ID_RE.match(c.name))

        return {
            "accepted": _count(self.accepted_dir),
            "rejected": _count(self.rejected_dir),
            "staging": _count(self.staging_dir),
        }

    # -- writes --------------------------------------------------------------
    def save_staged(self, task: TaskSpec, patch_text: str, tests_text: str, metadata: GenerationMeta) -> TaskBundle:
        path = self.staging_dir / task.task_id
        if path.exists():
            shutil.rmtree(path)
        (path / "reference").mkdir(parents=True)
        (path / "tests").mkdir(parents=True)
        (path / "logs").mkdir(parents=True)
        (path / "task.json").write_text(task.model_dump_json(indent=2))
        (path / "metadata.json").write_text(metadata.model_dump_json(indent=2))
        (path / "reference" / "solution.patch").write_text(patch_text)
        (path / "tests" / "test_gatekeeper.py").write_text(tests_text)
        return TaskBundle(task=task, path=path)

    def write_audit(self, bundle: TaskBundle, audit: AuditReport) -> Path:
        target = bundle.path / "audit.json"
        target.write_text(audit.model_dump_json(indent=2))
        return target

    def move_to_staging(self, bundle: TaskBundle) -> TaskBundle:
        """Move an already audited bundle back to staging so it can be re-audited."""
        staging = self.staging_dir / bundle.task_id
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        if staging.exists():
            shutil.rmtree(staging)
        shutil.move(str(bundle.path), str(staging))
        return TaskBundle(task=bundle.task, path=staging)

    def promote(self, bundle: TaskBundle, decision: str) -> TaskBundle:
        if decision not in {"accepted", "rejected"}:
            raise StoreError(f"invalid decision {decision!r}")
        destination_root = self.accepted_dir if decision == "accepted" else self.rejected_dir
        destination_root.mkdir(parents=True, exist_ok=True)
        destination = destination_root / bundle.task_id
        if destination.exists():
            shutil.rmtree(destination)
        if not bundle.audit_path.exists():
            raise StoreError("refusing to promote a bundle without audit.json evidence")
        shutil.move(str(bundle.path), str(destination))
        return TaskBundle(task=bundle.task, path=destination)

    # -- reads ---------------------------------------------------------------
    def read_audit(self, bundle: TaskBundle) -> AuditReport | None:
        if not bundle.audit_path.exists():
            return None
        try:
            return AuditReport.model_validate_json(bundle.audit_path.read_text())
        except ValidationError:
            return None

    def read_metadata(self, bundle: TaskBundle) -> GenerationMeta | None:
        if not bundle.metadata_path.exists():
            return None
        try:
            return GenerationMeta.model_validate_json(bundle.metadata_path.read_text())
        except ValidationError:
            return None

    @staticmethod
    def _validate_id(task_id: str) -> None:
        if not TASK_ID_RE.match(task_id or ""):
            raise StoreError(f"invalid task id {task_id!r}; expected GK-XXXX")
