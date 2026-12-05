"""API tests against an isolated, seeded datasets directory (no network, no pipeline runs)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from backend.main import app, auth_store_dep, settings_dep, store_dep
from core.auth import AuthStore
from core.campaign import CampaignReport
from core.config import Settings
from core.models import (
    AuditReport,
    Gate1Result,
    Gate2Result,
    Gate3Result,
    Gate4Result,
    Gates,
    RepositoryRef,
    Specifications,
    TaskSpec,
    utcnow,
)
from core.store import TaskStore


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


def test_register_returns_key_and_me_works(strict_client) -> None:
    registered = strict_client.post("/api/auth/register", json={"email": "ada@example.com", "name": "Ada"})
    assert registered.status_code == 201
    payload = registered.json()
    key = payload["api_key"]
    assert key.startswith("gk_")
    assert payload["account"]["owner"] == "ada"

    me = strict_client.get("/api/auth/me", headers={"Authorization": f"Bearer {key}"})
    assert me.status_code == 200
    body = me.json()
    assert body["account"]["email"] == "ada@example.com"
    assert body["owner"] == "ada"
    assert body["counts"] == {"accepted": 0, "rejected": 0, "staging": 0}


def test_duplicate_registration_is_rejected(strict_client) -> None:
    strict_client.post("/api/auth/register", json={"email": "ada@example.com"})
    again = strict_client.post("/api/auth/register", json={"email": "ada@example.com"})
    assert again.status_code == 400


def test_admin_key_lists_accounts(strict_client) -> None:
    strict_client.post("/api/auth/register", json={"email": "ada@example.com"})
    response = strict_client.get("/api/admin/accounts", headers={"Authorization": "Bearer test-admin-key"})
    assert response.status_code == 200
    assert [entry["email"] for entry in response.json()] == ["ada@example.com"]
    denied = strict_client.get("/api/admin/accounts", headers={"Authorization": "Bearer gk_invalid"})
    assert denied.status_code == 401


def test_rotate_invalidates_old_key(strict_client) -> None:
    key = strict_client.post("/api/auth/register", json={"email": "ada@example.com"}).json()["api_key"]
    rotated = strict_client.post("/api/auth/rotate", headers={"Authorization": f"Bearer {key}"})
    assert rotated.status_code == 200
    new_key = rotated.json()["api_key"]
    assert strict_client.get("/api/auth/me", headers={"Authorization": f"Bearer {key}"}).status_code == 401
    assert strict_client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_key}"}).status_code == 200
