from __future__ import annotations

import unittest

from zhi_engine.analysis import analyze_dataset
from zhi_engine.deepseek_client import DeepSeekAPIError, DeepSeekSettings
from zhi_engine.interpretation import (
    build_interpretation_digest,
    clear_interpretation_cache,
    interpret_result,
    local_interpretation,
)
from zhi_engine.scenarios import demo_scenarios


class ResearchInterpretationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = analyze_dataset(demo_scenarios()[0]["dataset"])

    def setUp(self) -> None:
        clear_interpretation_cache()

    def tearDown(self) -> None:
        clear_interpretation_cache()

    def test_local_fallback_is_evidence_grounded_and_complete(self) -> None:
        payload = interpret_result(self.result, DeepSeekSettings(api_key=""))
        self.assertEqual(payload["source"], "local")
        self.assertFalse(payload["cached"])
        for field in ("note_title", "note", "experiment_reason", "follow_up"):
            self.assertTrue(payload[field].strip())
        self.assertIn("39.8%", payload["note"])
        self.assertIn("156.7", payload["experiment_reason"])
        self.assertEqual(payload, {**local_interpretation(self.result), "source": "local", "cached": False, "llm": payload["llm"]})

    def test_digest_contains_decision_evidence_without_raw_rows(self) -> None:
        digest = build_interpretation_digest(
            self.result,
            {
                "title": "热电晶体 · 退火相转化",
                "category": "热电材料",
                "description": "以目标相转化率作为响应。",
            },
        )
        self.assertAlmostEqual(digest["decision"]["h_other"], 0.398401, places=5)
        self.assertEqual(digest["experiment"]["temperature_c"], 156.666667)
        self.assertEqual(digest["selected_model"]["gate_status"], "pass")
        self.assertEqual(digest["context"]["title"], "热电晶体 · 退火相转化")
        self.assertEqual(digest["context"]["category"], "热电材料")
        self.assertNotIn("rows", digest)
        self.assertNotIn("raw", digest)

    def test_deepseek_response_is_parsed_and_cached(self) -> None:
        settings = DeepSeekSettings(api_key="test-key", model="deepseek-test")
        calls = []

        def fake_completion(settings_arg, messages):
            calls.append((settings_arg, messages))
            text = (
                "```json\n"
                '{"note_title":"先补证，再定论","note":"当前拟合虽好，但库外解释力仍在；建议先补一次判别实验。",'
                '"experiment_reason":"该点信息价值最高，可用于区分候选机制。",'
                '"follow_up":"如果补证后仍有分歧，下一步怎么做？"}\n'
                "```"
            )
            return text, {"mode": "remote", "model": "deepseek-test"}

        first = interpret_result(self.result, settings, completion=fake_completion)
        second = interpret_result(self.result, settings, completion=fake_completion)
        self.assertEqual(first["source"], "deepseek")
        self.assertFalse(first["cached"])
        self.assertTrue(second["cached"])
        self.assertEqual(first["note_title"], "先补证，再定论")
        self.assertEqual(first["follow_up"], "如果补证后仍有分歧，下一步怎么做？")
        self.assertEqual(len(calls), 1)
        self.assertIn("JSON", calls[0][1][0]["content"])
        self.assertIn("0.398401", calls[0][1][1]["content"])

    def test_deepseek_failure_keeps_the_workbench_usable(self) -> None:
        settings = DeepSeekSettings(api_key="test-key")

        def fail(*_args, **_kwargs):
            raise DeepSeekAPIError("network unavailable")

        payload = interpret_result(self.result, settings, completion=fail)
        self.assertEqual(payload["source"], "local_fallback")
        self.assertEqual(payload["fallback_reason"], "deepseek_unavailable")
        self.assertIn("39.8%", payload["note"])
        self.assertTrue(payload["note_title"])


if __name__ == "__main__":
    unittest.main()
