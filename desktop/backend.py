"""Offline backend composition for the desktop application.

The desktop app reuses the same FastAPI routes and evidence engine as the web
build, but stores accounts, sessions, conversations, analyses and reports in a
single SQLite file under the user's application-data directory.  No PostgreSQL
server or Python installation is required on the end user's machine.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.server import Runtime
from zhi_engine.auth import AuthService
from zhi_engine.deepseek_client import DeepSeekSettings, load_deepseek_settings
from zhi_engine.runtime_config import admin_seed_settings, session_days
from zhi_engine.sqlite_store import SqliteConversationStore, SqliteUserStore


def build_desktop_runtime(
    database_path: str | Path,
    *,
    deepseek: DeepSeekSettings | None = None,
) -> Runtime:
    """Create the self-contained local runtime used by the desktop shell."""

    db_path = Path(database_path)
    conversation_store = SqliteConversationStore(db_path)
    user_store = SqliteUserStore(db_path)
    if deepseek is None:
        deepseek = load_deepseek_settings()
    auth = AuthService(
        user_store,
        database_mode="sqlite",
        deployment_mode="desktop",
        persistent=True,
        cookie_secure=False,
        session_days=session_days(),
    )
    auth.ensure_admin_account(**admin_seed_settings())
    return Runtime(
        store=conversation_store,
        user_store=user_store,
        auth=auth,
        deepseek=deepseek,
        deployment_mode="desktop",
        database_mode="sqlite",
        database_source="sqlite",
        configuration_warning=None,
    )


def runtime_summary(runtime: Any) -> dict[str, Any]:
    """Small helper used by smoke tests and diagnostics."""

    return {
        "deployment_mode": runtime.deployment_mode,
        "database_mode": runtime.database_mode,
        "persistent": runtime.auth.persistent,
        "deepseek_enabled": runtime.deepseek.enabled,
    }
