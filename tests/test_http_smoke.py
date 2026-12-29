from __future__ import annotations

import json
import asyncio
import http.cookiejar
import os
import re
import threading
import unittest
import urllib.error
import urllib.request
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from app import AppHandler, ZhigouServer
import backend.server as fastapi_server
from backend.server import bootstrap as fastapi_bootstrap
from zhi_engine.auth import AuthService
from zhi_engine.user_store import EphemeralUserStore


OFFLINE_AUTH_ENV = {
    "ZHIGOU_ENV": "test",
    "ZHIGOU_COOKIE_SECURE": "false",
    "ZHIGOU_DATABASE_URL": "",
    "POSTGRES_URL_NON_POOLING": "",
    "POSTGRES_URL": "",
    "DATABASE_URL": "",
    "NEON_DATABASE_URL": "",
    "SUPABASE_DATABASE_URL": "",
    "PGDATABASE_URL": "",
    "ZHIGOU_REQUIRE_EXTERNAL_DB": "false",
    "ZHIGOU_REQUIRE_DEEPSEEK": "false",
    "DEEPSEEK_API_KEY": "",
    "ZHIGOU_ADMIN_USERNAME": "",
    "ZHIGOU_ADMIN_PASSWORD": "",
    "ZHIGOU_ADMIN_EMAIL": "",
    "ZHIGOU_ADMIN_NAME": "",
}


class _FakeStore:
    def __init__(self) -> None:
        self.analysis_count = 0
        self.report_count = 0

    def list_conversations(self):
        return []

    def get_conversation(self, _conversation_id):
        return None

    def record_analysis(self, **_kwargs):
        self.analysis_count += 1

    def record_report(self, **_kwargs):
        self.report_count += 1


class _FakeDeepSeek:
    enabled = False

    def public_state(self, **extra):
        return {"enabled": False, **extra}


