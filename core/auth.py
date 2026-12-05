"""Accounts, password authentication, server-side sessions and API keys.

Credential model
----------------
* **Password** — hashed with `hashlib.scrypt` (memory-hard, stdlib) and a per-account salt.
  Stored as ``scrypt$n$r$p$salt$digest``; never reversible and never logged.
* **Session** — an opaque ``sess_…`` token stored only as a SHA-256 digest, with an expiry.
  It travels in an HttpOnly, SameSite=Lax cookie, so browser requests need no JavaScript token.
* **API key** — an opaque ``gk_…`` token, also stored as a digest, with a label and its own id so
  the owner can list and revoke them individually. Used by the CLI, scripts and CI.
* **Operator key** — ``GATEKEEPER_ADMIN_KEY`` from the environment; never stored on disk.

Everything is persisted in one JSON document under an advisory lock so concurrent workers cannot
lose updates.
"""

from __future__ import annotations

import fcntl
import hashlib
import hmac
import json
import os
import re
import secrets
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.config import Settings

KEY_PREFIX = "gk_"
SESSION_PREFIX = "sess_"
ADMIN_OWNER = "demo"
COOKIE_NAME = "gk_session"
SESSION_TTL_DAYS = 30
PASSWORD_MIN_LENGTH = 10
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1


class AuthError(RuntimeError):
    """User-facing authentication error (bad credentials, weak password, duplicate email...)."""


def _now_dt() -> datetime:
    return datetime.now(timezone.utc)


def _now() -> str:
    return _now_dt().isoformat(timespec="seconds")


def owner_slug(value: str) -> str:
    """Filesystem-safe owner name; dots are dropped so ``..`` can never escape the users root."""
    slug = re.sub(r"[^a-z0-9_-]+", "-", value.strip().lower())
    slug = slug.strip("-_")
    if not slug or set(slug) == {"-"}:
        return "user"
    return slug[:48]


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise AuthError(f"password must be at least {PASSWORD_MIN_LENGTH} characters")
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=32,
        maxmem=128 * 1024 * 1024,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(stored: str, password: str) -> bool:
    if not stored or not password:
        return False
    try:
        scheme, n, r, p, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    try:
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(digest_hex) // 2,
            maxmem=128 * 1024 * 1024,
        )
    except (ValueError, MemoryError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------
@dataclass
class ApiKeyRecord:
    id: str
    key_hash: str
    prefix: str
    label: str
    created_at: str

    def public(self) -> dict:
        return {"id": self.id, "prefix": self.prefix, "label": self.label, "created_at": self.created_at}


@dataclass
class Account:
    id: str
    email: str
    name: str
    owner: str
    created_at: str
    password_hash: str = ""
    keys: list[ApiKeyRecord] = field(default_factory=list)
    is_admin: bool = False

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)

    def public(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "owner": self.owner,
            "created_at": self.created_at,
            "is_admin": self.is_admin,
            "has_password": self.has_password,
            "key_count": len(self.keys),
        }


@dataclass
class SessionRecord:
    token_hash: str
    account_id: str
    created_at: str
    expires_at: str

    def expired(self) -> bool:
        try:
            return datetime.fromisoformat(self.expires_at) <= _now_dt()
        except ValueError:
            return True


