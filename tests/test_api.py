"""API tests against an isolated, seeded datasets directory (no network, no pipeline runs)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import _status_of, app, auth_store_dep, settings_dep, store_dep
from core.auth import AuthStore
from core.campaign import CampaignReport
from core.config import Settings
from core.jobs import registry as job_registry
from core.models import (
    AuditReport,
    EvaluationReport,
    Gate1Result,
    Gate2Result,
    Gate3Result,
    Gate4Result,
    Gates,
    ModelEvaluation,
    RepositoryRef,
    Specifications,
    TaskSpec,
    utcnow,
)
from core.store import TaskBundle, TaskStore


def _settings(tmp_path, *, allow_anonymous: bool = True) -> Settings:
    base = Settings.from_env()
    return Settings(
        **{
            **base.__dict__,
            "datasets_dir": tmp_path / "datasets",
            "work_dir": tmp_path / "work",
            "cache_dir": tmp_path / "cache",
            "users_root": tmp_path / "datasets" / "users",
            "auth_file": tmp_path / "var" / "auth.json",
            "admin_key": "test-admin-key",
            "allow_anonymous": allow_anonymous,
            "gemini_api_key": "",
            "openrouter_api_key": "",
        }
    )


def _seed_task(settings: Settings, task_id: str = "GK-0001") -> None:
    bundle = settings.accepted_dir / task_id
    (bundle / "tests").mkdir(parents=True)
    (bundle / "reference").mkdir(parents=True)
    task = TaskSpec(
        task_id=task_id,
        seed=42,
        title="Add a custom conjunction option to natural_list",
        category="feature",
        difficulty="easy",
        repository=RepositoryRef(url="https://github.com/python-humanize/humanize", commit="8faaddc54607"),
        specifications=Specifications(tier1="a", tier2="bb", tier3="ccc"),
        target_files=["src/humanize/lists.py"],
    )
    (bundle / "task.json").write_text(task.model_dump_json(indent=2))
    audit = AuditReport(
        task_id=task_id,
        decision="accepted",
        gates=Gates(
            gate1_reference=Gate1Result(status="passed"),
            gate2_mutation=Gate2Result(status="passed", mutation_score=100.0, valid_mutants=2, killed_mutants=2),
            gate3_saboteur=Gate3Result(status="passed"),
            gate4_alignment=Gate4Result(status="passed"),
        ),
    )
    (bundle / "audit.json").write_text(audit.model_dump_json(indent=2))
    (bundle / "tests" / "test_gatekeeper.py").write_text("def test_x():\n    assert True\n")
    (bundle / "reference" / "solution.patch").write_text("diff --git a/x b/x\n")


@pytest.fixture()
def client(tmp_path):
    settings = _settings(tmp_path, allow_anonymous=True)
    settings.ensure_dirs()
    _seed_task(settings)
    campaigns = settings.datasets_dir / "campaigns"
    campaigns.mkdir(parents=True, exist_ok=True)
    report = CampaignReport(
        campaign_id="20260101T000000Z-demo",
        repository="https://github.com/python-humanize/humanize",
        started_at="2026-01-01T00:00:00+00:00",
        attempts_requested=1,
        target_accepted=1,
        accepted=1,
        attempts=[],
        stopped_reason="reached target of 1 accepted task(s)",
    )
    (campaigns / f"{report.campaign_id}.json").write_text(report.model_dump_json(indent=2))

    auth = AuthStore(settings)
    app.dependency_overrides[settings_dep] = lambda: settings
    app.dependency_overrides[auth_store_dep] = lambda: auth
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def strict_client(tmp_path):
    """No anonymous access: every request must present a key."""
    settings = _settings(tmp_path, allow_anonymous=False)
    settings.ensure_dirs()
    auth = AuthStore(settings)
    app.dependency_overrides[settings_dep] = lambda: settings
    app.dependency_overrides[auth_store_dep] = lambda: auth
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health(client) -> None:
    assert client.get("/api/health").json()["status"] == "ok"


def test_overview_counts_and_summary(client) -> None:
    payload = client.get("/api/overview").json()
    assert payload["counts"]["accepted"] == 1
    [task] = payload["tasks"]
    assert task["task_id"] == "GK-0001"
    assert task["status"] == "accepted"
    assert task["mutation_score"] == 100.0
    assert task["gates"]["gate2_mutation"] == "passed"


def test_task_detail_includes_audit(client) -> None:
    payload = client.get("/api/tasks/GK-0001").json()
    assert payload["task"]["task_id"] == "GK-0001"
    assert payload["audit"]["decision"] == "accepted"
    assert payload["status"] == "accepted"
    assert payload["has_tests"] is True


def test_unknown_task_is_404(client) -> None:
    assert client.get("/api/tasks/GK-9999").status_code == 404


def test_invalid_task_id_is_400(client) -> None:
    assert client.get("/api/tasks/not-a-task").status_code == 400


def test_audit_endpoint(client) -> None:
    payload = client.get("/api/tasks/GK-0001/audit").json()
    assert payload["decision"] == "accepted"
    assert payload["gates"]["gate1_reference"]["status"] == "passed"


def test_tests_and_patch_are_text(client) -> None:
    tests = client.get("/api/tasks/GK-0001/tests")
    assert tests.status_code == 200
    assert "assert True" in tests.text
    patch = client.get("/api/tasks/GK-0001/patch")
    assert patch.status_code == 200
    assert patch.text.startswith("diff --git")


def test_log_index_and_traversal_is_blocked(client) -> None:
    assert client.get("/api/tasks/GK-0001/logs").json() == []
    traversal = client.get("/api/tasks/GK-0001/logs/../../task.json")
    assert traversal.status_code == 400


def test_evaluation_missing_and_bad_protocol(client) -> None:
    assert client.get("/api/evaluations/GK-0001").status_code == 404
    assert client.get("/api/evaluations/GK-0001?protocol=bogus").status_code == 400


def test_aggregate_endpoint_without_evaluations(client) -> None:
    payload = client.get("/api/evaluations/aggregate").json()
    assert payload["task_count"] == 0
    assert payload["models"] == []
    assert client.get("/api/evaluations/aggregate?protocol=bogus").status_code == 400


def test_campaigns_endpoint(client) -> None:
    payload = client.get("/api/campaigns").json()
    assert len(payload) == 1
    assert payload[0]["campaign_id"] == "20260101T000000Z-demo"
    assert payload[0]["accepted"] == 1


def test_generate_requires_repo(client) -> None:
    assert client.post("/api/tasks/generate", json={"repo": ""}).status_code == 422


def test_invalid_key_is_rejected_even_with_anonymous_enabled(client) -> None:
    response = client.get("/api/overview", headers={"Authorization": "Bearer gk_revoked"})
    assert response.status_code == 401


def test_auth_required_when_anonymous_disabled(strict_client) -> None:
    response = strict_client.get("/api/overview")
    assert response.status_code == 401
    assert "WWW-Authenticate" in response.headers


def test_invalid_key_is_rejected_even_with_anonymous_enabled(client) -> None:
    response = client.get("/api/overview", headers={"Authorization": "Bearer gk_revoked"})
    assert response.status_code == 401


def test_signup_sets_httponly_session_cookie(strict_client) -> None:
    response = strict_client.post(
        "/api/auth/signup",
        json={"email": "ada@example.com", "password": "a strong password", "name": "Ada"},
    )
    assert response.status_code == 201
    assert response.json()["account"]["owner"] == "ada"
    assert response.json()["account"]["has_password"] is True
    cookie = response.headers.get("set-cookie", "")
    assert "gk_session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie

    me = strict_client.get("/api/auth/me")
    assert me.status_code == 200
    body = me.json()
    assert body["account"]["email"] == "ada@example.com"
    assert body["method"] == "session"
    assert body["counts"] == {"accepted": 0, "rejected": 0, "staging": 0}


def test_signup_rejects_weak_password_and_duplicates(strict_client) -> None:
    weak = strict_client.post("/api/auth/signup", json={"email": "a@example.com", "password": "short"})
    assert weak.status_code == 400
    strict_client.post("/api/auth/signup", json={"email": "a@example.com", "password": "a strong password"})
    duplicate = strict_client.post(
        "/api/auth/signup", json={"email": "a@example.com", "password": "another strong pass"}
    )
    assert duplicate.status_code == 400


def test_login_and_wrong_password(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup",
        json={"email": "ada@example.com", "password": "a strong password"},
    )
    strict_client.post("/api/auth/logout")
    bad = strict_client.post(
        "/api/auth/login", json={"email": "ada@example.com", "password": "wrong password"}
    )
    assert bad.status_code == 401
    assert "invalid email or password" in bad.json()["detail"]
    good = strict_client.post(
        "/api/auth/login", json={"email": "ada@example.com", "password": "a strong password"}
    )
    assert good.status_code == 200
    assert strict_client.get("/api/auth/me").status_code == 200


def test_login_is_rate_limited(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup",
        json={"email": "limit@example.com", "password": "a strong password"},
    )
    strict_client.post("/api/auth/logout")
    statuses = []
    for _ in range(11):
        statuses.append(
            strict_client.post(
                "/api/auth/login", json={"email": "limit@example.com", "password": "wrong password"}
            ).status_code
        )
    assert statuses[-1] == 429


def test_logout_ends_the_session(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup", json={"email": "ada@example.com", "password": "a strong password"}
    )
    assert strict_client.get("/api/auth/me").status_code == 200
    strict_client.post("/api/auth/logout")
    assert strict_client.get("/api/auth/me").status_code == 401


def test_api_keys_created_from_session_and_revocable(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup", json={"email": "ada@example.com", "password": "a strong password"}
    )
    created = strict_client.post("/api/auth/keys", json={"label": "ci"})
    assert created.status_code == 201
    key = created.json()["api_key"]
    record_id = created.json()["record"]["id"]
    assert key.startswith("gk_")

    listed = strict_client.get("/api/auth/keys").json()
    assert [entry["label"] for entry in listed] == ["ci"]

    as_key = strict_client.get("/api/auth/me", headers={"Authorization": f"Bearer {key}"})
    assert as_key.status_code == 200
    assert as_key.json()["method"] == "api_key"

    assert strict_client.delete(f"/api/auth/keys/{record_id}").status_code == 200
    revoked = strict_client.get("/api/auth/me", headers={"Authorization": f"Bearer {key}"})
    assert revoked.status_code == 401


def test_password_change_requires_current_and_revokes_other_sessions(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup", json={"email": "ada@example.com", "password": "a strong password"}
    )
    other = TestClient(strict_client.app)
    other.post("/api/auth/login", json={"email": "ada@example.com", "password": "a strong password"})
    assert other.get("/api/auth/me").status_code == 200

    wrong = strict_client.post(
        "/api/auth/password",
        json={"current_password": "nope", "new_password": "the next password"},
    )
    assert wrong.status_code == 400

    changed = strict_client.post(
        "/api/auth/password",
        json={"current_password": "a strong password", "new_password": "the next password"},
    )
    assert changed.status_code == 200
    assert strict_client.get("/api/auth/me").status_code == 200  # current session kept
    assert other.get("/api/auth/me").status_code == 401  # other sessions revoked

    strict_client.post("/api/auth/logout")
    old = strict_client.post(
        "/api/auth/login", json={"email": "ada@example.com", "password": "a strong password"}
    )
    assert old.status_code == 401
    new = strict_client.post(
        "/api/auth/login", json={"email": "ada@example.com", "password": "the next password"}
    )
    assert new.status_code == 200


def test_admin_key_lists_accounts(strict_client) -> None:
    strict_client.post(
        "/api/auth/signup", json={"email": "ada@example.com", "password": "a strong password"}
    )
    # A fresh client has no session cookie, so the bearer operator key is what authenticates.
    operator = TestClient(strict_client.app)
    response = operator.get("/api/admin/accounts", headers={"Authorization": "Bearer test-admin-key"})
    assert response.status_code == 200
    assert [entry["email"] for entry in response.json()] == ["ada@example.com"]
    denied = operator.get("/api/admin/accounts", headers={"Authorization": "Bearer gk_invalid"})
    assert denied.status_code == 401


# ---------------------------------------------------------------------------
# Jobs: the POST endpoints submit work and return 202 {job_id}
# ---------------------------------------------------------------------------
def _task_spec(task_id: str = "GK-0002") -> TaskSpec:
    return TaskSpec(
        task_id=task_id,
        seed=42,
        title="Add a custom conjunction option to natural_list",
        category="feature",
        difficulty="easy",
        repository=RepositoryRef(url="https://github.com/python-humanize/humanize", commit="8faaddc54607"),
        specifications=Specifications(tier1="a", tier2="bb", tier3="ccc"),
        target_files=["src/humanize/lists.py"],
    )


class _Generated:
    def __init__(self, task_id: str = "GK-0002") -> None:
        self.task = _task_spec(task_id)
        self.path = Path("/tmp") / task_id


def _wait_job(client: TestClient, job_id: str, timeout: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f"/api/jobs/{job_id}")
        assert response.status_code == 200, response.text
        payload = response.json()
        if payload["status"] in {"succeeded", "failed"}:
            return payload
        time.sleep(0.02)
    raise AssertionError(f"job {job_id} did not finish within {timeout}s")


def test_generate_returns_202_and_completes_as_a_job(client, monkeypatch) -> None:
    monkeypatch.setattr("backend.main.generate_task", lambda *a, **k: _Generated())
    response = client.post("/api/tasks/generate", json={"repo": "https://github.com/x/y", "seed": 7})
    assert response.status_code == 202
    body = response.json()
    assert body["kind"] == "generate"
    assert body["job_id"]
    snapshot = _wait_job(client, body["job_id"])
    assert snapshot["status"] == "succeeded"
    assert snapshot["result"]["task_id"] == "GK-0002"
    assert "generating" in snapshot["log_tail"]
    # The job is owner-scoped: the anonymous demo caller can read it back.
    listed = [entry["job_id"] for entry in client.get("/api/jobs").json()]
    assert body["job_id"] in listed


def test_job_failure_exposes_the_real_error(client, monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("all models in the fallback chain failed: 503")

    monkeypatch.setattr("backend.main.generate_task", boom)
    response = client.post("/api/tasks/generate", json={"repo": "https://github.com/x/y"})
    assert response.status_code == 202
    snapshot = _wait_job(client, response.json()["job_id"])
    assert snapshot["status"] == "failed"
    assert snapshot["error"] == "RuntimeError: all models in the fallback chain failed: 503"
    assert "Traceback (most recent call last)" in snapshot["log_tail"]


def test_sync_mode_keeps_the_blocking_behaviour(client, monkeypatch) -> None:
    monkeypatch.setattr("backend.main.generate_task", lambda *a, **k: _Generated())
    response = client.post(
        "/api/tasks/generate?sync=true", json={"repo": "https://github.com/x/y"}
    )
    assert response.status_code == 200
    assert response.json()["task_id"] == "GK-0002"


def test_audit_and_evaluate_submit_jobs(client, monkeypatch) -> None:
    report = AuditReport(
        task_id="GK-0001",
        decision="accepted",
        gates=Gates(
            gate1_reference=Gate1Result(status="passed"),
            gate2_mutation=Gate2Result(status="passed", mutation_score=100.0),
            gate3_saboteur=Gate3Result(status="passed"),
            gate4_alignment=Gate4Result(status="passed"),
        ),
    )
    monkeypatch.setattr("backend.main.audit_task", lambda *a, **k: report)
    response = client.post("/api/tasks/GK-0001/audit")
    assert response.status_code == 202
    snapshot = _wait_job(client, response.json()["job_id"])
    assert snapshot["status"] == "succeeded"
    assert snapshot["result"]["decision"] == "accepted"
    assert snapshot["result"]["task_id"] == "GK-0001"

    def fake_evaluate(settings, task_id, *, models, tiers, protocol, owner):
        # Echo the arguments the endpoint forwarded: the job result must reflect the request,
        # not a default, or the UI would evaluate the wrong protocol without saying so.
        return EvaluationReport(
            task_id=task_id,
            protocol=protocol,
            executed_tiers=tiers,
            models=[ModelEvaluation(model=model) for model in models],
        )

    monkeypatch.setattr("backend.main.evaluate_task", fake_evaluate)
    response = client.post(
        "/api/tasks/GK-0001/evaluate",
        json={"models": ["m"], "tiers": ["tier1"], "protocol": "agent"},
    )
    assert response.status_code == 202
    snapshot = _wait_job(client, response.json()["job_id"])
    assert snapshot["status"] == "succeeded"
    assert snapshot["result"]["task_id"] == "GK-0001"
    assert snapshot["result"]["protocol"] == "agent"
    assert snapshot["result"]["executed_tiers"] == ["tier1"]
    assert "agent" in snapshot["log_tail"]


def test_unknown_or_foreign_job_is_404(client) -> None:
    assert client.get("/api/jobs/does-not-exist").status_code == 404
    foreign = job_registry.submit(lambda job: "done", kind="demo", owner="someone-else")
    job_registry.wait(foreign.id, timeout=5)
    # Existence is not disclosed across owners.
    assert client.get(f"/api/jobs/{foreign.id}").status_code == 404


def test_owner_status_uses_the_owner_store(tmp_path) -> None:
    settings = _settings(tmp_path)
    store = TaskStore(settings, "ada")
    store.ensure_dirs()
    accepted = TaskBundle(task=_task_spec("GK-0002"), path=store.accepted_dir / "GK-0002")
    rejected = TaskBundle(task=_task_spec("GK-0003"), path=store.rejected_dir / "GK-0003")
    assert _status_of(store, accepted) == "accepted"
    assert _status_of(store, rejected) == "rejected"
