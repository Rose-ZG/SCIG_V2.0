from __future__ import annotations

import unittest
import threading
from datetime import timedelta

from zhi_engine.auth import (
    SESSION_COOKIE_NAME,
    AuthError,
    AuthService,
    extract_session_token,
    hash_password,
    hash_session_token,
    normalize_login_identifier,
    now_utc,
    validate_display_name,
    validate_email,
    validate_password,
    verify_password,
)
from zhi_engine.user_store import EphemeralUserStore


class AuthPrimitiveTests(unittest.TestCase):
    def test_password_hashing_is_salted_and_verifiable(self) -> None:
        first = hash_password("StrongPass123")
        second = hash_password("StrongPass123")
        self.assertTrue(first.startswith("scrypt$"))
        self.assertNotEqual(first, second)
        self.assertNotIn("StrongPass123", first)
        self.assertTrue(verify_password("StrongPass123", first))
        self.assertTrue(verify_password("StrongPass123", second))
        self.assertFalse(verify_password("WrongPass123", first))
        self.assertFalse(verify_password("StrongPass123", "scrypt$broken"))
        self.assertFalse(verify_password("StrongPass123", None))

    def test_validation_normalizes_and_rejects_bad_input(self) -> None:
        self.assertEqual(validate_email("  QA.User@Example.COM "), "qa.user@example.com")
        self.assertEqual(normalize_login_identifier(" Admin "), ("admin", "username"))
        self.assertEqual(
            normalize_login_identifier("  QA.User@Example.COM "),
            ("qa.user@example.com", "email"),
        )
        with self.assertRaises(AuthError) as context:
            validate_email("not-an-email")
        self.assertEqual(context.exception.code, "invalid_email")
        with self.assertRaises(AuthError) as context:
            normalize_login_identifier("bad email")
        self.assertEqual(context.exception.code, "invalid_identifier")

        self.assertEqual(validate_display_name("  林   知夏  "), "林 知夏")
        with self.assertRaises(AuthError) as context:
            validate_display_name("")
        self.assertEqual(context.exception.code, "invalid_name")
        with self.assertRaises(AuthError):
            validate_display_name("名" * 41)

        self.assertEqual(validate_password("Scig2026!"), "Scig2026!")
        for weak in ("short1", "allletters", "12345678", "A1" * 65):
            with self.subTest(weak=weak[:12]):
                with self.assertRaises(AuthError) as context:
                    validate_password(weak)
                self.assertEqual(context.exception.code, "invalid_password")

    def test_session_cookie_flags_and_parsing(self) -> None:
        service = AuthService(
            EphemeralUserStore(),
            database_mode="external",
            deployment_mode="production",
            persistent=True,
            cookie_secure=True,
        )
        cookie = service.session_cookie("token-value")
        self.assertIn(f"{SESSION_COOKIE_NAME}=token-value", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Secure", cookie)
        self.assertIn("Max-Age=2592000", cookie)
        cleared = service.clear_session_cookie()
        self.assertIn("Max-Age=0", cleared)
        self.assertIn("Secure", cleared)
        self.assertEqual(extract_session_token("a=1; scig_session=token-value; b=2"), "token-value")
        self.assertIsNone(extract_session_token("a=1"))
        self.assertIsNone(extract_session_token(""))
        self.assertIsNone(extract_session_token(None))


class AuthServiceFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = EphemeralUserStore()
        self.service = AuthService(
            self.store,
            database_mode="ephemeral",
            deployment_mode="test",
            persistent=False,
            cookie_secure=False,
        )
        self.email = "lin@example.test"
        self.password = "ScigPass2026!"

    def _register(self, email: str | None = None, password: str | None = None):
        return self.service.register(
            display_name="林知夏",
            email=email or self.email,
            password=password or self.password,
            ip="127.0.0.1",
            user_agent="unit-test",
        )

    def test_register_auto_login_stores_hashes_and_public_state(self) -> None:
        outcome = self._register()
        self.assertTrue(outcome.state["authenticated"])
        self.assertEqual(outcome.state["user"]["email"], self.email)
        self.assertEqual(outcome.state["user"]["display_name"], "林知夏")
        self.assertNotIn("password_hash", outcome.state["user"])
        self.assertFalse(outcome.state["persistent"])
        self.assertEqual(outcome.state["persistence"], "ephemeral")
        self.assertIsNotNone(outcome.token)
        stored = self.store.get_user_by_email(self.email)
        self.assertIsNotNone(stored)
        self.assertTrue(stored["password_hash"].startswith("scrypt$"))
        self.assertNotEqual(stored["password_hash"], self.password)
        session_hashes = list(self.store._sessions)
        self.assertEqual(session_hashes, [hash_session_token(outcome.token or "")])
        self.assertNotIn(outcome.token, session_hashes)
        self.assertEqual(self.service.session_state(outcome.token)["user"]["email"], self.email)

    def test_duplicate_registration_and_invalid_credentials(self) -> None:
        self._register()
        with self.assertRaises(AuthError) as context:
            self._register()
        self.assertEqual(context.exception.status, 409)
        self.assertEqual(context.exception.code, "email_taken")

        with self.assertRaises(AuthError) as context:
            self.service.login(email=self.email, password="WrongPass2026!", ip="127.0.0.1")
        self.assertEqual(context.exception.status, 401)
        self.assertEqual(context.exception.code, "invalid_credentials")
        with self.assertRaises(AuthError) as context:
            self.service.login(identifier="missing@example.test", password=self.password, ip="127.0.0.1")
        self.assertEqual(context.exception.status, 401)
        self.assertEqual(context.exception.message, "账号或密码不正确。")

        for field, kwargs, code in (
            ("display_name", {"display_name": "", "email": "new@example.test", "password": "ScigPass2026!"}, "invalid_name"),
            ("email", {"display_name": "新用户", "email": "bad-email", "password": "ScigPass2026!"}, "invalid_email"),
            ("password", {"display_name": "新用户", "email": "new@example.test", "password": "weak"}, "invalid_password"),
        ):
            with self.subTest(field=field):
                with self.assertRaises(AuthError) as context:
                    self.service.register(**kwargs)
                self.assertEqual(context.exception.code, code)
        self.assertEqual(self.service.session_state(None)["authenticated"], False)

    def test_rate_limit_resets_after_success(self) -> None:
        self._register()
        failure_ip = "10.0.0.8"
        for _ in range(4):
            with self.assertRaises(AuthError) as context:
                self.service.login(email=self.email, password="WrongPass2026!", ip=failure_ip)
            self.assertEqual(context.exception.status, 401)
        success = self.service.login(email=self.email, password=self.password, ip=failure_ip)
        self.assertTrue(success.state["authenticated"])
        for index in range(5):
            with self.subTest(attempt=index + 1):
                with self.assertRaises(AuthError) as context:
                    self.service.login(email=self.email, password="WrongPass2026!", ip=failure_ip)
                self.assertEqual(context.exception.status, 401)
        with self.assertRaises(AuthError) as context:
            self.service.login(email=self.email, password="WrongPass2026!", ip=failure_ip)
        self.assertEqual(context.exception.status, 429)
        self.assertEqual(context.exception.code, "too_many_attempts")
        events = [event["event"] for event in self.store.list_auth_events(email=self.email)]
        self.assertIn("login_success", events)
        self.assertIn("login_blocked", events)

    def test_logout_revokes_session_and_records_events(self) -> None:
        outcome = self._register()
        token = outcome.token or ""
        self.service.login(email=self.email, password=self.password, ip="127.0.0.1")
        logged_out = self.service.logout(token, ip="127.0.0.1")
        self.assertFalse(logged_out.state["authenticated"])
        self.assertFalse(self.service.session_state(token)["authenticated"])
        events = [event["event"] for event in self.store.list_auth_events(email=self.email)]
        self.assertIn("register", events)
        self.assertIn("login_success", events)
        self.assertIn("logout", events)

    def test_expired_session_is_rejected(self) -> None:
        outcome = self._register()
        token = outcome.token or ""
        token_hash = hash_session_token(token)
        with self.store.lock:
            self.store._sessions[token_hash]["expires_at"] = (
                now_utc() - timedelta(seconds=1)
            ).isoformat(timespec="seconds")
        self.assertFalse(self.service.session_state(token)["authenticated"])
        self.assertNotIn(token_hash, self.store._sessions)

    def test_concurrent_attempts_cannot_exceed_limit(self) -> None:
        self._register()
        barrier = threading.Barrier(10)
        results: list[int | str] = []
        result_lock = threading.Lock()

        def attempt() -> None:
            barrier.wait()
            try:
                self.service.login(
                    email=self.email,
                    password="WrongPass2026!",
                    ip="10.0.0.77",
                    user_agent="concurrency-test",
                )
                outcome: int | str = "unexpected-success"
            except AuthError as exc:
                outcome = exc.status
            with result_lock:
                results.append(outcome)

        threads = [threading.Thread(target=attempt) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(results.count(401), 5)
        self.assertEqual(results.count(429), 5)

    def _seed_admin(self, **overrides):
        settings = {
            "username": "admin",
            "email": "admin@scig.local",
            "display_name": "管理员",
        }
        settings.update(overrides)
        return self.service.ensure_admin_account(**settings)

    def test_seeded_admin_logs_in_by_username_or_email(self) -> None:
        admin = self._seed_admin()
        self.assertEqual(admin["role"], "admin")
        self.assertEqual(admin["username"], "admin")
        self.assertEqual(admin["display_name"], "管理员")
        self.assertTrue(admin["password_hash"].startswith("scrypt$"))

        by_username = self.service.login(identifier="admin", password="092421", ip="10.1.0.1")
        self.assertTrue(by_username.state["authenticated"])
        self.assertEqual(by_username.state["user"]["id"], admin["id"])
        self.assertEqual(by_username.state["user"]["username"], "admin")
        self.assertEqual(by_username.state["user"]["role"], "admin")
        self.assertEqual(by_username.state["user"]["display_name"], "管理员")
        self.assertNotIn("password_hash", by_username.state["user"])

        by_email = self.service.login(
            identifier="ADMIN@SCIG.LOCAL", password="092421", ip="10.1.0.2"
        )
        self.assertEqual(by_email.state["user"]["id"], admin["id"])
        by_casefold = self.service.login(identifier=" Admin ", password="092421", ip="10.1.0.3")
        self.assertEqual(by_casefold.state["user"]["id"], admin["id"])

        self.assertEqual(self.service.ensure_admin_account(
            username="admin",
            email="admin@scig.local",
            display_name="管理员",
        )["id"], admin["id"])
        with self.assertRaises(AuthError) as context:
            self.service.login(identifier="admin", password="WrongAdmin1!", ip="10.1.0.1")
        self.assertEqual(context.exception.status, 401)
        self.assertEqual(context.exception.message, "账号或密码不正确。")

    def test_admin_password_override_rotates_existing_seed(self) -> None:
        admin = self._seed_admin()
        overridden = self._seed_admin(password="AdminOverride2026!")
        self.assertEqual(overridden["id"], admin["id"])
        with self.assertRaises(AuthError):
            self.service.login(identifier="admin", password="092421", ip="10.1.1.2")
        ok = self.service.login(
            identifier="admin", password="AdminOverride2026!", ip="10.1.1.3"
        )
        self.assertTrue(ok.state["authenticated"])


if __name__ == "__main__":
    unittest.main()
