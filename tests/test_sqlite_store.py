from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from desktop.backend import build_desktop_runtime
from zhi_engine.auth import AuthService, now_utc
from zhi_engine.sqlite_store import SqliteConversationStore, SqliteUserStore


OFFLINE_DESKTOP_ENV = {
    "DEEPSEEK_API_KEY": "",
    "DEEPSEEK_BASE_URL": "",
    "DEEPSEEK_MODEL": "",
    "ZHIGOU_ADMIN_USERNAME": "",
    "ZHIGOU_ADMIN_PASSWORD": "",
    "ZHIGOU_ADMIN_EMAIL": "",
    "ZHIGOU_ADMIN_NAME": "",
}


class SqliteStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "desktop.sqlite3"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_runtime_persists_admin_login_sessions_and_regular_users(self) -> None:
        with patch.dict(os.environ, OFFLINE_DESKTOP_ENV):
            runtime = build_desktop_runtime(self.db_path)
            self.assertEqual(runtime.deployment_mode, "desktop")
            self.assertEqual(runtime.database_mode, "sqlite")
            self.assertTrue(runtime.auth.persistent)
            self.assertFalse(runtime.deepseek.enabled)

            admin = runtime.auth.login(identifier="admin", password="092421", ip="127.0.0.1")
            self.assertTrue(admin.state["authenticated"])
            self.assertEqual(admin.state["user"]["username"], "admin")
            self.assertEqual(admin.state["user"]["role"], "admin")
            self.assertEqual(admin.state["user"]["display_name"], "管理员")
            token = admin.token or ""

            # A fresh store/service over the same SQLite file sees the session
            # and the preseeded administrator without relying on process memory.
            user_store = SqliteUserStore(self.db_path)
            auth_after_restart = AuthService(
                user_store,
                database_mode="sqlite",
                deployment_mode="desktop",
                persistent=True,
                cookie_secure=False,
            )
            restored = auth_after_restart.session_state(token)
            self.assertTrue(restored["authenticated"])
            self.assertEqual(restored["user"]["username"], "admin")

            registered = auth_after_restart.register(
                display_name="离线用户",
                email="offline@example.test",
                password="OfflineUser2026!",
                ip="127.0.0.1",
            )
            self.assertTrue(registered.state["authenticated"])
            self.assertIsNone(registered.state["user"]["username"])
            self.assertEqual(registered.state["user"]["role"], "member")

            # Re-open yet another store instance and log in normally.
            relogin = auth_after_restart.login(
                identifier="offline@example.test",
                password="OfflineUser2026!",
                ip="127.0.0.1",
            )
            self.assertTrue(relogin.state["authenticated"])
            with closing(sqlite3.connect(self.db_path)) as conn:
                users = conn.execute("SELECT username, role FROM users ORDER BY role").fetchall()
            self.assertIn(("admin", "admin"), users)
            self.assertIn((None, "member"), users)

    def test_conversation_analysis_and_report_records_survive_new_store(self) -> None:
        store = SqliteConversationStore(self.db_path)
        store.record_analysis(
            source="manual",
            dataset={"data": [{"temperature": 40, "conversion": 0.2}]},
            result={"summary": {"abstained": True}},
            conversation_id=None,
        )
        store.record_report(
            title="桌面报告",
            result={"summary": {"abstained": True}},
            report_format="docx",
            conversation_id=None,
        )
        conversation = store.append_messages(
            "conv-desktop",
            {"role": "user", "content": "解释拒答原因", "time": "2026-12-29T13:00:00+08:00"},
            {"role": "assistant", "content": "这是本地规则回答。", "time": "2026-12-29T13:00:01+08:00"},
            plan="专业版",
            theme="paper",
        )
        self.assertEqual(conversation["title"], "解释拒答原因")
        self.assertEqual(conversation["theme"], "paper")
        self.assertEqual([m["role"] for m in conversation["messages"]], ["user", "assistant"])
        self.assertEqual(conversation["messages"][1]["content"], "这是本地规则回答。")

        reopened = SqliteConversationStore(self.db_path)
        listed = reopened.list_conversations()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["id"], "conv-desktop")
        self.assertEqual(listed[0]["preview"], "这是本地规则回答。")
        fetched = reopened.get_conversation("conv-desktop")
        self.assertIsNotNone(fetched)
        self.assertEqual(len(fetched["messages"]), 2)
        with closing(sqlite3.connect(self.db_path)) as conn:
            counts = {
                table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("analysis_runs", "reports", "messages")
            }
        self.assertEqual(counts, {"analysis_runs": 1, "reports": 1, "messages": 2})

    def test_sqlite_login_reservation_is_atomic(self) -> None:
        store = SqliteUserStore(self.db_path)
        since = now_utc() - timedelta(minutes=10)
        barrier = threading.Barrier(10)
        results: list[bool] = []
        results_lock = threading.Lock()

        def attempt() -> None:
            barrier.wait()
            allowed = store.reserve_login_attempt(
                email="race@example.test",
                ip="10.4.0.1",
                since=since,
                max_attempts=5,
                user_agent="sqlite-concurrency-test",
            )
            with results_lock:
                results.append(allowed)

        threads = [threading.Thread(target=attempt) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(results.count(True), 5)
        self.assertEqual(results.count(False), 5)

        store.record_auth_event(
            event="login_success",
            email="race@example.test",
            ip="10.4.0.1",
        )
        # Success resets the bucket: a fresh attempt must be allowed again.
        self.assertTrue(
            store.reserve_login_attempt(
                email="race@example.test",
                ip="10.4.0.1",
                since=since,
                max_attempts=5,
                user_agent="sqlite-concurrency-test",
            )
        )


if __name__ == "__main__":
    unittest.main()
