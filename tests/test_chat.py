from __future__ import annotations

import unittest

from zhi_engine.analysis import analyze_dataset, demo_dataset
from zhi_engine.chat import compose_answer, infer_intent


class EvidenceGroundedChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = analyze_dataset(demo_dataset())

    def test_intents_route_open_set_and_experiment_questions(self) -> None:
        self.assertEqual(infer_intent("为什么触发拒答？"), "open_set")
        self.assertEqual(infer_intent("下一步实验怎么做？"), "experiment")
        self.assertEqual(infer_intent("解释当前拟合公式"), "symbolic")
        self.assertEqual(infer_intent("检查物理约束"), "physics")
        self.assertEqual(infer_intent("比较候选机制排行"), "ranking")

    def test_answers_are_grounded_in_current_decision_evidence(self) -> None:
        open_set_answer = compose_answer("open_set", self.result)
        self.assertIn("拒答", open_set_answer)
        self.assertIn("39.8%", open_set_answer)
        self.assertIn("35%", open_set_answer)
        self.assertIn("启发式概率", open_set_answer)

        experiment_answer = compose_answer("experiment", self.result)
        self.assertIn("166.5", experiment_answer)
        self.assertIn("信息增益", experiment_answer)
        self.assertIn("安全负责人", experiment_answer)
        self.assertIn("不直接控制设备", experiment_answer)

        anomaly_answer = compose_answer("anomaly", self.result)
        self.assertIn("2 个异常点", anomaly_answer)
        self.assertIn("不会被静默删除", anomaly_answer)


if __name__ == "__main__":
    unittest.main()
