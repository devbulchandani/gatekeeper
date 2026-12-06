"""Gatekeeper FastAPI backend.

Read-only over the filesystem artifacts, plus three long-running POST operations that
invoke the same pipeline functions the CLI uses. No endpoint accepts filesystem paths:
task ids are validated against ``GK-XXXX`` and every file read is constrained to a task
bundle's known layout.

The POST endpoints submit work to the bounded single-worker registry in ``core/jobs.py`` and
answer ``202 {job_id}``; the dashboard polls ``GET /api/jobs/{job_id}`` for status, progress
lines and the real error. ``?sync=true`` keeps the original blocking behaviour for tests and
command-line callers.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Literal

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.auditor.orchestrator import AuditError, audit_task
from core.auth import (
    COOKIE_NAME,
    SESSION_TTL_DAYS,
    Account,
    AuthError,
    AuthStore,
)
from core.config import Settings, get_settings
from core.evaluator.runner import evaluate_task
from core.generator.pipeline import PipelineError, generate_task
from core.jobs import Job, JobNotFound, JobRegistryFull
from core.jobs import registry as job_registry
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
    request: Request,
    settings: Settings = Depends(settings_dep),
    auth: AuthStore = Depends(auth_store_dep),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session_cookie: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> Account:
    """Resolve credentials: explicit bearer key, then session cookie, then opt-in anonymous guest."""
    token = credentials.credentials if credentials else None
    if token:
        # A presented-but-invalid key is always rejected, even on an anonymous demo instance:
        # silently downgrading it to the guest account would make revocation look broken.
        account = auth.authenticate_key(token)
        if account is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid or revoked API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        request.state.auth_method = "api_key"
        return account
    if session_cookie:
        account = auth.resolve_session(session_cookie)
        if account is not None:
            request.state.auth_method = "session"
            return account
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="session expired — sign in again",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if settings.allow_anonymous:
        request.state.auth_method = "anonymous"
        return Account(
            id="anonymous",
            email="anonymous@local",
            name="Guest",
            owner="demo",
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
    protocol: Literal["single_shot", "agent"] = "single_shot"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _status_of(store: TaskStore, bundle: TaskBundle) -> str:
    # Compare against the *owner's* store, not the shared datasets root: a user's accepted bundle
    # lives under datasets/users/<owner>/accepted and must not be reported as staging.
    if bundle.path.parent == store.accepted_dir:
        return "accepted"
    if bundle.path.parent == store.rejected_dir:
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
        status=_status_of(store, bundle),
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


class SignupRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)
    name: str = Field(default="", max_length=80)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class PasswordRequest(BaseModel):
    new_password: str = Field(min_length=1, max_length=200)
    current_password: str | None = None


class ApiKeyRequest(BaseModel):
    label: str = Field(default="cli", max_length=40)


class LoginLimiter:
    """Bounded in-process throttle for password attempts (per IP + email)."""

    WINDOW_SECONDS = 900
    MAX_FAILURES = 10

    def __init__(self) -> None:
        self.failures: dict[str, list[float]] = {}

    def _key(self, request: Request, email: str) -> str:
        host = request.client.host if request.client else "unknown"
        return f"{host}|{email.strip().lower()}"

    def check(self, request: Request, email: str) -> None:
        import time

        key = self._key(request, email)
        cutoff = time.monotonic() - self.WINDOW_SECONDS
        recent = [stamp for stamp in self.failures.get(key, []) if stamp > cutoff]
        self.failures[key] = recent
        if len(recent) >= self.MAX_FAILURES:
            raise HTTPException(
                status_code=429,
                detail="too many failed sign-in attempts — try again later",
                headers={"Retry-After": str(self.WINDOW_SECONDS)},
            )

    def record_failure(self, request: Request, email: str) -> None:
        import time

        self.failures.setdefault(self._key(request, email), []).append(time.monotonic())

    def reset(self, request: Request, email: str) -> None:
        self.failures.pop(self._key(request, email), None)


login_limiter = LoginLimiter()


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@app.post("/api/auth/signup", status_code=201)
@app.post("/api/auth/register", status_code=201, include_in_schema=False)
def signup(
    request: SignupRequest,
    response: Response,
    settings: Settings = Depends(settings_dep),
    auth: AuthStore = Depends(auth_store_dep),
) -> dict[str, Any]:
    try:
        account = auth.register(request.email, request.password, request.name)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    token = auth.create_session(account)
    _set_session_cookie(response, token, settings)
    return {"account": account.public()}


@app.post("/api/auth/login")
def login(
    request: LoginRequest,
    response: Response,
    http_request: Request,
    settings: Settings = Depends(settings_dep),
    auth: AuthStore = Depends(auth_store_dep),
) -> dict[str, Any]:
    login_limiter.check(http_request, request.email)
    try:
        account = auth.check_password(request.email, request.password)
    except AuthError as exc:
        login_limiter.record_failure(http_request, request.email)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    login_limiter.reset(http_request, request.email)
    token = auth.create_session(account)
    _set_session_cookie(response, token, settings)
    return {"account": account.public()}


@app.post("/api/auth/logout")
def logout(
    response: Response,
    auth: AuthStore = Depends(auth_store_dep),
    session_cookie: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict[str, bool]:
    auth.delete_session(session_cookie)
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/api/auth/me")
def me(
    request: Request,
    account: Account = Depends(current_account),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    method = getattr(request.state, "auth_method", "unknown")
    return {"account": account.public(), "counts": store.counts(), "owner": store.owner, "method": method}


@app.post("/api/auth/password")
def change_password(
    request: PasswordRequest,
    account: Account = Depends(current_account),
    auth: AuthStore = Depends(auth_store_dep),
    session_cookie: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> dict[str, bool]:
    if account.is_admin:
        raise HTTPException(status_code=400, detail="the operator account is configured by environment")
    try:
        auth.set_password(account.id, request.new_password, request.current_password)
    except AuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    auth.delete_account_sessions(account.id, keep_token=session_cookie)
    return {"ok": True}


@app.get("/api/auth/keys")
def list_keys(account: Account = Depends(current_account), auth: AuthStore = Depends(auth_store_dep)) -> list[dict[str, Any]]:
    if account.is_admin:
        return []
    fresh = auth.get(account.id)
    return [record.public() for record in (fresh.keys if fresh else [])]


@app.post("/api/auth/keys", status_code=201)
def create_key(
    request: ApiKeyRequest,
    account: Account = Depends(current_account),
    auth: AuthStore = Depends(auth_store_dep),
) -> dict[str, Any]:
    if account.is_admin:
        raise HTTPException(status_code=400, detail="the operator key comes from the environment")
    record, key = auth.create_api_key(account.id, request.label)
    return {"api_key": key, "record": record.public()}


@app.delete("/api/auth/keys/{key_id}")
def delete_key(
    key_id: str, account: Account = Depends(current_account), auth: AuthStore = Depends(auth_store_dep)
) -> dict[str, bool]:
    if account.is_admin:
        raise HTTPException(status_code=400, detail="the operator key comes from the environment")
    auth.revoke_api_key(account.id, key_id)
    return {"ok": True}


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
        "status": _status_of(store, bundle),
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
def _submit(kind: str, owner: str, work: "Callable[[Job], Any]") -> dict[str, Any]:
    try:
        job = job_registry.submit(work, kind=kind, owner=owner)
    except JobRegistryFull as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return {"job_id": job.id, "kind": kind, "status": job.status}


def _accepted(response: Response, payload: dict[str, Any]) -> dict[str, Any]:
    response.status_code = status.HTTP_202_ACCEPTED
    return payload


@app.get("/api/jobs")
def list_jobs(account: Account = Depends(current_account)) -> list[dict[str, Any]]:
    """Recent jobs for the current owner, newest first (the dashboard reconnects after a reload)."""
    return job_registry.list(owner=account.owner)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, account: Account = Depends(current_account)) -> dict[str, Any]:
    try:
        return job_registry.get(job_id, owner=account.owner)
    except JobNotFound as exc:
        # Same answer for "never existed" and "belongs to someone else": do not disclose existence.
        raise HTTPException(status_code=404, detail=f"job {job_id} not found") from exc


@app.post("/api/tasks/generate")
def post_generate(
    request: GenerateRequest,
    response: Response,
    sync: bool = False,
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    if sync:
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

    def work(job: Job) -> dict[str, Any]:
        job.log(f"repository: {request.repo}")
        job.log(f"seed: {request.seed if request.seed is not None else settings.seed}")
        job.set_stage("generating", "generating task, reference patch and clean-room tests")
        generated = generate_task(
            settings, request.repo, seed=request.seed, mode=request.mode, owner=store.owner
        )
        job.set_stage("staged", f"bundle {generated.task.task_id} written to staging")
        return {
            "task_id": generated.task.task_id,
            "task": json.loads(generated.task.model_dump_json()),
            "path": str(generated.path),
        }

    return _accepted(response, _submit("generate", store.owner, work))


@app.post("/api/tasks/{task_id}/audit")
def post_audit(
    task_id: str,
    response: Response,
    sync: bool = False,
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    if sync:
        try:
            report = audit_task(settings, task_id, owner=store.owner)
        except (AuditError, StoreError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
        return json.loads(report.model_dump_json())

    def work(job: Job) -> dict[str, Any]:
        job.set_stage("auditing", f"running the four gates for {task_id}")
        report = audit_task(settings, task_id, owner=store.owner)
        job.set_stage("decided", f"{task_id} was {report.decision}")
        payload = json.loads(report.model_dump_json())
        payload["task_id"] = report.task_id
        return payload

    return _accepted(response, _submit("audit", store.owner, work))


@app.post("/api/tasks/{task_id}/evaluate")
def post_evaluate(
    task_id: str,
    request: EvaluateRequest,
    response: Response,
    sync: bool = False,
    settings: Settings = Depends(settings_dep),
    store: TaskStore = Depends(store_dep),
) -> dict[str, Any]:
    if sync:
        try:
            report = evaluate_task(
                settings,
                task_id,
                models=request.models,
                tiers=request.tiers,
                protocol=request.protocol,
                owner=store.owner,
            )
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
        return json.loads(report.model_dump_json())

    def work(job: Job) -> dict[str, Any]:
        job.log(f"models: {', '.join(request.models)}")
        job.log(f"protocol: {request.protocol}; tiers: {', '.join(request.tiers)}")
        job.set_stage("evaluating", f"running {len(request.models)} model(s) across the tiers")
        report = evaluate_task(
            settings,
            task_id,
            models=request.models,
            tiers=request.tiers,
            protocol=request.protocol,
            owner=store.owner,
        )
        job.set_stage("evaluated", f"report written for {task_id}")
        payload = json.loads(report.model_dump_json())
        payload["task_id"] = report.task_id
        return payload

    return _accepted(response, _submit("evaluate", store.owner, work))


# ---------------------------------------------------------------------------
# Static frontend (built assets), mounted last so /api wins
# ---------------------------------------------------------------------------
_FRONTEND_DIST = Path(
    os.environ.get("GATEKEEPER_WEB_DIST")
    or Path(__file__).resolve().parent.parent / "frontend" / "dist"
)
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
