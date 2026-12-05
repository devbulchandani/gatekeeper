"""Unit tests for passwords, sessions, API keys and account migration."""

from __future__ import annotations

import json

import pytest

from core.auth import (
    ADMIN_OWNER,
    AuthError,
    AuthStore,
    hash_key,
    hash_password,
    owner_slug,
    verify_password,
)
from core.config import Settings

PASSWORD = "correct horse battery"


def _settings(tmp_path) -> Settings:
    base = Settings.from_env()
    return Settings(
        **{
            **base.__dict__,
            "datasets_dir": tmp_path / "datasets",
            "work_dir": tmp_path / "work",
            "cache_dir": tmp_path / "cache",
            "users_root": tmp_path / "datasets" / "users",
            "auth_file": tmp_path / "var" / "auth.json",
            "admin_key": "admin-test-key",
            "allow_anonymous": False,
            "cookie_secure": False,
        }
    )


# -- password hashing -------------------------------------------------------
def test_password_hash_round_trip() -> None:
    stored = hash_password(PASSWORD)
    assert stored.startswith("scrypt$")
    assert verify_password(stored, PASSWORD)
    assert not verify_password(stored, "wrong password")


def test_password_hash_is_salted() -> None:
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_short_password_is_rejected() -> None:
    with pytest.raises(AuthError):
        hash_password("short")


def test_malformed_hash_is_rejected() -> None:
    assert not verify_password("not-a-hash", PASSWORD)
    assert not verify_password("", PASSWORD)


# -- registration -----------------------------------------------------------
def test_register_stores_only_a_password_hash(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account = store.register("ada@example.com", PASSWORD, "Ada")
    assert account.owner == "ada"
    assert account.has_password
    raw = (tmp_path / "var" / "auth.json").read_text()
    assert PASSWORD not in raw
    assert "scrypt$" in raw


def test_duplicate_and_invalid_registration(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    store.register("ada@example.com", PASSWORD)
    with pytest.raises(AuthError):
        store.register("ADA@example.com", PASSWORD)
    with pytest.raises(AuthError):
        store.register("not-an-email", PASSWORD)
    with pytest.raises(AuthError):
        store.register("bob@example.com", "short")


def test_owner_collisions_and_reserved_demo(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    first = store.register("ada@one.com", PASSWORD)
    second = store.register("ada@two.com", PASSWORD)
    demo = store.register("demo@example.com", PASSWORD)
    assert first.owner == "ada"
    assert second.owner == "ada-2"
    assert demo.owner != ADMIN_OWNER and demo.owner.startswith("demo")


def test_check_password(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    store.register("ada@example.com", PASSWORD)
    assert store.check_password("ada@example.com", PASSWORD).email == "ada@example.com"
    with pytest.raises(AuthError, match="invalid email or password"):
        store.check_password("ada@example.com", "nope")
    with pytest.raises(AuthError, match="invalid email or password"):
        store.check_password("nobody@example.com", PASSWORD)


def test_set_password_requires_current_password(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account = store.register("ada@example.com", PASSWORD)
    with pytest.raises(AuthError):
        store.set_password(account.id, "another password")
    store.set_password(account.id, "another password", PASSWORD)
    assert store.check_password("ada@example.com", "another password")


# -- sessions ---------------------------------------------------------------
def test_session_round_trip_and_logout(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account = store.register("ada@example.com", PASSWORD)
    token = store.create_session(account)
    assert token.startswith("sess_")
    assert store.resolve_session(token).id == account.id
    assert store.resolve_session("sess_wrong") is None
    store.delete_session(token)
    assert store.resolve_session(token) is None


def test_expired_session_is_rejected(tmp_path) -> None:
    settings = _settings(tmp_path)
    store = AuthStore(settings)
    account = store.register("ada@example.com", PASSWORD)
    token = store.create_session(account)
    payload = json.loads((tmp_path / "var" / "auth.json").read_text())
    payload["sessions"][0]["expires_at"] = "2000-01-01T00:00:00+00:00"
    (tmp_path / "var" / "auth.json").write_text(json.dumps(payload))
    assert store.resolve_session(token) is None


def test_password_change_revokes_other_sessions(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account = store.register("ada@example.com", PASSWORD)
    keep = store.create_session(account)
    other = store.create_session(account)
    store.delete_account_sessions(account.id, keep_token=keep)
    assert store.resolve_session(keep).id == account.id
    assert store.resolve_session(other) is None


# -- api keys ---------------------------------------------------------------
def test_api_keys_are_listed_and_revocable(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account = store.register("ada@example.com", PASSWORD)
    first, first_key = store.create_api_key(account.id, "laptop")
    second, second_key = store.create_api_key(account.id, "ci")
    assert first_key.startswith("gk_")
    assert store.authenticate_key(first_key).id == account.id
    assert {key.label for key in store.get(account.id).keys} == {"laptop", "ci"}
    store.revoke_api_key(account.id, first.id)
    assert store.authenticate_key(first_key) is None
    assert store.authenticate_key(second_key).id == account.id


def test_unknown_key_and_operator_key(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    assert store.authenticate_key("gk_nope") is None
    operator = store.authenticate_key("admin-test-key")
    assert operator and operator.is_admin and operator.owner == ADMIN_OWNER


# -- migration --------------------------------------------------------------
def test_legacy_key_only_record_is_migrated(tmp_path) -> None:
    settings = _settings(tmp_path)
    legacy_key = "gk_legacy_key_value"
    payload = {
        "accounts": [
            {
                "id": "abc123",
                "email": "old@example.com",
                "name": "Old",
                "owner": "old",
                "key_hash": hash_key(legacy_key),
                "key_prefix": legacy_key[:11],
                "created_at": "2026-01-01T00:00:00+00:00",
            }
        ]
    }
    path = tmp_path / "var" / "auth.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(payload))
    store = AuthStore(settings)
    assert store.authenticate_key(legacy_key).email == "old@example.com"
    account = store.get_by_email("old@example.com")
    assert account is not None and account.has_password is False
    # A legacy account can set a password without proving a current one.
    store.set_password(account.id, "a brand new password")
    assert store.check_password("old@example.com", "a brand new password")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Ada Lovelace", "ada-lovelace"), ("a.b+c@x", "a-b-c-x"), ("__", "user"), ("..", "user")],
)
def test_owner_slug(raw: str, expected: str) -> None:
    assert owner_slug(raw) == expected
