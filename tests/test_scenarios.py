from __future__ import annotations

import unittest

from zhi_engine.analysis import analyze_dataset
from zhi_engine.scenarios import demo_scenarios


class DemoScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenarios = {scenario["id"]: scenario for scenario in demo_scenarios()}
        cls.results = {
            scenario_id: analyze_dataset(scenario["dataset"])
            for scenario_id, scenario in cls.scenarios.items()
        }

    def test_library_cases_are_present_and_contract_complete(self) -> None:
        quick_ids = {"evidence-gap", "evidence-closed", "anomaly-review"}
        library_ids = {
            "methanol-synthesis",
            "propane-dehydrogenation",
            "ethyl-acetate",
            "perovskite-anneal",
            "mof-crystallization",
            "zeolite-crystallization",
            "thermoelectric-anneal",
            "thermoelectric-selenization",
            "solid-electrolyte-sintering",
            "lithium-cathode-calcination",
        }
        self.assertEqual(len(self.scenarios), 13)
        self.assertEqual(set(self.scenarios), quick_ids | library_ids)
        self.assertEqual(
            {scenario_id for scenario_id, scenario in self.scenarios.items() if scenario.get("quick")},
            quick_ids,
        )
        self.assertEqual(
            sum(1 for scenario in self.scenarios.values() if scenario.get("featured")),
            1,
        )
        for scenario in self.scenarios.values():
            dataset = scenario["dataset"]
            self.assertGreaterEqual(len(dataset["data"]), 4)
            self.assertIn("config", dataset)
            constraints = dataset["config"]["experiment_constraints"]
            self.assertGreaterEqual(
                constraints["safety_max_temperature"],
                constraints["temperature_min"],
            )
            self.assertEqual(constraints["budget"], 3.0)
            self.assertEqual(constraints["cost_weight"], 0.08)

    def test_library_contains_thermoelectric_and_materials_datasets(self) -> None:
        thermoelectric = [
            scenario
            for scenario in self.scenarios.values()
            if scenario.get("category") == "热电材料"
        ]
        self.assertEqual(len(thermoelectric), 2)
        self.assertTrue(any("热电晶体" in scenario["title"] for scenario in thermoelectric))
        self.assertEqual(
            {scenario["category"] for scenario in self.scenarios.values()},
            {"核心演示", "化学催化", "化学工艺", "材料合成", "热电材料", "能源材料"},
        )
        thermoelectric_anneal = next(
            scenario for scenario in thermoelectric if scenario["id"] == "thermoelectric-anneal"
        )
        sample = thermoelectric_anneal["dataset"]["data"][0]
        self.assertIn("sample_id", sample)
        self.assertIn("instrument", sample)
        self.assertIn("uncertainty", sample)
        self.assertIn("source", sample)

    def test_all_library_cases_return_usable_decision_outputs(self) -> None:
        for scenario_id, scenario in self.scenarios.items():
            result = self.results[scenario_id]
            self.assertEqual(
                result["summary"]["sample_count"],
                len(scenario["dataset"]["data"]),
                scenario_id,
            )
            self.assertTrue(result["experiment_design"].get("recommended"), scenario_id)
            self.assertTrue(result["experiment_design"].get("human_confirmation_required"), scenario_id)
            self.assertTrue(result["data_contract"]["raw_values_retained"], scenario_id)
            self.assertTrue(result["evidence_gates"]["cards"], scenario_id)
            self.assertTrue(result["audit"]["decision_trace"], scenario_id)
            for anomaly in result["anomalies"]:
                self.assertTrue(anomaly["raw_value_retained"], scenario_id)

    def test_scenarios_demonstrate_three_distinct_evidence_states(self) -> None:
        gap = self.results["evidence-gap"]
        closed = self.results["evidence-closed"]
        anomaly = self.results["anomaly-review"]

        # Main story: a good-looking fit that still asks for more evidence.
        self.assertTrue(gap["summary"]["abstained"])
        self.assertGreaterEqual(gap["summary"]["h_other_probability"], 0.35)
        self.assertGreater(gap["summary"]["anomaly_count"], 0)
        self.assertTrue(gap["experiment_design"]["human_confirmation_required"])

        # Positive story: a clean mechanism confirmation through every gate.
        self.assertFalse(closed["summary"]["abstained"])
        self.assertEqual(closed["summary"]["anomaly_count"], 0)
        self.assertEqual(closed["recommended_model"]["key"], "langmuir_hinshelwood")
        self.assertEqual(closed["recommended_model"]["gate_status"], "pass")
        self.assertLess(closed["summary"]["h_other_probability"], 0.35)

        # Guardrail story: a retained high-severity anomaly raises open-set risk.
        self.assertTrue(anomaly["summary"]["abstained"])
        self.assertGreater(
            anomaly["summary"]["h_other_probability"],
            gap["summary"]["h_other_probability"],
        )
        self.assertTrue(any(item["severity"] == "high" for item in anomaly["anomalies"]))
        self.assertTrue(all(item["raw_value_retained"] for item in anomaly["anomalies"]))
        self.assertGreater(
            anomaly["physics_constraints"]["data_profile"]["summary"]["projection_gap_max"],
            0.01,
        )


if __name__ == "__main__":
    unittest.main()
