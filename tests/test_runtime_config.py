from __future__ import annotations

import unittest

from zhi_engine.runtime_config import (
    admin_seed_settings,
    cookie_secure,
    env_bool,
    present_database_env_names,
    resolve_database_url,
    session_days,
    trust_proxy,
)


class RuntimeConfigTests(unittest.TestCase):
    def test_database_url_precedence_and_managed_aliases(self) -> None:
        env = {
            "ZHIGOU_DATABASE_URL": "postgresql://explicit:secret@db.example/scig",
            "POSTGRES_URL": "postgresql://managed:secret@db.example/managed",
        }
        url, source = resolve_database_url(env)
        self.assertEqual(url, env["ZHIGOU_DATABASE_URL"])
        self.assertEqual(source, "ZHIGOU_DATABASE_URL")

        # The explicit variable may be blank; then managed aliases take over.
        env = {
            "ZHIGOU_DATABASE_URL": "  ",
            "POSTGRES_URL_NON_POOLING": "",
            "POSTGRES_URL": "postgres://managed:secret@db.example/managed",
        }
        url, source = resolve_database_url(env)
        self.assertEqual(url, env["POSTGRES_URL"])
        self.assertEqual(source, "POSTGRES_URL")

        env = {"DATABASE_URL": "postgresql://generic:secret@db.example/generic"}
        self.assertEqual(
            resolve_database_url(env),
            ("postgresql://generic:secret@db.example/generic", "DATABASE_URL"),
        )

    def test_database_url_rejects_non_postgres_schemes(self) -> None:
        env = {
            "ZHIGOU_DATABASE_URL": "mysql://user:pass@db.example/app",
            "POSTGRES_URL": "redis://cache.example/0",
            "DATABASE_URL": "postgresql://fallback:secret@db.example/app",
        }
        self.assertEqual(
            resolve_database_url(env),
            ("postgresql://fallback:secret@db.example/app", "DATABASE_URL"),
        )
        self.assertEqual(resolve_database_url({"ZHIGOU_DATABASE_URL": "sqlite:///app.db"}), (None, None))
        self.assertEqual(resolve_database_url({}), (None, None))
        self.assertEqual(present_database_env_names(env), ["DATABASE_URL"])
        self.assertEqual(present_database_env_names({}), [])

    def test_cookie_secure_defaults_and_explicit_override(self) -> None:
        self.assertTrue(cookie_secure("production", {}))
        self.assertTrue(cookie_secure("development", {"VERCEL": "1"}))
        self.assertFalse(cookie_secure("development", {}))
        self.assertFalse(cookie_secure("production", {"ZHIGOU_COOKIE_SECURE": "false"}))
        self.assertTrue(cookie_secure("development", {"ZHIGOU_COOKIE_SECURE": "1"}))
        # Blank dashboard values must not silently disable Secure.
        self.assertTrue(cookie_secure("production", {"ZHIGOU_COOKIE_SECURE": ""}))
        self.assertTrue(cookie_secure("development", {"VERCEL": "1", "ZHIGOU_COOKIE_SECURE": "  "}))

    def test_env_flag_and_session_days(self) -> None:
        self.assertTrue(env_bool("FLAG", False, {"FLAG": "YES"}))
        self.assertFalse(env_bool("FLAG", True, {"FLAG": "0"}))
        self.assertTrue(env_bool("FLAG", True, {}))
        self.assertTrue(env_bool("FLAG", True, {"FLAG": ""}))
        self.assertFalse(env_bool("FLAG", False, {"FLAG": "   "}))
        self.assertEqual(session_days({}), 30)
        self.assertEqual(session_days({"ZHIGOU_SESSION_DAYS": "14"}), 14)
        self.assertEqual(session_days({"ZHIGOU_SESSION_DAYS": "0"}), 1)
        self.assertEqual(session_days({"ZHIGOU_SESSION_DAYS": "999"}), 365)
        self.assertEqual(session_days({"ZHIGOU_SESSION_DAYS": "not-a-number"}), 30)

    def test_trusted_proxy_defaults_and_explicit_override(self) -> None:
        self.assertFalse(trust_proxy({}))
        self.assertTrue(trust_proxy({"VERCEL": "1"}))
        self.assertFalse(trust_proxy({"VERCEL": "1", "ZHIGOU_TRUST_PROXY": "false"}))
        self.assertTrue(trust_proxy({"ZHIGOU_TRUST_PROXY": "true"}))
        self.assertFalse(trust_proxy({"ZHIGOU_TRUST_PROXY": ""}))

    def test_admin_seed_settings_defaults_and_overrides(self) -> None:
        defaults = admin_seed_settings({})
        self.assertEqual(
            defaults,
            {
                "username": "admin",
                "email": "admin@scig.local",
                "display_name": "管理员",
                "password": None,
            },
        )
        custom = admin_seed_settings(
            {
                "ZHIGOU_ADMIN_USERNAME": " RootAdmin ",
                "ZHIGOU_ADMIN_EMAIL": " Root@Example.Test ",
                "ZHIGOU_ADMIN_NAME": " 系统管理员 ",
                "ZHIGOU_ADMIN_PASSWORD": " Use-A-Real-Strong-Password-123! ",
            }
        )
        self.assertEqual(custom["username"], "rootadmin")
        self.assertEqual(custom["email"], "root@example.test")
        self.assertEqual(custom["display_name"], "系统管理员")
        self.assertEqual(custom["password"], " Use-A-Real-Strong-Password-123! ")
        blank = admin_seed_settings(
            {
                "ZHIGOU_ADMIN_USERNAME": "",
                "ZHIGOU_ADMIN_EMAIL": " ",
                "ZHIGOU_ADMIN_NAME": "",
                "ZHIGOU_ADMIN_PASSWORD": "  ",
            }
        )
        self.assertEqual(blank, defaults)


if __name__ == "__main__":
    unittest.main()