def _account_from_dict(item: dict) -> Account | None:
    """Accept both the current schema and the legacy single-key schema."""
    if "email" not in item:
        return None
    keys = [ApiKeyRecord(**entry) for entry in item.get("keys", []) if "key_hash" in entry]
    legacy_hash = item.get("key_hash")
    if legacy_hash and not keys:
        keys = [
            ApiKeyRecord(
                id=secrets.token_hex(8),
                key_hash=legacy_hash,
                prefix=item.get("key_prefix", ""),
                label="migrated key",
                created_at=item.get("created_at", _now()),
            )
        ]
    return Account(
        id=item.get("id") or secrets.token_hex(8),
        email=item["email"],
        name=item.get("name") or item["email"].split("@")[0],
        owner=item.get("owner") or owner_slug(item["email"].split("@")[0]),
        created_at=item.get("created_at") or _now(),
        password_hash=item.get("password_hash", ""),
        keys=keys,
        is_admin=bool(item.get("is_admin")),
    )


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------
class AuthStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.path = Path(settings.auth_file)

    # -- persistence ---------------------------------------------------------
    def _read(self) -> tuple[list[Account], list[SessionRecord]]:
        if not self.path.exists():
            return [], []
        try:
            payload = json.loads(self.path.read_text())
        except (json.JSONDecodeError, OSError):
            return [], []
        accounts = [account for account in (_account_from_dict(i) for i in payload.get("accounts", [])) if account]
        sessions: list[SessionRecord] = []
        for item in payload.get("sessions", []):
            try:
                sessions.append(SessionRecord(**item))
            except TypeError:
                continue
        return accounts, sessions

    def _write(self, accounts: list[Account], sessions: list[SessionRecord]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_path = self.path.with_suffix(".lock")
        with open(lock_path, "w", encoding="utf-8") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                tmp = self.path.with_suffix(".tmp")
                live_sessions = [session for session in sessions if not session.expired()]
                tmp.write_text(
                    json.dumps(
                        {
                            "accounts": [
                                {**asdict(account), "keys": [asdict(key) for key in account.keys]}
                                for account in accounts
                            ],
                            "sessions": [asdict(session) for session in live_sessions],
                        },
                        indent=2,
                    )
                )
                tmp.chmod(0o600)
                tmp.replace(self.path)
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    # -- accounts ------------------------------------------------------------
    def register(self, email: str, password: str, name: str = "") -> Account:
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email):
            raise AuthError("a valid email address is required")
        if not password or len(password) < PASSWORD_MIN_LENGTH:
            raise AuthError(f"password must be at least {PASSWORD_MIN_LENGTH} characters")
        accounts, sessions = self._read()
        if any(account.email == email for account in accounts):
            raise AuthError("an account with this email already exists")
        owner = owner_slug(email.split("@")[0])
        taken = {account.owner for account in accounts}
        base_owner, suffix = owner, 1
        while owner in taken or owner == ADMIN_OWNER:
            suffix += 1
            owner = f"{base_owner}-{suffix}"
        account = Account(
            id=secrets.token_hex(8),
            email=email,
            name=(name or email.split("@")[0]).strip()[:80],
            owner=owner,
            created_at=_now(),
            password_hash=hash_password(password),
        )
        accounts.append(account)
        self._write(accounts, sessions)
        return account

    def get_by_email(self, email: str) -> Account | None:
        email = (email or "").strip().lower()
        return next((account for account in self._read()[0] if account.email == email), None)

    def get(self, account_id: str) -> Account | None:
        return next((account for account in self._read()[0] if account.id == account_id), None)

    def list_accounts(self) -> list[Account]:
        return self._read()[0]

    def delete(self, account_id: str) -> None:
        accounts, sessions = self._read()
        self._write(
            [account for account in accounts if account.id != account_id],
            [session for session in sessions if session.account_id != account_id],
        )

    def check_password(self, email: str, password: str) -> Account:
        account = self.get_by_email(email)
        if account is None:
            # Same error for unknown email and wrong password: no account enumeration.
            verify_password("scrypt$0$0$0$00$00", password)
            raise AuthError("invalid email or password")
        if not account.has_password:
            raise AuthError(
                "this account has no password yet — sign in with an API key and set one in Settings"
            )
        if not verify_password(account.password_hash, password):
            raise AuthError("invalid email or password")
        return account

    def set_password(self, account_id: str, new_password: str, current_password: str | None = None) -> None:
        accounts, sessions = self._read()
        account = next((item for item in accounts if item.id == account_id), None)
        if account is None:
            raise AuthError("account not found")
        if account.has_password:
            if not current_password or not verify_password(account.password_hash, current_password):
                raise AuthError("current password is incorrect")
        account.password_hash = hash_password(new_password)
        self._write(accounts, sessions)

    # -- sessions ------------------------------------------------------------
    def create_session(self, account: Account) -> str:
        accounts, sessions = self._read()
        token = SESSION_PREFIX + secrets.token_urlsafe(32)
        expires = (_now_dt() + timedelta(days=SESSION_TTL_DAYS)).isoformat(timespec="seconds")
        sessions = [session for session in sessions if not session.expired()]
        sessions.append(
            SessionRecord(
                token_hash=hash_key(token), account_id=account.id, created_at=_now(), expires_at=expires
            )
        )
        self._write(accounts, sessions)
        return token

    def resolve_session(self, token: str | None) -> Account | None:
        if not token:
            return None
        digest = hash_key(token)
        accounts, sessions = self._read()
        for session in sessions:
            if hmac.compare_digest(session.token_hash, digest):
                if session.expired():
                    return None
                return next((account for account in accounts if account.id == session.account_id), None)
        return None

    def delete_session(self, token: str | None) -> None:
        if not token:
            return
        digest = hash_key(token)
        accounts, sessions = self._read()
        self._write(accounts, [session for session in sessions if not hmac.compare_digest(session.token_hash, digest)])

    def delete_account_sessions(self, account_id: str, *, keep_token: str | None = None) -> None:
        keep = hash_key(keep_token) if keep_token else None
        accounts, sessions = self._read()
        self._write(
            accounts,
            [
                session
                for session in sessions
                if session.account_id != account_id or (keep and hmac.compare_digest(session.token_hash, keep))
            ],
        )

    # -- api keys ------------------------------------------------------------
    def create_api_key(self, account_id: str, label: str = "") -> tuple[ApiKeyRecord, str]:
        accounts, sessions = self._read()
        account = next((item for item in accounts if item.id == account_id), None)
        if account is None:
            raise AuthError("account not found")
        key = KEY_PREFIX + secrets.token_urlsafe(32)
        record = ApiKeyRecord(
            id=secrets.token_hex(8),
            key_hash=hash_key(key),
            prefix=key[:11],
            label=(label or "cli").strip()[:40],
            created_at=_now(),
        )
        account.keys.append(record)
        self._write(accounts, sessions)
        return record, key

    def revoke_api_key(self, account_id: str, key_id: str) -> None:
        accounts, sessions = self._read()
        account = next((item for item in accounts if item.id == account_id), None)
        if account is None:
            raise AuthError("account not found")
        account.keys = [record for record in account.keys if record.id != key_id]
        self._write(accounts, sessions)

    def authenticate_key(self, key: str | None) -> Account | None:
        if not key:
            return None
        admin_key = self.settings.admin_key
        if admin_key and hmac.compare_digest(key, admin_key):
            return Account(
                id="admin",
                email="operator@local",
                name="Operator",
                owner=ADMIN_OWNER,
                created_at=_now(),
                is_admin=True,
            )
        digest = hash_key(key)
        for account in self._read()[0]:
            for record in account.keys:
                if hmac.compare_digest(record.key_hash, digest):
                    return account
        return None

    # -- legacy --------------------------------------------------------------
    def rotate(self, account: Account) -> str:
        """Backwards-compatible single-key rotation (creates a new key, revokes the old ones)."""
        if account.is_admin:
            raise AuthError("the operator key comes from GATEKEEPER_ADMIN_KEY and cannot be rotated here")
        record, key = self.create_api_key(account.id, "rotated")
        accounts, sessions = self._read()
        target = next((item for item in accounts if item.id == account.id), None)
        if target is not None:
            target.keys = [entry for entry in target.keys if entry.id == record.id]
            self._write(accounts, sessions)
        return key
