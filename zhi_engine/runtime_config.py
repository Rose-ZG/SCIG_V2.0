"""Shared environment resolution for the local server and FastAPI deployment."""

from __future__ import annotations

import os
from collections.abc import Mapping

from zhi_engine.auth import SESSION_DAYS_DEFAULT


# Explicit SCIG configuration wins.  The remaining names are commonly injected
# by managed PostgreSQL integrations on Vercel (Neon, Vercel Postgres, Supabase).
POSTGRES_ENV_CANDIDATES = (
    "ZHIGOU_DATABASE_URL",
    "POSTGRES_URL_NON_POOLING",
    "POSTGRES_URL",
    "DATABASE_URL",
    "NEON_DATABASE_URL",
    "SUPABASE_DATABASE_URL",
    "PGDATABASE_URL",
)


def env_bool(name: str, default: bool, environ: Mapping[str, str] | None = None) -> bool:
    values = os.environ if environ is None else environ
    raw = values.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _is_postgres_url(value: str) -> bool:
    lowered = value.strip().lower()
    return lowered.startswith("postgres://") or lowered.startswith("postgresql://")


def resolve_database_url(environ: Mapping[str, str] | None = None) -> tuple[str | None, str | None]:
    """Return ``(url, source_name)`` from explicit or managed Postgres env vars."""

    values = os.environ if environ is None else environ
    for name in POSTGRES_ENV_CANDIDATES:
        raw = values.get(name)
        if raw is None:
            continue
        candidate = str(raw).strip()
        if candidate and _is_postgres_url(candidate):
            return candidate, name
    return None, None


def present_database_env_names(environ: Mapping[str, str] | None = None) -> list[str]:
    """Names (never values) of present database-related variables, for health checks."""

    values = os.environ if environ is None else environ
    names: list[str] = []
    for name in POSTGRES_ENV_CANDIDATES:
        raw = values.get(name)
        if raw is not None and _is_postgres_url(str(raw)):
            names.append(name)
    return names


def cookie_secure(deployment_mode: str, environ: Mapping[str, str] | None = None) -> bool:
    values = os.environ if environ is None else environ
    explicit = values.get("ZHIGOU_COOKIE_SECURE")
    if explicit is not None and str(explicit).strip() != "":
        return env_bool("ZHIGOU_COOKIE_SECURE", False, values)
    return deployment_mode in {"prod", "production"} or bool(values.get("VERCEL"))


def trust_proxy(environ: Mapping[str, str] | None = None) -> bool:
    """Whether X-Forwarded-For may be trusted for client IP attribution.

    Self-hosted deployments default to the socket peer so clients cannot forge
    a fresh rate-limit bucket with an arbitrary header.  Vercel replaces the
    forwarding header at its edge, so it is trusted by default there.  Other
    reverse-proxy setups can opt in with ZHIGOU_TRUST_PROXY=true.
    """

    values = os.environ if environ is None else environ
    explicit = values.get("ZHIGOU_TRUST_PROXY")
    if explicit is not None and str(explicit).strip() != "":
        return env_bool("ZHIGOU_TRUST_PROXY", False, values)
    return bool(values.get("VERCEL"))


def session_days(environ: Mapping[str, str] | None = None) -> int:
    values = os.environ if environ is None else environ
    raw = values.get("ZHIGOU_SESSION_DAYS")
    if raw is None:
        return SESSION_DAYS_DEFAULT
    try:
        return max(1, min(int(str(raw).strip()), 365))
    except (TypeError, ValueError):
        return SESSION_DAYS_DEFAULT
