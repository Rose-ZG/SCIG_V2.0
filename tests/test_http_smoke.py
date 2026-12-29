from __future__ import annotations

import json
import asyncio
import os
import threading
import unittest
import urllib.error
import urllib.request
from types import SimpleNamespace
from unittest.mock import patch

from app import AppHandler, ZhigouServer
import backend.server as fastapi_server
from backend.server import bootstrap as fastapi_bootstrap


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


class HttpSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = _FakeStore()
        runtime = SimpleNamespace(
            store=cls.store,
            deepseek=_FakeDeepSeek(),
            deployment_mode="test",
            database_mode="fake",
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
            'id="coverSkipBtn"',
            'id="homeCoverBtn"',
            'id="copyFormulaBtn"',
            'id="recentWindow"',
            'class="sidebar-meta-row"',
            'id="libraryFilters"',
            'id="libraryLead"',
            'id="engineStatusDetail" class="sr-only"',
        ):
            self.assertIn(marker, html)
        for theme in ('"paper"', '"blueprint"', '"graphite"', '"specimen"'):
            self.assertIn(theme, script)
        self.assertNotIn("data-icon", html)
        self.assertNotIn("data-icon", script)
        self.assertNotIn("const ICONS", script)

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
