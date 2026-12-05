"""Unit tests for API-key accounts and owner derivation."""

from __future__ import annotations

import pytest

from core.auth import ADMIN_OWNER, AuthError, AuthStore, hash_key, owner_slug
from core.config import Settings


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
        }
    )


def test_register_returns_key_and_stores_only_a_hash(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account, key = store.register("ada@example.com", "Ada")
    assert key.startswith("gk_")
    assert account.owner == "ada"
    raw = (tmp_path / "var" / "auth.json").read_text()
    assert key not in raw
    assert hash_key(key) in raw
    assert store.authenticate(key).id == account.id


def test_duplicate_email_is_rejected(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    store.register("ada@example.com")
    with pytest.raises(AuthError):
        store.register("ADA@example.com")


def test_invalid_email_is_rejected(tmp_path) -> None:
    with pytest.raises(AuthError):
        AuthStore(_settings(tmp_path)).register("not-an-email")


def test_owner_collision_gets_suffix(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    first, _ = store.register("ada@one.com")
    second, _ = store.register("ada@two.com")
    assert first.owner == "ada"
    assert second.owner == "ada-2"


def test_demo_owner_is_never_assigned(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account, _ = store.register("demo@example.com")
    assert account.owner != ADMIN_OWNER
    assert account.owner.startswith("demo")


def test_rotate_invalidates_previous_key(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    account, old_key = store.register("ada@example.com")
    new_key = store.rotate(account)
    assert store.authenticate(old_key) is None
    assert store.authenticate(new_key).id == account.id


def test_admin_key_authenticates_as_operator(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    operator = store.authenticate("admin-test-key")
    assert operator is not None
    assert operator.is_admin
    assert operator.owner == ADMIN_OWNER
    with pytest.raises(AuthError):
        store.rotate(operator)


def test_unknown_key_is_rejected(tmp_path) -> None:
    store = AuthStore(_settings(tmp_path))
    assert store.authenticate("gk_nope") is None
    assert store.authenticate(None) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Ada Lovelace", "ada-lovelace"), ("a.b+c@x", "a-b-c-x"), ("__", "user"), ("..", "user")],
)
def test_owner_slug(raw: str, expected: str) -> None:
    assert owner_slug(raw) == expected
