"""Persistence for SCIG user accounts, sessions and authentication events.

The user store shares the configured PostgreSQL database with the conversation
store, but keeps its own tables and lifecycle so authentication can be reasoned
about and tested independently.  An in-memory fallback is provided for
serverless or preview deployments where no database is connected; it is
explicitly marked as ephemeral and is never represented as durable storage.
"""

from __future__ import annotations

import copy
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError as exc:  # pragma: no cover - dependency error is environment-specific
    psycopg = None
    dict_row = None
    _PSYCOPG_IMPORT_ERROR = exc
else:
    _PSYCOPG_IMPORT_ERROR = None


USER_COLUMNS = (
    "id",
    "email",
    "username",
    "display_name",
    "password_hash",
    "role",
    "created_at",
    "updated_at",
    "last_login_at",
    "login_count",
)
PUBLIC_USER_FIELDS = (
    "id",
    "email",
    "username",
    "display_name",
    "role",
    "created_at",
    "last_login_at",
)


def _now_iso() -> str:
    # Microsecond precision keeps auth-event ordering (attempt -> success ->
    # retry) deterministic even when a test or script submits several requests
    # within the same second.
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return aware.astimezone(timezone.utc).isoformat(timespec="seconds")
    return str(value)


def _parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(str(value))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    """Return only fields that are safe to send to a browser."""

    return {field: user.get(field) for field in PUBLIC_USER_FIELDS}


