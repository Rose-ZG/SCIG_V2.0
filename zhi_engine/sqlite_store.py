"""SQLite persistence used by the offline desktop application.

The desktop build should run without PostgreSQL or Python installed on the
user's machine.  These stores implement the same method contracts as the
PostgreSQL/ ephemeral stores so the existing FastAPI backend, account service
and audit model can be reused unchanged with a single local database file.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _normalize_timestamp(value: Any) -> str:
    if isinstance(value, datetime):
        parsed = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    if isinstance(value, str) and value:
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return _now_iso()
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    return _now_iso()


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _json_load(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


class _SqliteBase:
    def __init__(self, database_path: str | Path) -> None:
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.database_path = str(path)
        self.lock = threading.RLock()
        self._ensure_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.database_path, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 15000")
            yield conn
        finally:
            conn.close()

    def _enable_wal(self) -> None:
        conn = sqlite3.connect(self.database_path, timeout=15)
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.commit()
        finally:
            conn.close()


class SqliteConversationStore(_SqliteBase):
    """Persist conversations, analyses and report metadata in SQLite."""

    def _ensure_schema(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            preview TEXT NOT NULL DEFAULT '',
            plan TEXT NOT NULL DEFAULT '专业版',
            theme TEXT NOT NULL DEFAULT 'light',
            metadata TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            payload TEXT NOT NULL DEFAULT '{}'
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation_created_at
            ON messages (conversation_id, created_at, id);
        CREATE INDEX IF NOT EXISTS idx_conversations_updated_at
            ON conversations (updated_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS analysis_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            conversation_id TEXT,
            dataset TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_analysis_runs_created_at
            ON analysis_runs (created_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT,
            title TEXT NOT NULL,
            report_format TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_reports_created_at
            ON reports (created_at DESC, id DESC);
        """
        with self.lock:
            self._enable_wal()
            conn = sqlite3.connect(self.database_path, timeout=15)
            try:
                conn.executescript(schema)
                conn.commit()
            finally:
                conn.close()

    def list_conversations(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, preview, updated_at
                FROM conversations
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "preview": row["preview"],
                "updatedAt": row["updated_at"],
            }
            for row in rows
        ]

    def get_conversation(self, conversation_id: str) -> dict | None:
        with self._connect() as conn:
            conversation = conn.execute(
                """
                SELECT id, title, preview, plan, theme, metadata, created_at, updated_at
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()
            if conversation is None:
                return None
            messages = conn.execute(
                """
                SELECT role, content, created_at, payload
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, id ASC
                """,
                (conversation_id,),
            ).fetchall()
        payload_messages = []
        for row in messages:
            payload = dict(_json_load(row["payload"], {}))
            payload["role"] = row["role"]
            payload["content"] = row["content"]
            payload["time"] = payload.get("time") or row["created_at"]
            payload_messages.append(payload)
        return {
            "id": conversation["id"],
            "title": conversation["title"],
            "preview": conversation["preview"],
            "updatedAt": conversation["updated_at"],
            "createdAt": conversation["created_at"],
            "plan": conversation["plan"],
            "theme": conversation["theme"],
            "metadata": _json_load(conversation["metadata"], {}),
            "messages": payload_messages,
        }

    def append_messages(
        self,
        conversation_id: str,
        user: dict,
        assistant: dict,
        *,
        plan: str | None = None,
        theme: str | None = None,
    ) -> dict:
        now = _now_iso()
        title = str(user.get("content", ""))[:26] or "新对话"
        preview = str(assistant.get("content", ""))[:72]
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO conversations (
                        id, title, preview, plan, theme, metadata, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, '{}', ?, ?)
                    ON CONFLICT(id) DO NOTHING
                    """,
                    (
                        conversation_id,
                        title,
                        preview,
                        plan or "专业版",
                        theme or "light",
                        now,
                        now,
                    ),
                )
                conn.execute(
                    """
                    UPDATE conversations
                    SET title = COALESCE(NULLIF(title, ''), ?),
                        preview = ?,
                        plan = COALESCE(?, plan),
                        theme = COALESCE(?, theme),
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (title, preview, plan, theme, now, conversation_id),
                )
                for message in (user, assistant):
                    conn.execute(
                        """
                        INSERT INTO messages (conversation_id, role, content, created_at, payload)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            conversation_id,
                            str(message.get("role", "assistant")),
                            str(message.get("content", "")),
                            _normalize_timestamp(message.get("time")),
                            _json_dump(message),
                        ),
                    )
                conn.commit()
        conversation = self.get_conversation(conversation_id)
        if conversation is None:  # pragma: no cover - defensive guard
            raise RuntimeError(f"conversation {conversation_id} vanished after insert")
        return conversation

    def record_analysis(
        self,
        *,
        source: str,
        dataset: object,
        result: dict,
        conversation_id: str | None = None,
    ) -> None:
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO analysis_runs (source, conversation_id, dataset, result, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        source,
                        conversation_id,
                        _json_dump(dataset),
                        _json_dump(result),
                        _now_iso(),
                    ),
                )
                conn.commit()

    def record_report(
        self,
        *,
        title: str,
        result: dict,
        report_format: str,
        conversation_id: str | None = None,
    ) -> None:
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO reports (conversation_id, title, report_format, result, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        conversation_id,
                        title,
                        report_format,
                        _json_dump(result),
                        _now_iso(),
                    ),
                )
                conn.commit()


