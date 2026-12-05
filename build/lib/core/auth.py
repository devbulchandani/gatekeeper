"""API-key authentication and per-user tenancy.

Each account owns one API key. Only a SHA-256 hash of the key is stored, plus a short prefix so the
owner can recognise it in the UI. Data is scoped by *owner name*: every registered user works inside
``datasets/users/<owner>/``, while the shared example data stays in the top-level ``datasets/`` tree
under the owner name ``demo``.

The ``GATEKEEPER_ADMIN_KEY`` environment variable authenticates as the shared ``demo`` account so an
operator can inspect the example data; it is never stored on disk.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from core.config import Settings

KEY_PREFIX = "gk_"
ADMIN_OWNER = "demo"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(RuntimeError):
    pass


@dataclass
class Account:
    id: str
    email: str
    name: str
    owner: str
    key_hash: str
    key_prefix: str
    created_at: str
    is_admin: bool = False

    def public(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "owner": self.owner,
            "key_prefix": self.key_prefix,
            "created_at": self.created_at,
            "is_admin": self.is_admin,
        }


def owner_slug(value: str) -> str:
    """Filesystem-safe owner name; dots are dropped so ``..`` can never escape the users root."""
    slug = re.sub(r"[^a-z0-9_-]+", "-", value.strip().lower())
    slug = slug.strip("-_")
    if not slug or set(slug) == {"-"}:
        return "user"
    return slug[:48]


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def new_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AuthStore:
    """File-backed account store (one JSON document, atomic writes)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.path = Path(settings.auth_file)

    # -- persistence ---------------------------------------------------------
    def _read(self) -> list[Account]:
        if not self.path.exists():
            return []
        try:
            payload = json.loads(self.path.read_text())
        except (json.JSONDecodeError, OSError):
            return []
        accounts: list[Account] = []
        for item in payload.get("accounts", []):
            try:
                accounts.append(Account(**item))
            except TypeError:
                continue
        return accounts

    def _write(self, accounts: list[Account]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"accounts": [a.__dict__ for a in accounts]}, indent=2))
        tmp.chmod(0o600)
        tmp.replace(self.path)

    # -- operations ----------------------------------------------------------
    def register(self, email: str, name: str = "") -> tuple[Account, str]:
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email):
            raise AuthError("a valid email address is required")
        accounts = self._read()
        if any(account.email == email for account in accounts):
            raise AuthError("an account with this email already exists")
        owner = owner_slug(email.split("@")[0])
        taken = {account.owner for account in accounts}
        base_owner, suffix = owner, 1
        while owner in taken or owner == ADMIN_OWNER:
            suffix += 1
            owner = f"{base_owner}-{suffix}"
        key = new_key()
        account = Account(
            id=secrets.token_hex(8),
            email=email,
            name=(name or email.split("@")[0]).strip()[:80],
            owner=owner,
            key_hash=hash_key(key),
            key_prefix=key[:11],
            created_at=_now(),
        )
        accounts.append(account)
        self._write(accounts)
        return account, key

    def authenticate(self, key: str | None) -> Account | None:
        if not key:
            return None
        admin_key = self.settings.admin_key
        if admin_key and hmac.compare_digest(key, admin_key):
            return Account(
                id="admin",
                email="admin@local",
                name="Operator",
                owner=ADMIN_OWNER,
                key_hash="",
                key_prefix=key[:11],
                created_at=_now(),
                is_admin=True,
            )
        digest = hash_key(key)
        for account in self._read():
            if hmac.compare_digest(account.key_hash, digest):
                return account
        return None

    def rotate(self, account: Account) -> str:
        if account.is_admin:
            raise AuthError("the operator key comes from GATEKEEPER_ADMIN_KEY and cannot be rotated here")
        accounts = self._read()
        for index, existing in enumerate(accounts):
            if existing.id == account.id:
                key = new_key()
                accounts[index].key_hash = hash_key(key)
                accounts[index].key_prefix = key[:11]
                self._write(accounts)
                return key
        raise AuthError("account not found")

    def get(self, account_id: str) -> Account | None:
        return next((account for account in self._read() if account.id == account_id), None)

    def list_accounts(self) -> list[Account]:
        return self._read()

    def delete(self, account_id: str) -> None:
        accounts = [account for account in self._read() if account.id != account_id]
        self._write(accounts)
