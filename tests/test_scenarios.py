from __future__ import annotations

import unittest

from zhi_engine.analysis import analyze_dataset
from zhi_engine.scenarios import demo_scenarios, get_scenario, scenario_catalog, validate_scenarios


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
            "ammonia-synthesis",
            "methane-dry-reforming",
            "cinnamaldehyde-hydrogenation",
            "dimethyl-carbonate",
            "nitrobenzene-hydrogenation",
            "tio2-sol-gel",
            "spinel-calcination",
            "mof-post-synthetic",
            "carbon-dots-hydrothermal",
            "half-heusler-anneal",
            "snse-sintering",
            "bi2te3-zone-melting",
            "silicon-carbon-anode",
            "sodium-cathode",
            "sulfide-electrolyte",
            "perovskite-solar",
            "fenton-phenol",
            "voc-catalytic-oxidation",
            "epoxy-curing",
            "pla-depolymerization",
        }
        self.assertEqual(len(self.scenarios), 33)
        self.assertEqual(len(library_ids), 30)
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
        self.assertEqual(len(thermoelectric), 5)
        self.assertTrue(any("热电晶体" in scenario["title"] for scenario in thermoelectric))
        self.assertEqual(
            {scenario["category"] for scenario in self.scenarios.values()},
            {"核心演示", "化学催化", "化学工艺", "材料合成", "热电材料", "能源材料", "环境化学", "高分子材料"},
        )
        self.assertEqual(
            {scenario["id"] for scenario in thermoelectric},
            {
                "thermoelectric-anneal",
                "thermoelectric-selenization",
                "half-heusler-anneal",
                "snse-sintering",
                "bi2te3-zone-melting",
            },
        )
        thermoelectric_anneal = next(
            scenario for scenario in thermoelectric if scenario["id"] == "thermoelectric-anneal"
        )
        sample = thermoelectric_anneal["dataset"]["data"][0]
        self.assertIn("sample_id", sample)
        self.assertIn("instrument", sample)
        self.assertIn("uncertainty", sample)
        self.assertIn("source", sample)

    def test_catalog_validation_and_lookup_contract(self) -> None:
        validate_scenarios()
        catalog = scenario_catalog()
        self.assertEqual(catalog["total"], 33)
        self.assertEqual(catalog["quick"], 3)
        self.assertEqual(catalog["library"], 30)
        self.assertEqual(catalog["featured"], "evidence-gap")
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
        self.assertEqual(len(catalog["scenarios"]), 33)
        first = catalog["scenarios"][0]
        self.assertEqual(first["id"], "evidence-gap")
        self.assertNotIn("dataset", first)
        self.assertEqual(first["sample_count"], 12)
        self.assertIn("temperature_range_c", first)
        self.assertEqual(get_scenario("sulfide-electrolyte")["title"], "硫化物电解质 · 退火晶化")
        self.assertIsNone(get_scenario("does-not-exist"))

    def test_library_rows_keep_provenance_and_uncertainty_metadata(self) -> None:
        provenance_fields = ("batch", "sample_id", "instrument", "operator", "source")
        for scenario in self.scenarios.values():
            if scenario.get("quick"):
                continue
            for row in scenario["dataset"]["data"]:
                for field in provenance_fields:
                    self.assertTrue(str(row.get(field, "")).strip(), f"{scenario['id']} row missing {field}")
        thermoelectric_ids = ("thermoelectric-anneal", "thermoelectric-selenization", "half-heusler-anneal", "snse-sintering", "bi2te3-zone-melting")
        for scenario_id in thermoelectric_ids:
            rows = self.scenarios[scenario_id]["dataset"]["data"]
            self.assertTrue(all("uncertainty" in row for row in rows), scenario_id)
        self.assertEqual(
            {scenario["category"] for scenario in self.scenarios.values() if scenario["category"] in {"环境化学", "高分子材料"}},
            {"环境化学", "高分子材料"},
        )

    def test_new_library_mix_covers_closed_gap_and_review_states(self) -> None:
        new_ids = (
            "ammonia-synthesis",
            "methane-dry-reforming",
            "cinnamaldehyde-hydrogenation",
            "dimethyl-carbonate",
            "nitrobenzene-hydrogenation",
            "tio2-sol-gel",
            "spinel-calcination",
            "mof-post-synthetic",
            "carbon-dots-hydrothermal",
            "half-heusler-anneal",
            "snse-sintering",
            "bi2te3-zone-melting",
            "silicon-carbon-anode",
            "sodium-cathode",
            "sulfide-electrolyte",
            "perovskite-solar",
            "fenton-phenol",
            "voc-catalytic-oxidation",
            "epoxy-curing",
            "pla-depolymerization",
        )
        self.assertEqual(len(new_ids), 20)
        closed_ids = [scenario_id for scenario_id in new_ids if not self.results[scenario_id]["summary"]["abstained"]]
        review_ids = [
            scenario_id
            for scenario_id in new_ids
            if any(item["severity"] == "high" for item in self.results[scenario_id]["anomalies"])
        ]
        self.assertGreaterEqual(len(closed_ids), 5)
        self.assertGreaterEqual(len(review_ids), 4)
        self.assertTrue(any("symbolic" in self.results[scenario_id]["recommended_model"]["key"] for scenario_id in new_ids))
        self.assertTrue(any(self.results[scenario_id]["recommended_model"]["key"] == "power" for scenario_id in new_ids))
        families = {self.results[scenario_id]["recommended_model"]["key"].split("_")[0] for scenario_id in new_ids}
        self.assertGreaterEqual(len(families), 3)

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