class SqliteUserStore(_SqliteBase):
    """Local account, session and authentication-event persistence."""

    def _ensure_schema(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            username TEXT,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_login_at TEXT,
            login_count INTEGER NOT NULL DEFAULT 0
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
            ON users (LOWER(username))
            WHERE username IS NOT NULL;
        CREATE TABLE IF NOT EXISTS user_sessions (
            token_hash TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            ip TEXT NOT NULL DEFAULT '',
            user_agent TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id
            ON user_sessions (user_id, expires_at DESC);
        CREATE INDEX IF NOT EXISTS idx_user_sessions_expires_at
            ON user_sessions (expires_at);
        CREATE TABLE IF NOT EXISTS auth_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
            email TEXT NOT NULL DEFAULT '',
            event TEXT NOT NULL,
            ip TEXT NOT NULL DEFAULT '',
            user_agent TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_auth_events_email_ip_created_at
            ON auth_events (email, ip, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_auth_events_user_created_at
            ON auth_events (user_id, created_at DESC);
        """
        with self.lock:
            self._enable_wal()
            conn = sqlite3.connect(self.database_path, timeout=15)
            try:
                conn.executescript(schema)
                conn.commit()
            finally:
                conn.close()

    @staticmethod
    def _row_to_user(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "id": str(row["id"]),
            "email": row["email"],
            "username": row["username"],
            "display_name": row["display_name"],
            "password_hash": row["password_hash"],
            "role": row["role"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "last_login_at": row["last_login_at"],
            "login_count": int(row["login_count"] or 0),
        }

    _USER_SELECT = """
        SELECT id, email, username, display_name, password_hash, role,
               created_at, updated_at, last_login_at, login_count
        FROM users
    """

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
            with self._connect() as conn:
                try:
                    conn.execute(
                        """
                        INSERT INTO users (
                            id, email, username, display_name, password_hash, role,
                            created_at, updated_at, last_login_at, login_count
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, 0)
                        ON CONFLICT DO NOTHING
                        """,
                        (
                            str(user_id),
                            email,
                            username,
                            display_name,
                            password_hash,
                            role,
                            now,
                            now,
                        ),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    conn.rollback()
                    return None
                row = conn.execute(
                    f"{self._USER_SELECT} WHERE id = ?", (str(user_id),)
                ).fetchone()
        return self._row_to_user(row)

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                f"{self._USER_SELECT} WHERE email = ?", (email,)
            ).fetchone()
        return self._row_to_user(row)

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                f"{self._USER_SELECT} WHERE id = ?", (str(user_id),)
            ).fetchone()
        return self._row_to_user(row)

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                f"{self._USER_SELECT} WHERE LOWER(username) = ?", (username,)
            ).fetchone()
        return self._row_to_user(row)

    def update_user_password(self, user_id: str, password_hash: str) -> None:
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                    (password_hash, _now_iso(), str(user_id)),
                )
                conn.commit()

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
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO user_sessions (
                        token_hash, user_id, created_at, expires_at, last_seen_at, ip, user_agent
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        token_hash,
                        str(user_id),
                        now,
                        _normalize_timestamp(expires_at),
                        now,
                        ip[:64],
                        user_agent[:240],
                    ),
                )
                conn.execute(
                    """
                    UPDATE users
                    SET last_login_at = ?, updated_at = ?, login_count = login_count + 1
                    WHERE id = ?
                    """,
                    (now, now, str(user_id)),
                )
                conn.commit()

    def get_user_by_session_hash(self, token_hash: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                f"""
                SELECT u.id, u.email, u.username, u.display_name, u.password_hash, u.role,
                       u.created_at, u.updated_at, u.last_login_at, u.login_count
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = ? AND s.expires_at > ?
                """,
                (token_hash, _now_iso()),
            ).fetchone()
        return self._row_to_user(row)

    def delete_session(self, token_hash: str) -> None:
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    "DELETE FROM user_sessions WHERE token_hash = ?", (token_hash,)
                )
                conn.commit()

    def purge_expired_sessions(self) -> None:
        with self.lock:
            with self._connect() as conn:
                conn.execute(
                    "DELETE FROM user_sessions WHERE expires_at <= ?", (_now_iso(),)
                )
                conn.commit()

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
                conn.execute(
                    """
                    INSERT INTO auth_events (user_id, email, event, ip, user_agent, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(user_id) if user_id else None,
                        email[:254],
                        event,
                        ip[:64],
                        user_agent[:240],
                        _now_iso(),
                    ),
                )
                conn.commit()

    def reserve_login_attempt(
        self,
        *,
        email: str,
        ip: str,
        since: datetime,
        max_attempts: int,
        user_agent: str = "",
    ) -> bool:
        since_iso = _normalize_timestamp(since)
        now = _now_iso()
        with self.lock:
            conn = sqlite3.connect(self.database_path, timeout=15)
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    """
                    SELECT COUNT(*) AS attempts
                    FROM auth_events e
                    WHERE e.event = 'login_attempt'
                      AND e.email = ?
                      AND e.ip = ?
                      AND e.created_at >= ?
                      AND e.id > COALESCE((
                          SELECT MAX(s.id)
                          FROM auth_events s
                          WHERE s.event = 'login_success'
                            AND s.email = ?
                            AND s.ip = ?
                            AND s.created_at >= ?
                      ), 0)
                    """,
                    (email, ip, since_iso, email, ip, since_iso),
                ).fetchone()
                attempts = int(row["attempts"]) if row else 0
                if attempts >= max_attempts:
                    conn.commit()
                    return False
                conn.execute(
                    """
                    INSERT INTO auth_events (email, event, ip, user_agent, created_at)
                    VALUES (?, 'login_attempt', ?, ?, ?)
                    """,
                    (email[:254], ip[:64], user_agent[:240], now),
                )
                conn.commit()
                return True
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def list_auth_events(self, *, email: str | None = None) -> list[dict[str, Any]]:
        if email is None:
            query = "SELECT event, email, user_id, ip, user_agent, created_at FROM auth_events ORDER BY id ASC"
            params: tuple = ()
        else:
            query = "SELECT event, email, user_id, ip, user_agent, created_at FROM auth_events WHERE email = ? ORDER BY id ASC"
            params = (email,)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                "event": row["event"],
                "email": row["email"],
                "user_id": row["user_id"],
                "ip": row["ip"],
                "user_agent": row["user_agent"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]