class _JsonRequest:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    async def body(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class _AuthRequest(_JsonRequest):
    def __init__(
        self,
        payload: dict | None = None,
        *,
        headers: dict[str, str] | None = None,
        cookies: dict[str, str] | None = None,
        client_host: str = "127.0.0.1",
    ) -> None:
        super().__init__(payload or {})
        self.headers = {str(key).lower(): value for key, value in (headers or {}).items()}
        self.cookies = dict(cookies or {})
        self.client = SimpleNamespace(host=client_host)


class HttpSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = _FakeStore()
        cls.auth = AuthService(
            EphemeralUserStore(),
            database_mode="fake",
            deployment_mode="test",
            persistent=False,
            cookie_secure=False,
        )
        cls.auth.ensure_admin_account(
            username="admin",
            email="admin@scig.local",
            display_name="管理员",
        )
        runtime = SimpleNamespace(
            store=cls.store,
            auth=cls.auth,
            deepseek=_FakeDeepSeek(),
            deployment_mode="test",
            database_mode="fake",
            database_source="fake",
        )
        cls.server = ZhigouServer(("127.0.0.1", 0), AppHandler, runtime)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address
        cls.base_url = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_bootstrap_endpoint(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/bootstrap", timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["deployment_mode"], "test")
        self.assertIn("hypothesis_ranking", payload)
        scenarios = payload["demo_scenarios"]
        self.assertEqual(len(scenarios), 33)
        self.assertEqual(
            {scenario["id"] for scenario in scenarios if scenario.get("quick")},
            {"evidence-gap", "evidence-closed", "anomaly-review"},
        )
        self.assertTrue(
            {
                "thermoelectric-anneal",
                "thermoelectric-selenization",
                "half-heusler-anneal",
                "snse-sintering",
                "bi2te3-zone-melting",
            }.issubset({scenario["id"] for scenario in scenarios})
        )
        case_library = payload["case_library"]
        self.assertEqual(case_library["total"], 33)
        self.assertEqual(case_library["library"], 30)
        self.assertEqual(len(case_library["categories"]), 8)

    def test_scenarios_catalog_and_detail_endpoints(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/scenarios", timeout=10) as response:
            catalog = json.loads(response.read().decode("utf-8"))
        self.assertEqual(catalog["total"], 33)
        self.assertEqual(catalog["quick"], 3)
        self.assertEqual(catalog["library"], 30)
        self.assertEqual(
            {item["name"]: item["count"] for item in catalog["categories"]},
            {
                "核心演示": 3,
                "化学催化": 5,
                "化学工艺": 3,
                "材料合成": 7,
                "热电材料": 5,
                "能源材料": 6,
                "环境化学": 2,
                "高分子材料": 2,
            },
        )
        self.assertNotIn("dataset", catalog["scenarios"][0])
        with urllib.request.urlopen(f"{self.base_url}/api/scenarios/sulfide-electrolyte", timeout=10) as response:
            detail = json.loads(response.read().decode("utf-8"))
        self.assertEqual(detail["id"], "sulfide-electrolyte")
        self.assertEqual(detail["category"], "能源材料")
        self.assertEqual(len(detail["dataset"]["data"]), 11)
        self.assertIn("uncertainty", detail["dataset"]["data"][0])
        with self.assertRaises(urllib.error.HTTPError) as context:
            urllib.request.urlopen(f"{self.base_url}/api/scenarios/not-a-case", timeout=10)
        self.assertEqual(context.exception.code, 404)

    def test_health_endpoint(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/api/health", timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "zhigou-engine")
        self.assertEqual(payload["deployment_mode"], "test")
        self.assertFalse(payload["auth_persistence"])

    def _post_json(self, opener, path: str, payload: dict) -> tuple[int, dict, object]:
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(request, timeout=15) as response:
            return response.status, response.headers, json.loads(response.read().decode("utf-8"))

    def test_auth_registration_session_and_logout(self) -> None:
        email = f"smoke.{uuid.uuid4().hex[:8]}@example.test"
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        status, headers, payload = self._post_json(
            opener,
            "/api/auth/register",
            {"display_name": "冒烟测试", "email": email, "password": "ScigSmoke2026!"},
        )
        self.assertEqual(status, 201)
        self.assertTrue(payload["authenticated"])
        self.assertEqual(payload["user"]["email"], email)
        self.assertEqual(payload["user"]["display_name"], "冒烟测试")
        self.assertFalse(payload["persistent"])
        self.assertNotIn("password", json.dumps(payload, ensure_ascii=False).lower())
        self.assertNotIn("password_hash", json.dumps(payload, ensure_ascii=False))
        cookie = str(headers.get("Set-Cookie", ""))
        self.assertIn("scig_session=", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Max-Age=2592000", cookie)
        self.assertEqual(headers.get("Cache-Control"), "no-store")

        with opener.open(f"{self.base_url}/api/auth/session", timeout=15) as response:
            session = json.loads(response.read().decode("utf-8"))
        self.assertTrue(session["authenticated"])
        self.assertEqual(session["user"]["id"], payload["user"]["id"])

        status, headers, payload = self._post_json(opener, "/api/auth/logout", {})
        self.assertEqual(status, 200)
        self.assertFalse(payload["authenticated"])
        self.assertIsNone(payload["user"])
        self.assertIn("Max-Age=0", str(headers.get("Set-Cookie", "")))
        with opener.open(f"{self.base_url}/api/auth/session", timeout=15) as response:
            session = json.loads(response.read().decode("utf-8"))
        self.assertFalse(session["authenticated"])

    def test_local_seeded_admin_login_by_username(self) -> None:
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        status, headers, payload = self._post_json(
            opener,
            "/api/auth/login",
            {"identifier": "admin", "password": "092421"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(payload["authenticated"])
        self.assertEqual(payload["user"]["username"], "admin")
        self.assertEqual(payload["user"]["role"], "admin")
        self.assertEqual(payload["user"]["display_name"], "管理员")
        self.assertNotIn("password_hash", payload["user"])
        self.assertIn("scig_session=", str(headers.get("Set-Cookie", "")))

        with opener.open(f"{self.base_url}/api/auth/session", timeout=15) as response:
            session = json.loads(response.read().decode("utf-8"))
        self.assertTrue(session["authenticated"])
        self.assertEqual(session["user"]["username"], "admin")

        status, headers, payload = self._post_json(opener, "/api/auth/logout", {})
        self.assertEqual(status, 200)
        self.assertFalse(payload["authenticated"])

    def test_auth_login_validation_duplicate_and_errors(self) -> None:
        email = f"smoke.{uuid.uuid4().hex[:8]}@example.test"
        password = "ScigSmoke2026!"
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self._post_json(opener, "/api/auth/register", {"display_name": "登录测试", "email": email, "password": password})
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

        with self.assertRaises(urllib.error.HTTPError) as context:
            self._post_json(opener, "/api/auth/login", {"identifier": email, "password": "WrongPass2026!"})
        self.assertEqual(context.exception.code, 401)
        error = json.loads(context.exception.read().decode("utf-8"))
        self.assertEqual(error["error"], "账号或密码不正确。")
        self.assertEqual(error["code"], "invalid_credentials")

        status, headers, payload = self._post_json(
            opener,
            "/api/auth/login",
            {"identifier": email.upper(), "password": password},
        )
        self.assertEqual(status, 200)
        self.assertTrue(payload["authenticated"])
        self.assertEqual(payload["user"]["email"], email)
        self.assertIn("scig_session=", str(headers.get("Set-Cookie", "")))

        with self.assertRaises(urllib.error.HTTPError) as context:
            self._post_json(
                opener,
                "/api/auth/register",
                {"display_name": "重复邮箱", "email": email, "password": password},
            )
        self.assertEqual(context.exception.code, 409)
        self.assertEqual(json.loads(context.exception.read().decode("utf-8"))["code"], "email_taken")

        with self.assertRaises(urllib.error.HTTPError) as context:
            self._post_json(
                opener,
                "/api/auth/register",
                {"display_name": "弱密码", "email": f"weak.{uuid.uuid4().hex[:8]}@example.test", "password": "short"},
            )
        self.assertEqual(context.exception.code, 400)
        self.assertEqual(json.loads(context.exception.read().decode("utf-8"))["code"], "invalid_password")

        with self.assertRaises(urllib.error.HTTPError) as context:
            self._post_json(opener, "/api/auth/login", {"identifier": "not-an-email@", "password": password})
        self.assertEqual(context.exception.code, 400)
        self.assertEqual(json.loads(context.exception.read().decode("utf-8"))["code"], "invalid_email")

        request = urllib.request.Request(
            f"{self.base_url}/api/auth/login",
            data=json.dumps({"identifier": email, "password": password}).encode("utf-8"),
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as context:
            opener.open(request, timeout=15)
        self.assertEqual(context.exception.code, 415)
        self.assertEqual(
            json.loads(context.exception.read().decode("utf-8"))["code"],
            "unsupported_media_type",
        )

    def test_interpret_endpoint_falls_back_without_llm(self) -> None:
        request = urllib.request.Request(
            f"{self.base_url}/api/interpret",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["source"], "local")
        self.assertIn("note_title", payload)
        self.assertIn("experiment_reason", payload)
        self.assertIn("39.8%", payload["note"])

    def test_analyze_endpoint(self) -> None:
        body = json.dumps(
            {
                "dataset": {
                    "data": [
                        {"temperature": 40, "conversion": 0.16},
                        {"temperature": 60, "conversion": 0.28},
                        {"temperature": 80, "conversion": 0.41},
                        {"temperature": 100, "conversion": 0.54},
                        {"temperature": 120, "conversion": 0.64},
                        {"temperature": 140, "conversion": 0.71},
                    ],
                    "config": {"bootstrap_samples": 12, "symbolic_candidate_limit": 3},
                }
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/api/analyze",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertIn("evidence_gates", payload)
        self.assertIn("experiment_design", payload)
        self.assertGreaterEqual(self.store.analysis_count, 1)

    def test_fastapi_bootstrap_has_the_same_decision_capabilities(self) -> None:
        payload = asyncio.run(fastapi_bootstrap())
        self.assertIn("evidence_gates", payload)
        self.assertIn("open_set_decision", payload)
        self.assertIn("experiment_design", payload)
        self.assertEqual(len(payload["demo_scenarios"]), 33)
        self.assertEqual(payload["case_library"]["total"], 33)
        self.assertEqual(payload["case_library"]["library"], 30)

    def test_fastapi_scenario_catalog_and_detail(self) -> None:
        catalog = json.loads(asyncio.run(fastapi_server.scenarios()).body.decode("utf-8"))
        self.assertEqual(catalog["total"], 33)
        self.assertEqual(catalog["categories"][0]["name"], "核心演示")
        detail = json.loads(asyncio.run(fastapi_server.scenario("bi2te3-zone-melting")).body.decode("utf-8"))
        self.assertEqual(detail["title"], "Bi₂Te₃ 晶体 · 区熔退火")
        self.assertEqual(len(detail["dataset"]["data"]), 11)

    def test_fastapi_auth_registration_session_and_logout(self) -> None:
        email = f"fastapi.{uuid.uuid4().hex[:8]}@example.test"
        previous_runtime = fastapi_server._runtime
        try:
            with patch.dict(os.environ, OFFLINE_AUTH_ENV):
                fastapi_server._runtime = None
                register = asyncio.run(
                    fastapi_server.auth_register(
                        _AuthRequest(
                            {"display_name": "接口测试", "email": email, "password": "ScigFast2026!"},
                            headers={"user-agent": "smoke-test", "content-type": "application/json"},
                        )
                    )
                )
                self.assertEqual(register.status_code, 201)
                registered = json.loads(register.body.decode("utf-8"))
                self.assertTrue(registered["authenticated"])
                self.assertEqual(registered["user"]["email"], email)
                self.assertFalse(registered["persistent"])
                self.assertEqual(register.headers.get("cache-control"), "no-store")
                set_cookie = str(register.headers.get("set-cookie", ""))
                match = re.search(r"scig_session=([^;]+)", set_cookie)
                self.assertIsNotNone(match)
                self.assertIn("HttpOnly", set_cookie)
                self.assertIn("SameSite=Lax", set_cookie)
                self.assertIn("Max-Age=2592000", set_cookie)
                token = match.group(1)

                session = asyncio.run(
                    fastapi_server.auth_session(_AuthRequest(cookies={"scig_session": token}))
                )
                session_payload = json.loads(session.body.decode("utf-8"))
                self.assertTrue(session_payload["authenticated"])
                self.assertEqual(session_payload["user"]["id"], registered["user"]["id"])

                logout = asyncio.run(
                    fastapi_server.auth_logout(
                        _AuthRequest(
                            cookies={"scig_session": token},
                            headers={"content-type": "application/json"},
                        )
                    )
                )
                logout_payload = json.loads(logout.body.decode("utf-8"))
                self.assertFalse(logout_payload["authenticated"])
                self.assertIn("Max-Age=0", str(logout.headers.get("set-cookie", "")))

                session = asyncio.run(
                    fastapi_server.auth_session(_AuthRequest(cookies={"scig_session": token}))
                )
                self.assertFalse(json.loads(session.body.decode("utf-8"))["authenticated"])

                duplicate = asyncio.run(
                    fastapi_server.auth_register(
                        _AuthRequest(
                            {"display_name": "重复邮箱", "email": email, "password": "ScigFast2026!"},
                            headers={"content-type": "application/json"},
                        )
                    )
                )
                self.assertEqual(duplicate.status_code, 409)
                self.assertEqual(json.loads(duplicate.body.decode("utf-8"))["code"], "email_taken")
                self.assertEqual(duplicate.headers.get("cache-control"), "no-store")
                self.assertEqual(duplicate.headers.get("vary"), "Cookie")

                wrong_type = asyncio.run(
                    fastapi_server.auth_login(
                        _AuthRequest(
                            {"email": email, "password": "ScigFast2026!"},
                            headers={"content-type": "text/plain"},
                        )
                    )
                )
                self.assertEqual(wrong_type.status_code, 415)
                self.assertEqual(
                    json.loads(wrong_type.body.decode("utf-8"))["code"],
                    "unsupported_media_type",
                )
                self.assertEqual(wrong_type.headers.get("cache-control"), "no-store")

                admin_login = asyncio.run(
                    fastapi_server.auth_login(
                        _AuthRequest(
                            {"identifier": "admin", "password": "092421"},
                            headers={"content-type": "application/json"},
                        )
                    )
                )
                self.assertEqual(admin_login.status_code, 200)
                admin_payload = json.loads(admin_login.body.decode("utf-8"))
                self.assertTrue(admin_payload["authenticated"])
                self.assertEqual(admin_payload["user"]["username"], "admin")
                self.assertEqual(admin_payload["user"]["role"], "admin")
                self.assertEqual(admin_payload["user"]["display_name"], "管理员")
        finally:
            fastapi_server._runtime = previous_runtime

    def test_client_ip_only_trusts_forwarded_header_when_enabled(self) -> None:
        request = _AuthRequest(
            headers={"x-forwarded-for": "203.0.113.9, 10.0.0.2"},
            client_host="127.0.0.1",
        )
        with patch.dict(os.environ, {"ZHIGOU_TRUST_PROXY": "false", "VERCEL": ""}):
            self.assertEqual(fastapi_server._client_ip(request), "127.0.0.1")
        with patch.dict(os.environ, {"ZHIGOU_TRUST_PROXY": "true", "VERCEL": ""}):
            self.assertEqual(fastapi_server._client_ip(request), "203.0.113.9")
        with patch.dict(os.environ, {"ZHIGOU_TRUST_PROXY": "", "VERCEL": "1"}):
            self.assertEqual(fastapi_server._client_ip(request), "203.0.113.9")

    def test_fastapi_analysis_works_without_external_database(self) -> None:
        dataset = {
            "data": [
                {"temperature": 40, "conversion": 0.16},
                {"temperature": 60, "conversion": 0.28},
                {"temperature": 80, "conversion": 0.41},
                {"temperature": 100, "conversion": 0.54},
            ],
            "config": {"bootstrap_samples": 12, "symbolic_candidate_limit": 2},
        }
        previous_runtime = fastapi_server._runtime
        try:
            with patch.dict(
                os.environ,
                {
                    "ZHIGOU_DATABASE_URL": "",
                    "ZHIGOU_REQUIRE_EXTERNAL_DB": "false",
                    "ZHIGOU_REQUIRE_DEEPSEEK": "false",
                    "DEEPSEEK_API_KEY": "",
                },
            ):
                fastapi_server._runtime = None
                response = asyncio.run(fastapi_server.analyze(_JsonRequest({"dataset": dataset})))
                payload = json.loads(response.body.decode("utf-8"))
                self.assertEqual(payload["summary"]["sample_count"], 4)
                self.assertEqual(fastapi_server._get_runtime().database_mode, "ephemeral")
        finally:
            fastapi_server._runtime = previous_runtime

    def test_fastapi_chat_keeps_working_in_ephemeral_mode(self) -> None:
        previous_runtime = fastapi_server._runtime
        try:
            with patch.dict(
                os.environ,
                {
                    "ZHIGOU_DATABASE_URL": "",
                    "ZHIGOU_REQUIRE_EXTERNAL_DB": "false",
                    "ZHIGOU_REQUIRE_DEEPSEEK": "false",
                    "DEEPSEEK_API_KEY": "",
                },
            ):
                fastapi_server._runtime = None
                response = asyncio.run(
                    fastapi_server.chat(
                        _JsonRequest(
                            {
                                "message": "解释当前拟合模型",
                                "history": [{"role": "user", "content": "先分析示例数据"}],
                            }
                        )
                    )
                )
                payload = json.loads(response.body.decode("utf-8"))
                self.assertEqual(payload["llm"]["mode"], "local_fallback")
                self.assertGreaterEqual(len(payload["conversation"]["messages"]), 3)
        finally:
            fastapi_server._runtime = previous_runtime

    def test_fastapi_docx_report_returns_binary(self) -> None:
        previous_runtime = fastapi_server._runtime
        try:
            with patch.dict(
                os.environ,
                {
                    "ZHIGOU_DATABASE_URL": "",
                    "ZHIGOU_REQUIRE_EXTERNAL_DB": "false",
                    "ZHIGOU_REQUIRE_DEEPSEEK": "false",
                    "DEEPSEEK_API_KEY": "",
                },
            ):
                fastapi_server._runtime = None
                response = asyncio.run(
                    fastapi_server.report(
                        _JsonRequest(
                            {
                                "dataset": {
                                    "data": [
                                        {"temperature": 40, "conversion": 0.16},
                                        {"temperature": 60, "conversion": 0.28},
                                        {"temperature": 80, "conversion": 0.41},
                                        {"temperature": 100, "conversion": 0.54},
                                    ],
                                    "config": {"bootstrap_samples": 12, "symbolic_candidate_limit": 2},
                                },
                                "format": "docx",
                            }
                        )
                    )
                )
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.body.startswith(b"PK"))
        finally:
            fastapi_server._runtime = previous_runtime

    def test_fastapi_interpret_falls_back_without_deepseek(self) -> None:
        previous_runtime = fastapi_server._runtime
        try:
            with patch.dict(
                os.environ,
                {
                    "ZHIGOU_DATABASE_URL": "",
                    "ZHIGOU_REQUIRE_EXTERNAL_DB": "false",
                    "ZHIGOU_REQUIRE_DEEPSEEK": "false",
                    "DEEPSEEK_API_KEY": "",
                },
            ):
                fastapi_server._runtime = None
                response = asyncio.run(fastapi_server.interpret(_JsonRequest({})))
                payload = json.loads(response.body.decode("utf-8"))
                self.assertEqual(payload["source"], "local")
                self.assertIn("note_title", payload)
                self.assertIn("experiment_reason", payload)
        finally:
            fastapi_server._runtime = previous_runtime

    def test_ui_shell_exposes_cover_theme_controls_and_no_icon_font(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=10) as response:
            html = response.read().decode("utf-8")
        with urllib.request.urlopen(f"{self.base_url}/app.js", timeout=10) as response:
            script = response.read().decode("utf-8")
        for marker in ("coverScreen", "engineBadge", "enterWorkbenchBtn", "data-theme-switch", "theme.css"):
            self.assertIn(marker, html)
        for marker in (
            'id="homeCoverBtn"',
            'id="copyFormulaBtn"',
            'id="recentWindow"',
            'class="sidebar-meta-row"',
            'id="libraryFilters"',
            'id="libraryLead"',
            'id="authDialog"',
            'id="authTabs"',
            'id="loginForm"',
            'id="registerForm"',
            '邮箱 / 管理员账号',
            'name="identifier"',
            'id="accountBtn"',
            'id="accountDialog"',
            'id="coverAccountBtn"',
            'id="engineStatusDetail" class="sr-only"',
        ):
            self.assertIn(marker, html)
        for theme in ('"paper"', '"blueprint"', '"graphite"', '"specimen"'):
            self.assertIn(theme, script)
        self.assertNotIn("data-icon", html)
        self.assertNotIn("data-icon", script)
        self.assertNotIn("const ICONS", script)

    def test_ui_cleanup_removed_decorative_microcopy(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=10) as response:
            html = response.read().decode("utf-8")
        for marker in (
            'id="coverSkipBtn"',
            'class="cover-kicker"',
            'class="cover-subline"',
            'class="cover-capabilities"',
            'class="cover-footnote"',
            'class="badge-hint"',
            'class="cover-figure"',
            'class="cover-meta"',
            'id="briefSceneLabel"',
            'id="briefUpdatedAt"',
            'id="briefHash"',
            'class="section-desc"',
            'class="block-subtitle"',
            'class="panel-subtitle"',
            'class="workspace-card"',
            'class="page-footer"',
            "合成演示数据，不构成真实实验结论",
        ):
            self.assertNotIn(marker, html)

    def test_ui_sidebar_directory_navigation_and_active_state_contract(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=10) as response:
            html = response.read().decode("utf-8")
        with urllib.request.urlopen(f"{self.base_url}/app.js", timeout=10) as response:
            script = response.read().decode("utf-8")
        with urllib.request.urlopen(f"{self.base_url}/styles.css", timeout=10) as response:
            styles = response.read().decode("utf-8")
        self.assertIn('class="side-nav-head"', html)
        self.assertIn('class="side-nav-divider"', html)
        self.assertIn('aria-current="location"', html)
        for index, section in enumerate(("brief", "evidence", "chartPanel", "details"), start=1):
            self.assertIn(f'data-section-link="{section}"', html)
            self.assertIn(f'aria-hidden="true">{index:02d}</span>', html)
        self.assertIn("function setActiveSection", script)
        self.assertIn("function scrollToSection", script)
        self.assertIn("navPinned", script)
        self.assertIn('setAttribute("aria-current", "location")', script)
        self.assertIn(".side-link-index", styles)

    def test_theme_stylesheet_defines_materials_motion_and_reduced_motion(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/styles.css", timeout=10) as response:
            tokens = response.read().decode("utf-8")
        with urllib.request.urlopen(f"{self.base_url}/theme.css", timeout=10) as response:
            css = response.read().decode("utf-8")
        for theme in ("blueprint", "graphite", "specimen"):
            self.assertIn(f':root[data-theme="{theme}"]', tokens)
        for marker in (
            "@property --flow-angle",
            "backdrop-filter",
            "data-tilt",
            "#goo-small",
            "fusion-burst",
            ".cover-screen",
            ".goo-drop",
            "prefers-reduced-motion",
        ):
            self.assertIn(marker, css)

    def test_cover_badge_assets_are_served_as_transparent_webp(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=10) as response:
            html = response.read().decode("utf-8")
        self.assertIn("/assets/logo-badge.webp", html)
        for name in ("logo-badge.webp", "logo-mark.webp"):
            with urllib.request.urlopen(f"{self.base_url}/assets/{name}", timeout=10) as response:
                content_type = response.headers.get_content_type()
                body = response.read()
            self.assertEqual(content_type, "image/webp")
            self.assertEqual(body[:4], b"RIFF")
            self.assertEqual(body[8:12], b"WEBP")
            self.assertIn(b"ALPH", body)
            self.assertGreater(len(body), 8000)


if __name__ == "__main__":
    unittest.main()
