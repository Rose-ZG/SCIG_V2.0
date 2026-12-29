"""Account authentication for SCIG.

Passwords are stored as salted scrypt digests.  Browser sessions use opaque
random tokens; only a SHA-256 digest of each token is written to the database.
The HttpOnly cookie never exposes account data to front-end scripts.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import re
import secrets
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.cookies import CookieError, SimpleCookie
from typing import Any

from zhi_engine.user_store import public_user


SESSION_COOKIE_NAME = "scig_session"
SESSION_DAYS_DEFAULT = 30
MAX_FAILED_ATTEMPTS = 5
FAILED_ATTEMPT_WINDOW = timedelta(minutes=10)

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 64
_SCRYPT_MAXMEM = 64 * 1024 * 1024
_SCRYPT_PREFIX = "scrypt"
_DUMMY_PASSWORD_HASH = (
    "scrypt$16384$8$1$pMZ7IPOf6/T1hFG0W+xatw==$"
    "uRhGSjWU9II2AQvvUmvhmQFgwATq+XHQ3JCXel84ah4tQjVJa4QXZZGQvDdp3F2egALrGNueJ6TvXsLQXtaGmg=="
)

_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
_NEWLINE_RE = re.compile(r"\s+")


class AuthError(Exception):
    """A user-correctable authentication error with a safe public message."""

    def __init__(self, message: str, *, status: int = 400, code: str = "auth_error") -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code

    def as_dict(self) -> dict[str, str]:
        return {"error": self.message, "code": self.code}


@dataclass
class AuthOutcome:
    token: str | None
    state: dict[str, Any]


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def normalize_email(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return unicodedata.normalize("NFKC", value).strip().lower()


def validate_email(value: Any) -> str:
    email = normalize_email(value)
    if not email or len(email) > 254 or not _EMAIL_RE.fullmatch(email):
        raise AuthError("请输入有效的邮箱地址。", code="invalid_email")
    return email


def validate_display_name(value: Any) -> str:
    if not isinstance(value, str):
        raise AuthError("请填写姓名或称呼。", code="invalid_name")
    name = _NEWLINE_RE.sub(" ", unicodedata.normalize("NFKC", value)).strip()
    if not 1 <= len(name) <= 40:
        raise AuthError("姓名或称呼需为 1–40 个字符。", code="invalid_name")
    return name


def validate_password(value: Any, *, require_strength: bool = True) -> str:
    if not isinstance(value, str) or not value:
        raise AuthError("请输入密码。", code="invalid_password")
    if len(value) < 8:
        raise AuthError("密码至少需要 8 位。", code="invalid_password")
    if len(value) > 128:
        raise AuthError("密码不能超过 128 位。", code="invalid_password")
    if require_strength and not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise AuthError("密码需同时包含字母和数字。", code="invalid_password")
    return value


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("password must not be empty")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
        maxmem=_SCRYPT_MAXMEM,
    )
    return "{}${}${}${}${}${}".format(
        _SCRYPT_PREFIX,
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: Any, encoded: Any) -> bool:
    if not isinstance(password, str) or not isinstance(encoded, str):
        return False
    try:
        prefix, n_raw, r_raw, p_raw, salt_raw, digest_raw = encoded.split("$")
        if prefix != _SCRYPT_PREFIX:
            return False
        n, r, p = int(n_raw), int(r_raw), int(p_raw)
        if not (2 <= n <= 2**20 and 1 <= r <= 32 and 1 <= p <= 16):
            return False
        salt = base64.b64decode(salt_raw, validate=True)
        expected = base64.b64decode(digest_raw, validate=True)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
            maxmem=max(_SCRYPT_MAXMEM, 128 * n * r * 2),
        )
    except (ValueError, TypeError, binascii.Error):
        return False
    return bool(expected) and hmac.compare_digest(actual, expected)


def _verify_dummy(password: Any) -> None:
    """Spend the same scrypt work for unknown emails to limit timing leaks."""

    verify_password(password if isinstance(password, str) else "", _DUMMY_PASSWORD_HASH)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def is_json_content_type(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return value.split(";", 1)[0].strip().lower() == "application/json"


def extract_session_token(cookie_header: str | None) -> str | None:
    if not cookie_header:
        return None
    jar = SimpleCookie()
    try:
        jar.load(cookie_header)
    except CookieError:
        return None
    morsel = jar.get(SESSION_COOKIE_NAME)
    if morsel is None:
        return None
    value = str(morsel.value or "").strip()
    return value or None


def _safe_ip(value: Any) -> str:
    return str(value or "").strip()[:64]


def _safe_user_agent(value: Any) -> str:
    return str(value or "").replace("\r", " ").replace("\n", " ").strip()[:240]


class AuthService:
    """Registration, login, cookie sessions and lightweight abuse controls."""

    def __init__(
        self,
        store: Any,
        *,
        database_mode: str,
        deployment_mode: str = "development",
        persistent: bool | None = None,
        cookie_secure: bool | None = None,
        session_days: int = SESSION_DAYS_DEFAULT,
    ) -> None:
        self.store = store
        self.database_mode = database_mode
        self.deployment_mode = deployment_mode
        if persistent is None:
            persistent = database_mode in {"embedded", "external"}
        self.persistent = bool(persistent)
        if cookie_secure is None:
            cookie_secure = deployment_mode in {"prod", "production"}
        self.cookie_secure = bool(cookie_secure)
        self.session_days = max(1, min(int(session_days), 365))
        self.session_seconds = int(timedelta(days=self.session_days).total_seconds())

    # -- public state and cookies ------------------------------------------------

    def state(self, user: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "authenticated": bool(user),
            "user": public_user(user) if user else None,
            "persistent": self.persistent,
            "persistence": "postgres" if self.persistent else "ephemeral",
            "database_mode": self.database_mode,
            "session_days": self.session_days,
        }

    def session_cookie(self, token: str) -> str:
        parts = [
            f"{SESSION_COOKIE_NAME}={token}",
            "Path=/",
            f"Max-Age={self.session_seconds}",
            "HttpOnly",
            "SameSite=Lax",
        ]
        if self.cookie_secure:
            parts.append("Secure")
        return "; ".join(parts)

    def clear_session_cookie(self) -> str:
        parts = [
            f"{SESSION_COOKIE_NAME}=",
            "Path=/",
            "Max-Age=0",
            "Expires=Thu, 01 Jan 1970 00:00:00 GMT",
            "HttpOnly",
            "SameSite=Lax",
        ]
        if self.cookie_secure:
            parts.append("Secure")
        return "; ".join(parts)

    # -- registration and login ---------------------------------------------------

    def register(
        self,
        *,
        display_name: Any,
        email: Any,
        password: Any,
        ip: str = "",
        user_agent: str = "",
    ) -> AuthOutcome:
        name = validate_display_name(display_name)
        normalized_email = validate_email(email)
        password_value = validate_password(password)
        ip_value = _safe_ip(ip)
        agent = _safe_user_agent(user_agent)
        password_hash = hash_password(password_value)

        user = self.store.create_user(
            user_id=str(uuid.uuid4()),
            email=normalized_email,
            display_name=name,
            password_hash=password_hash,
        )
        if user is None:
            self.store.record_auth_event(
                event="register_rejected",
                email=normalized_email,
                ip=ip_value,
                user_agent=agent,
            )
            raise AuthError("该邮箱已注册，请直接登录。", status=409, code="email_taken")

        self.store.record_auth_event(
            event="register",
            email=normalized_email,
            user_id=user["id"],
            ip=ip_value,
            user_agent=agent,
        )
        token = self._issue_session(user["id"], ip=ip_value, user_agent=agent)
        refreshed = self.store.get_user_by_id(user["id"]) or user
        return AuthOutcome(token=token, state=self.state(refreshed))

    def login(
        self,
        *,
        email: Any,
        password: Any,
        ip: str = "",
        user_agent: str = "",
    ) -> AuthOutcome:
        normalized_email = validate_email(email)
        if not isinstance(password, str) or not password:
            raise AuthError("请输入邮箱和密码。", code="invalid_credentials")
        if len(password) > 128:
            raise AuthError("密码不能超过 128 位。", code="invalid_password")
        ip_value = _safe_ip(ip)
        agent = _safe_user_agent(user_agent)

        since = now_utc() - FAILED_ATTEMPT_WINDOW
        allowed = self.store.reserve_login_attempt(
            email=normalized_email,
            ip=ip_value,
            since=since,
            max_attempts=MAX_FAILED_ATTEMPTS,
            user_agent=agent,
        )
        if not allowed:
            self.store.record_auth_event(
                event="login_blocked",
                email=normalized_email,
                ip=ip_value,
                user_agent=agent,
            )
            raise AuthError("登录尝试过多，请 10 分钟后再试。", status=429, code="too_many_attempts")

        user = self.store.get_user_by_email(normalized_email)
        if user is None:
            _verify_dummy(password)
            self.store.record_auth_event(
                event="login_failed",
                email=normalized_email,
                ip=ip_value,
                user_agent=agent,
            )
            raise AuthError("邮箱或密码不正确。", status=401, code="invalid_credentials")

        if not verify_password(password, user.get("password_hash")):
            self.store.record_auth_event(
                event="login_failed",
                email=normalized_email,
                user_id=user["id"],
                ip=ip_value,
                user_agent=agent,
            )
            raise AuthError("邮箱或密码不正确。", status=401, code="invalid_credentials")

        self.store.record_auth_event(
            event="login_success",
            email=normalized_email,
            user_id=user["id"],
            ip=ip_value,
            user_agent=agent,
        )
        token = self._issue_session(user["id"], ip=ip_value, user_agent=agent)
        refreshed = self.store.get_user_by_id(user["id"]) or user
        return AuthOutcome(token=token, state=self.state(refreshed))

    def _issue_session(self, user_id: str, *, ip: str, user_agent: str) -> str:
        self.store.purge_expired_sessions()
        token = generate_session_token()
        self.store.create_session(
            token_hash=hash_session_token(token),
            user_id=user_id,
            expires_at=now_utc() + timedelta(days=self.session_days),
            ip=ip,
            user_agent=user_agent,
        )
        return token

    # -- current session and logout ----------------------------------------------

    def user_for_token(self, token: str | None) -> dict[str, Any] | None:
        if not token or not isinstance(token, str):
            return None
        user = self.store.get_user_by_session_hash(hash_session_token(token))
        return public_user(user) if user else None

    def session_state(self, token: str | None) -> dict[str, Any]:
        return self.state(self.user_for_token(token))

    def logout(self, token: str | None, *, ip: str = "", user_agent: str = "") -> AuthOutcome:
        if token and isinstance(token, str):
            token_hash = hash_session_token(token)
            user = self.store.get_user_by_session_hash(token_hash)
            self.store.delete_session(token_hash)
            if user:
                self.store.record_auth_event(
                    event="logout",
                    email=user["email"],
                    user_id=user["id"],
                    ip=_safe_ip(ip),
                    user_agent=_safe_user_agent(user_agent),
                )
        return AuthOutcome(token=None, state=self.state(None))
