"""Gatekeeper FastAPI backend.

Read-only over the filesystem artifacts, plus three long-running POST operations that
invoke the same pipeline functions the CLI uses. No endpoint accepts filesystem paths:
task ids are validated against ``GK-XXXX`` and every file read is constrained to a task
bundle's known layout.

Note: the POST endpoints run synchronously (single-user local tool). A generation or
audit call can take minutes; the HTTP request returns when the pipeline finishes.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.auditor.orchestrator import AuditError, audit_task
from core.auth import Account, AuthError, AuthStore
from core.config import Settings, get_settings
from core.evaluator.runner import evaluate_task
from core.generator.pipeline import PipelineError, generate_task
from core.store import StoreError, TaskBundle, TaskStore

app = FastAPI(title="Gatekeeper API", version="0.1.0", description="Self-validating coding task factory")
@app.middleware("http")
async def no_store_html(request, call_next):
    """HTML must never be cached: a stale index.html points at a deleted JS bundle and blanks the UI."""
    response = await call_next(request)
    content_type = response.headers.get("content-type", "")
    if content_type.startswith("text/html"):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GATE_NAMES = ("gate1_reference", "gate2_mutation", "gate3_saboteur", "gate4_alignment")
bearer = HTTPBearer(auto_error=False)
LOG_SUFFIXES = {".log", ".json", ".md", ".txt"}


# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------
def settings_dep() -> Settings:
    return get_settings()


def auth_store_dep(settings: Settings = Depends(settings_dep)) -> AuthStore:
    settings.ensure_dirs()
    return AuthStore(settings)


def current_account(
    settings: Settings = Depends(settings_dep),
    auth: AuthStore = Depends(auth_store_dep),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> Account:
    """Resolve the bearer key to an account; anonymous access only if explicitly allowed."""
    token = credentials.credentials if credentials else None
    if token:
        # A presented-but-invalid key is always rejected, even on an anonymous demo instance:
        # silently downgrading it to the guest account would make revocation look broken.
        account = auth.authenticate(token)
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid or revoked API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return account
    if settings.allow_anonymous:
        return Account(
            id="anonymous",
            email="anonymous@local",
            name="Guest",
            owner="demo",
            key_hash="",
            key_prefix="",
            created_at="",
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="missing or invalid API key",
        headers={"WWW-Authenticate": "Bearer"},
    )


def store_dep(
    settings: Settings = Depends(settings_dep), account: Account = Depends(current_account)
) -> TaskStore:
    settings.ensure_dirs()
    store = TaskStore(settings, account.owner)
    store.ensure_dirs()
    return store


def _bundle_or_404(store: TaskStore, task_id: str) -> TaskBundle:
    try:
        bundle = store.find_bundle(task_id)
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if bundle is None:
        raise HTTPException(status_code=404, detail=f"task {task_id} not found")
    return bundle


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class TaskSummary(BaseModel):
    task_id: str
    title: str
    category: str
    difficulty: str
    status: Literal["staging", "accepted", "rejected"]
    repository: dict[str, Any]
    created_at: str
    generator_mode: str
    gates: dict[str, str] = Field(default_factory=dict)
    mutation_score: float | None = None
    rejection_reasons: list[str] = Field(default_factory=list)
    target_files: list[str] = Field(default_factory=list)


class Overview(BaseModel):
    counts: dict[str, int]
    tasks: list[TaskSummary]


class GenerateRequest(BaseModel):
    repo: str = Field(min_length=3)
    seed: int | None = None
    mode: Literal["llm", "fixture"] = "llm"


class EvaluateRequest(BaseModel):
    models: list[str] = Field(min_length=1)
    tiers: list[str] = Field(default_factory=lambda: ["tier1", "tier2", "tier3"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _status_of(store: TaskStore, bundle: TaskBundle, settings: Settings) -> str:
    parent = bundle.path.parent
    if parent == settings.accepted_dir:
        return "accepted"
    if parent == settings.rejected_dir:
        return "rejected"
    return "staging"


def _summarise(store: TaskStore, bundle: TaskBundle, settings: Settings) -> TaskSummary:
    audit = store.read_audit(bundle)
    gates = {name: (audit.gates.model_dump().get(name, {}).get("status", "not_run") if audit else "not_run") for name in GATE_NAMES}
    return TaskSummary(
        task_id=bundle.task.task_id,
        title=bundle.task.title,
        category=bundle.task.category,
        difficulty=bundle.task.difficulty,
        status=_status_of(store, bundle, settings),
        repository={
            "url": bundle.task.repository.url,
            "commit": bundle.task.repository.commit,
            "test_cmd": bundle.task.repository.test_cmd,
        },
        created_at=bundle.task.created_at,
        generator_mode=bundle.task.generator_mode,
        gates=gates,
        mutation_score=(
            audit.gates.gate2_mutation.mutation_score
            if audit and audit.gates.gate2_mutation.status in {"passed", "failed"}
            else None
        ),
        rejection_reasons=(audit.rejection_reasons if audit else []),
        target_files=bundle.task.target_files,
    )


def _read_file(path: Path, max_bytes: int = 400_000) -> str:
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"artifact not found: {path.name}")
    if path.stat().st_size > max_bytes:
        return path.read_text(errors="replace")[:max_bytes] + "\n... truncated ...\n"
    return path.read_text(errors="replace")


# ---------------------------------------------------------------------------
# Read endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "gatekeeper"}


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    name: str = Field(default="", max_length=80)


@app.post("/api/auth/register", status_code=201)
def register(request: RegisterRequest, auth: AuthStore = Depends(auth_store_dep)) -> dict[str, Any]:
    try:
        account, key = auth.register(request.email, request.name)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"account": account.public(), "api_key": key}


@app.get("/api/auth/me")
def me(account: Account = Depends(current_account), store: TaskStore = Depends(store_dep)) -> dict[str, Any]:
    counts = store.counts()
    return {"account": account.public(), "counts": counts, "owner": store.owner}


@app.post("/api/auth/rotate")
def rotate_key(
    account: Account = Depends(current_account), auth: AuthStore = Depends(auth_store_dep)
) -> dict[str, str]:
    try:
        key = auth.rotate(account)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"api_key": key}


@app.get("/api/admin/accounts")
def admin_accounts(
    account: Account = Depends(current_account), auth: AuthStore = Depends(auth_store_dep)
) -> list[dict[str, Any]]:
    if not account.is_admin:
        raise HTTPException(status_code=403, detail="operator key required")
    return [entry.public() for entry in auth.list_accounts()]


@app.get("/api/overview", response_model=Overview)
def overview(store: TaskStore = Depends(store_dep), settings: Settings = Depends(settings_dep)) -> Overview:
    tasks = [_summarise(store, bundle, settings) for bundle in store.all_bundles()]
    tasks.sort(key=lambda t: t.created_at, reverse=True)
    return Overview(counts=store.counts(), tasks=tasks)


@app.get("/api/tasks", response_model=list[TaskSummary])
def list_tasks(store: TaskStore = Depends(store_dep), settings: Settings = Depends(settings_dep)) -> list[TaskSummary]:
    return [_summarise(store, bundle, settings) for bundle in store.all_bundles()]


@app.get("/api/tasks/{task_id}")
def get_task(
    task_id: str, store: TaskStore = Depends(store_dep), settings: Settings = Depends(settings_dep)
) -> dict[str, Any]:
    bundle = _bundle_or_404(store, task_id)
    metadata = store.read_metadata(bundle)
    audit = store.read_audit(bundle)
    return {
        "task": json.loads(bundle.task.model_dump_json()),
        "metadata": json.loads(metadata.model_dump_json()) if metadata else None,
        "audit": json.loads(audit.model_dump_json()) if audit else None,
        "status": _status_of(store, bundle, settings),
        "has_patch": bundle.patch_path.exists(),
        "has_tests": bundle.tests_path.exists(),
    }


@app.get("/api/campaigns")
def list_campaigns(store: TaskStore = Depends(store_dep), settings: Settings = Depends(settings_dep)) -> list[dict[str, Any]]:
    from core.campaign import load_campaigns

    reports = load_campaigns(settings, owner=store.owner)
    reports.sort(key=lambda report: report.started_at, reverse=True)
    return [json.loads(report.model_dump_json()) for report in reports]


@app.get("/api/tasks/{task_id}/audit")
def get_audit(task_id: str, store: TaskStore = Depends(store_dep)) -> dict[str, Any]:
    bundle = _bundle_or_404(store, task_id)
    audit = store.read_audit(bundle)
    if audit is None:
        raise HTTPException(status_code=404, detail=f"no audit recorded for {task_id}")
    return json.loads(audit.model_dump_json())


@app.get("/api/tasks/{task_id}/tests", response_class=PlainTextResponse)
def get_tests(task_id: str, store: TaskStore = Depends(store_dep)) -> str:
    bundle = _bundle_or_404(store, task_id)
    return _read_file(bundle.tests_path)


@app.get("/api/tasks/{task_id}/patch", response_class=PlainTextResponse)
def get_patch(task_id: str, store: TaskStore = Depends(store_dep)) -> str:
    bundle = _bundle_or_404(store, task_id)
    return _read_file(bundle.patch_path)


@app.get("/api/tasks/{task_id}/logs")
def list_logs(task_id: str, store: TaskStore = Depends(store_dep)) -> list[dict[str, Any]]:
    bundle = _bundle_or_404(store, task_id)
    if not bundle.logs_dir.exists():
        return []
    entries: list[dict[str, Any]] = []
    for path in sorted(bundle.logs_dir.rglob("*")):
        if path.is_file() and path.suffix in LOG_SUFFIXES:
            entries.append(
                {
                    "name": path.relative_to(bundle.logs_dir).as_posix(),
                    "size": path.stat().st_size,
                }
            )
    return entries


@app.get("/api/tasks/{task_id}/logs/{name:path}", response_class=PlainTextResponse)
def get_log(task_id: str, name: str, store: TaskStore = Depends(store_dep)) -> str:
    bundle = _bundle_or_404(store, task_id)
    candidate = (bundle.logs_dir / name).resolve()
    logs_root = bundle.logs_dir.resolve()
    if logs_root not in candidate.parents:
        raise HTTPException(status_code=400, detail="log path escapes the task bundle")
    if candidate.suffix not in LOG_SUFFIXES:
        raise HTTPException(status_code=400, detail="unsupported log type")
    return _read_file(candidate)


@app.get("/api/evaluations/aggregate")
def get_aggregate_evaluation(
    protocol: str = "single_shot",
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    from core.evaluator.aggregate import aggregate_evaluations

    if protocol not in {"single_shot", "agent"}:
        raise HTTPException(status_code=400, detail="protocol must be single_shot or agent")
    curve = aggregate_evaluations(settings, protocol, owner=store.owner)
    return json.loads(curve.model_dump_json())


@app.get("/api/evaluations/{task_id}")
def get_evaluation(
    task_id: str,
    protocol: str = "single_shot",
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    if protocol not in {"single_shot", "agent"}:
        raise HTTPException(status_code=400, detail="protocol must be single_shot or agent")
    bundle = _bundle_or_404(store, task_id)
    name = f"{bundle.task.task_id}.json" if protocol == "single_shot" else f"{bundle.task.task_id}.agent.json"
    report = store.evaluations_dir / name
    if not report.exists():
        raise HTTPException(status_code=404, detail=f"no {protocol} evaluation for {task_id}")
    diagnostics = store.evaluations_dir / bundle.task.task_id / protocol / "diagnostics.json"
    payload: dict[str, Any] = {"evaluation": json.loads(report.read_text()), "protocol": protocol}
    payload["diagnostics"] = json.loads(diagnostics.read_text()) if diagnostics.exists() else None
    available = sorted(
        path.name.split(".")[1] if path.name.count(".") >= 2 else "single_shot"
        for path in store.evaluations_dir.glob(f"{bundle.task.task_id}*.json")
    )
    payload["available_protocols"] = available
    return payload


# ---------------------------------------------------------------------------
# Pipeline endpoints
# ---------------------------------------------------------------------------
@app.post("/api/tasks/generate")
def post_generate(
    request: GenerateRequest,
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    try:
        generated = generate_task(
            settings, request.repo, seed=request.seed, mode=request.mode, owner=store.owner
        )
    except PipelineError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
    return {
        "task_id": generated.task.task_id,
        "task": json.loads(generated.task.model_dump_json()),
        "path": str(generated.path),
    }


@app.post("/api/tasks/{task_id}/audit")
def post_audit(
    task_id: str, settings: Settings = Depends(settings_dep), store: TaskStore = Depends(store_dep)
) -> dict[str, Any]:
    try:
        report = audit_task(settings, task_id, owner=store.owner)
    except (AuditError, StoreError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
    return json.loads(report.model_dump_json())


@app.post("/api/tasks/{task_id}/evaluate")
def post_evaluate(
    task_id: str,
    request: EvaluateRequest,
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    try:
        report = evaluate_task(
            settings, task_id, models=request.models, tiers=request.tiers, owner=store.owner
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
    return json.loads(report.model_dump_json())


# ---------------------------------------------------------------------------
# Static frontend (built assets), mounted last so /api wins
# ---------------------------------------------------------------------------
_FRONTEND_DIST = Path(
    os.environ.get("GATEKEEPER_WEB_DIST")
    or Path(__file__).resolve().parent.parent / "frontend" / "dist"
)
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