class EphemeralUserStore:
    """Process-local user store used only when no database is configured.

    Accounts created here disappear when the process is recycled.  The API and
    UI expose that limitation through the `persistent` flag so a temporary
    fallback is never mistaken for a durable user database.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self._users: dict[str, dict[str, Any]] = {}
        self._emails: dict[str, str] = {}
        self._usernames: dict[str, str] = {}
        self._sessions: dict[str, dict[str, Any]] = {}
        self._events: list[dict[str, Any]] = []

    def create_user(
        self,
        *,
        user_id: str,
        email: str,
        display_name: str,
        password_hash: str,
        role: str = "member",
        username: str | None = None,
    ) -> dict[str, Any] | None:
        now = _now_iso()
        with self.lock:
            if email in self._emails or (username and username in self._usernames):
                return None
            user = {
                "id": str(user_id),
                "email": email,
                "username": username,
                "display_name": display_name,
                "password_hash": password_hash,
                "role": role,
                "created_at": now,
                "updated_at": now,
                "last_login_at": None,
                "login_count": 0,
            }
            self._users[user["id"]] = user
            self._emails[email] = user["id"]
            if username:
                self._usernames[username] = user["id"]
            return copy.deepcopy(user)

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self.lock:
            user_id = self._emails.get(email)
            if not user_id:
                return None
            user = self._users.get(user_id)
            return copy.deepcopy(user) if user else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self.lock:
            user = self._users.get(str(user_id))
            return copy.deepcopy(user) if user else None

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        with self.lock:
            user_id = self._usernames.get(username)
            if not user_id:
                return None
            user = self._users.get(user_id)
            return copy.deepcopy(user) if user else None

    def update_user_password(self, user_id: str, password_hash: str) -> None:
        now = _now_iso()
        with self.lock:
            user = self._users.get(str(user_id))
            if user is not None:
                user["password_hash"] = password_hash
                user["updated_at"] = now

    def create_session(
        self,
        *,
        token_hash: str,
        user_id: str,
        expires_at: datetime,
        ip: str = "",
        user_agent: str = "",
    ) -> None:
        now = _now_iso()
        with self.lock:
            self._sessions[token_hash] = {
                "token_hash": token_hash,
                "user_id": str(user_id),
                "created_at": now,
                "expires_at": _iso(expires_at),
                "last_seen_at": now,
                "ip": ip[:64],
                "user_agent": user_agent[:240],
            }
            user = self._users.get(str(user_id))
            if user:
                user["last_login_at"] = now
                user["updated_at"] = now
                user["login_count"] = int(user.get("login_count") or 0) + 1

    def get_user_by_session_hash(self, token_hash: str) -> dict[str, Any] | None:
        now = datetime.now(timezone.utc)
        with self.lock:
            session = self._sessions.get(token_hash)
            if not session:
                return None
            if _parse_iso(session["expires_at"]) <= now:
                self._sessions.pop(token_hash, None)
                return None
            user = self._users.get(session["user_id"])
            return copy.deepcopy(user) if user else None

    def delete_session(self, token_hash: str) -> None:
        with self.lock:
            self._sessions.pop(token_hash, None)

    def purge_expired_sessions(self) -> None:
        now = datetime.now(timezone.utc)
        with self.lock:
            expired = [
                token_hash
                for token_hash, session in self._sessions.items()
                if _parse_iso(session["expires_at"]) <= now
            ]
            for token_hash in expired:
                self._sessions.pop(token_hash, None)

    def record_auth_event(
        self,
        *,
        event: str,
        email: str = "",
        user_id: str | None = None,
        ip: str = "",
        user_agent: str = "",
    ) -> None:
        with self.lock:
            self._events.append(
                {
                    "event": event,
                    "email": email[:254],
                    "user_id": str(user_id) if user_id else None,
                    "ip": ip[:64],
                    "user_agent": user_agent[:240],
                    "created_at": _now_iso(),
                }
            )
            # Keep the local fallback bounded; durable deployments use Postgres.
            if len(self._events) > 2000:
                del self._events[: len(self._events) - 2000]

    def reserve_login_attempt(
        self,
        *,
        email: str,
        ip: str,
        since: datetime,
        max_attempts: int,
        user_agent: str = "",
    ) -> bool:
        """Atomically consume one login-attempt slot for this email + IP.

        Counting and booking happen under the same lock so concurrent requests
        cannot all observe the last remaining slot.  A successful login causes
        the next count query to ignore attempts recorded before it.
        """

        with self.lock:
            relevant = [
                (index, event)
                for index, event in enumerate(self._events)
                if event["email"] == email
                and event["ip"] == ip
                and _parse_iso(event["created_at"]) >= since
            ]
            success_indexes = [
                index
                for index, event in relevant
                if event["event"] == "login_success"
            ]
            # Event order, not timestamp precision, defines "after the last
            # successful login"; several events can share a clock tick.
            last_success_index = max(success_indexes) if success_indexes else -1
            attempts = sum(
                1
                for index, event in relevant
                if event["event"] == "login_attempt"
                and index > last_success_index
            )
            if attempts >= max_attempts:
                return False
            self._events.append(
                {
                    "event": "login_attempt",
                    "email": email[:254],
                    "user_id": None,
                    "ip": ip[:64],
                    "user_agent": user_agent[:240],
                    "created_at": _now_iso(),
                }
            )
            if len(self._events) > 2000:
                del self._events[: len(self._events) - 2000]
            return True

    def list_auth_events(self, *, email: str | None = None) -> list[dict[str, Any]]:
        with self.lock:
            events = [
                copy.deepcopy(event)
                for event in self._events
                if email is None or event["email"] == email
            ]
        return events


class PostgresUserStore:
    """Durable user store backed by the application's PostgreSQL database."""

    def __init__(self, database_url: str) -> None:
        if psycopg is None:  # pragma: no cover - dependency error is environment-specific
            raise RuntimeError(
                "User storage requires the `psycopg[binary]` package. "
                "Install the project dependencies with `python -m pip install -e .` first."
            ) from _PSYCOPG_IMPORT_ERROR
        self.database_url = str(database_url).strip()
        if not self.database_url:
            raise ValueError("database_url is required")
        self.lock = threading.Lock()
        self._ensure_schema()

    @contextmanager
    def _connect(self) -> Iterator[psycopg.Connection]:
        with psycopg.connect(self.database_url) as conn:
            yield conn

    def _ensure_schema(self) -> None:
        statements = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                username TEXT,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                last_login_at TIMESTAMPTZ,
                login_count INTEGER NOT NULL DEFAULT 0
            )
            """,
            """
            ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT
            """,
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
            ON users (LOWER(username))
            WHERE username IS NOT NULL
            """,
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                expires_at TIMESTAMPTZ NOT NULL,
                last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                ip TEXT NOT NULL DEFAULT '',
                user_agent TEXT NOT NULL DEFAULT ''
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id
            ON user_sessions (user_id, expires_at DESC)
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_user_sessions_expires_at
            ON user_sessions (expires_at)
            """,
            """
            CREATE TABLE IF NOT EXISTS auth_events (
                id BIGSERIAL PRIMARY KEY,
                user_id UUID REFERENCES users(id) ON DELETE SET NULL,
                email TEXT NOT NULL DEFAULT '',
                event TEXT NOT NULL,
                ip TEXT NOT NULL DEFAULT '',
                user_agent TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_auth_events_email_ip_created_at
            ON auth_events (email, ip, created_at DESC)
            """,
            """
            CREATE INDEX IF NOT EXISTS idx_auth_events_user_created_at
            ON auth_events (user_id, created_at DESC)
            """,
        ]
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    # Serverless cold starts can create the schema concurrently.
                    # Serialize idempotent DDL so CREATE TABLE IF NOT EXISTS cannot
                    # race on PostgreSQL's system catalogs.
                    cur.execute("SELECT pg_advisory_xact_lock(2026122901)")
                    for statement in statements:
                        cur.execute(statement)

    @staticmethod
    def _row_to_user(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": str(row["id"]),
            "email": row["email"],
            "username": row.get("username"),
            "display_name": row["display_name"],
            "password_hash": row["password_hash"],
            "role": row["role"],
            "created_at": _iso(row.get("created_at")),
            "updated_at": _iso(row.get("updated_at")),
            "last_login_at": _iso(row.get("last_login_at")),
            "login_count": int(row.get("login_count") or 0),
        }

    def create_user(
        self,
        *,
        user_id: str,
        email: str,
        display_name: str,
        password_hash: str,
        role: str = "member",
        username: str | None = None,
    ) -> dict[str, Any] | None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        INSERT INTO users (id, email, username, display_name, password_hash, role)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                        RETURNING id, email, username, display_name, password_hash, role,
                                  created_at, updated_at, last_login_at, login_count
                        """,
                        (uuid.UUID(str(user_id)), email, username, display_name, password_hash, role),
                    )
                    row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT id, email, username, display_name, password_hash, role,
                               created_at, updated_at, last_login_at, login_count
                        FROM users
                        WHERE email = %s
                        """,
                        (email,),
                    )
                    row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT id, email, username, display_name, password_hash, role,
                               created_at, updated_at, last_login_at, login_count
                        FROM users
                        WHERE id = %s
                        """,
                        (uuid.UUID(str(user_id)),),
                    )
                    row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT id, email, username, display_name, password_hash, role,
                               created_at, updated_at, last_login_at, login_count
                        FROM users
                        WHERE LOWER(username) = %s
                        """,
                        (username,),
                    )
                    row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def update_user_password(self, user_id: str, password_hash: str) -> None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE users
                        SET password_hash = %s, updated_at = NOW()
                        WHERE id = %s
                        """,
                        (password_hash, uuid.UUID(str(user_id))),
                    )

    def create_session(
        self,
        *,
        token_hash: str,
        user_id: str,
        expires_at: datetime,
        ip: str = "",
        user_agent: str = "",
    ) -> None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO user_sessions (token_hash, user_id, expires_at, ip, user_agent)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            token_hash,
                            uuid.UUID(str(user_id)),
                            expires_at,
                            ip[:64],
                            user_agent[:240],
                        ),
                    )
                    cur.execute(
                        """
                        UPDATE users
                        SET last_login_at = NOW(), updated_at = NOW(), login_count = login_count + 1
                        WHERE id = %s
                        """,
                        (uuid.UUID(str(user_id)),),
                    )

    def get_user_by_session_hash(self, token_hash: str) -> dict[str, Any] | None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        """
                        SELECT u.id, u.email, u.username, u.display_name, u.password_hash, u.role,
                               u.created_at, u.updated_at, u.last_login_at, u.login_count
                        FROM user_sessions s
                        JOIN users u ON u.id = s.user_id
                        WHERE s.token_hash = %s AND s.expires_at > NOW()
                        """,
                        (token_hash,),
                    )
                    row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def delete_session(self, token_hash: str) -> None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM user_sessions WHERE token_hash = %s", (token_hash,))

    def purge_expired_sessions(self) -> None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM user_sessions WHERE expires_at <= NOW()")

    def record_auth_event(
        self,
        *,
        event: str,
        email: str = "",
        user_id: str | None = None,
        ip: str = "",
        user_agent: str = "",
    ) -> None:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO auth_events (user_id, email, event, ip, user_agent)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            uuid.UUID(str(user_id)) if user_id else None,
                            email[:254],
                            event,
                            ip[:64],
                            user_agent[:240],
                        ),
                    )

    def reserve_login_attempt(
        self,
        *,
        email: str,
        ip: str,
        since: datetime,
        max_attempts: int,
        user_agent: str = "",
    ) -> bool:
        with self.lock:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    # Serialize the count + insert for this email/IP pair.  The
                    # transaction-scoped lock is released on commit/rollback.
                    cur.execute(
                        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                        (f"{email}\n{ip}",),
                    )
                    cur.execute(
                        """
                        SELECT COUNT(*)
                        FROM auth_events e
                        WHERE e.event = 'login_attempt'
                          AND e.email = %s
                          AND e.ip = %s
                          AND e.created_at >= %s
                          AND e.id > COALESCE((
                              SELECT MAX(s.id)
                              FROM auth_events s
                              WHERE s.event = 'login_success'
                                AND s.email = %s
                                AND s.ip = %s
                                AND s.created_at >= %s
                          ), 0)
                        """,
                        (email, ip, since, email, ip, since),
                    )
                    row = cur.fetchone()
                    attempts = int(row[0]) if row else 0
                    if attempts >= max_attempts:
                        return False
                    cur.execute(
                        """
                        INSERT INTO auth_events (email, event, ip, user_agent)
                        VALUES (%s, 'login_attempt', %s, %s)
                        """,
                        (email[:254], ip[:64], user_agent[:240]),
                    )
                    return True

    def list_auth_events(self, *, email: str | None = None) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if email is not None:
            clauses.append("email = %s")
            params.append(email)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.lock:
            with self._connect() as conn:
                with conn.cursor(row_factory=dict_row) as cur:
                    cur.execute(
                        f"""
                        SELECT event, email, user_id, ip, user_agent, created_at
                        FROM auth_events
                        {where}
                        ORDER BY created_at ASC, id ASC
                        """,
                        params,
                    )
                    rows = cur.fetchall()
        return [
            {
                "event": row["event"],
                "email": row["email"],
                "user_id": str(row["user_id"]) if row["user_id"] else None,
                "ip": row["ip"],
                "user_agent": row["user_agent"],
                "created_at": _iso(row["created_at"]),
            }
            for row in rows
        ]
