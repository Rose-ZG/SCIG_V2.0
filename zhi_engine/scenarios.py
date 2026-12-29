"""Curated chemistry and materials scenarios for the commercial walkthrough.

The first three cases are the quick demo set: they show three different
evidence states (needs more evidence, evidence closed, anomaly review).
Thirty additional cases form the data library, covering catalysis, chemical
processes, materials synthesis, thermoelectric crystals, energy materials,
environmental chemistry and polymer materials.

Every scenario runs through the real analysis pipeline.  No result is cached
or hard-coded here.  All rows are synthetic demonstration data.
"""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any

from zhi_engine.analysis import demo_dataset


CATEGORY_ORDER = (
    "核心演示",
    "化学催化",
    "化学工艺",
    "材料合成",
    "热电材料",
    "能源材料",
    "环境化学",
    "高分子材料",
)
QUICK_SCENARIO_IDS = ("evidence-gap", "evidence-closed", "anomaly-review")


DEMO_CONFIG: dict[str, Any] = {
    "bootstrap_samples": 36,
    "cv_folds": 4,
    "random_seed": 2026,
    "experiment_constraints": {
        "temperature_min": 40,
        "temperature_max": 180,
        "safety_max_temperature": 160,
        "budget": 3.0,
        "cost_weight": 0.08,
    },
}


def _config(
    *,
    temperature_min: int | None = None,
    temperature_max: int | None = None,
    safety_max_temperature: int | None = None,
) -> dict[str, Any]:
    config = deepcopy(DEMO_CONFIG)
    constraints = config["experiment_constraints"]
    if temperature_min is not None:
        constraints["temperature_min"] = temperature_min
    if temperature_max is not None:
        constraints["temperature_max"] = temperature_max
    if safety_max_temperature is not None:
        constraints["safety_max_temperature"] = safety_max_temperature
    return config


def _rows(
    temperatures: list[int],
    conversions: list[float],
    *,
    prefix: str,
    batches: list[str],
    instrument: str,
    operator: str,
    source: str,
    uncertainty: float | None = None,
) -> list[dict[str, Any]]:
    rows = []
    for index, (temperature, conversion) in enumerate(zip(temperatures, conversions)):
        row: dict[str, Any] = {
            "temperature": temperature,
            "conversion": round(float(conversion), 8),
            "batch": batches[index % len(batches)],
            "sample_id": f"{prefix}-{index + 1:02d}",
            "instrument": instrument,
            "operator": operator,
            "replicate": (index % 2) + 1,
            "recorded_at": f"2026-11-{3 + (index % 5):02d}T{9 + (index % 8):02d}:20:00+08:00",
            "source": source,
        }
        if uncertainty is not None:
            row["uncertainty"] = uncertainty
        rows.append(row)
    return rows


def _saturating_rows(
    temperatures: list[int],
    *,
    capacity: float,
    affinity: float,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Exact Langmuir-Hinshelwood shape, kept at high precision."""

    conversions = [capacity * temperature / (affinity + temperature) for temperature in temperatures]
    return _rows(temperatures, conversions, **kwargs)


def _exp_saturating_rows(
    temperatures: list[int],
    *,
    base: float,
    amplitude: float,
    onset: float,
    scale: float,
    power: float,
    anomalies: dict[int, float] | None = None,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Smooth rising branch with optional explicit anomaly overrides."""

    conversions = [
        base + amplitude * (1 - math.exp(-((temperature - onset) / scale) ** power))
        for temperature in temperatures
    ]
    if anomalies:
        for index, value in anomalies.items():
            conversions[index] = value
    return _rows(temperatures, conversions, **kwargs)


def _library_case(
    *,
    case_id: str,
    index: int,
    short_label: str,
    title: str,
    focus: str,
    category: str,
    description: str,
    rows: list[dict[str, Any]],
    temperature_min: int,
    temperature_max: int,
    safety_max_temperature: int,
) -> dict[str, Any]:
    return {
        "id": case_id,
        "index": index,
        "short_label": short_label,
        "title": title,
        "focus": focus,
        "category": category,
        "description": description,
        "featured": False,
        "quick": False,
        "dataset": {
            "data": rows,
            "config": _config(
                temperature_min=temperature_min,
                temperature_max=temperature_max,
                safety_max_temperature=safety_max_temperature,
            ),
        },
    }


def _evidence_gap_rows() -> list[dict[str, Any]]:
    return demo_dataset()


def _evidence_closed_rows() -> list[dict[str, Any]]:
    """Langmuir-Hinshelwood-like saturation data with no injected anomaly."""

    temperatures = [40, 55, 70, 85, 100, 115, 130, 145, 160]
    rows = []
    for index, temperature in enumerate(temperatures):
        conversion = 0.95 * 0.012 * temperature / (1 + 0.012 * temperature)
        rows.append(
            {
                "temperature": temperature,
                "conversion": round(conversion, 6),
                "batch": f"L{index // 3 + 1:02d}",
                "sample_id": f"L-{index + 1:02d}",
            }
        )
    return rows


def _anomaly_review_rows() -> list[dict[str, Any]]:
    """The baseline reaction data with a deliberate high-temperature spike."""

    rows = deepcopy(demo_dataset())
    rows[7]["conversion"] = 0.90
    rows[7]["batch"] = "A03"
    rows[7]["sample_id"] = "A-08"
    return rows


def _methanol_rows() -> list[dict[str, Any]]:
    temperatures = list(range(190, 281, 10))
    conversions = [0.30 * (1 - math.exp(-((temperature - 150) / 70) ** 1.5)) for temperature in temperatures]
    conversions[6] = 0.165
    return _rows(
        temperatures,
        conversions,
        prefix="MeOH",
        batches=["M01", "M02", "M03"],
        instrument="GC-TCD",
        operator="demo-chem",
        source="demo-synthetic/methanol-synthesis",
    )


def _propane_rows() -> list[dict[str, Any]]:
    temperatures = list(range(450, 601, 15))
    conversions = [0.52 * (1 - math.exp(-((temperature - 420) / 120) ** 1.8)) for temperature in temperatures]
    return _rows(
        temperatures,
        conversions,
        prefix="PDH",
        batches=["P01", "P02", "P03"],
        instrument="GC-FID",
        operator="demo-chem",
        source="demo-synthetic/propane-dehydrogenation",
    )


def _ethyl_acetate_rows() -> list[dict[str, Any]]:
    temperatures = list(range(40, 81, 5))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=80.5,
        prefix="EtAc",
        batches=["E01", "E02", "E03"],
        instrument="GC-FID",
        operator="demo-chem",
        source="demo-synthetic/ethyl-acetate",
    )


def _perovskite_rows() -> list[dict[str, Any]]:
    temperatures = list(range(90, 191, 10))
    conversions = [0.20 + 0.75 * (1 - math.exp(-((temperature - 80) / 45) ** 1.4)) for temperature in temperatures]
    conversions[6] = 0.47
    return _rows(
        temperatures,
        conversions,
        prefix="PVK",
        batches=["PV1", "PV2", "PV3"],
        instrument="XRD (Cu Kα)",
        operator="demo-materials",
        source="demo-synthetic/perovskite-anneal",
    )


def _mof_rows() -> list[dict[str, Any]]:
    temperatures = list(range(40, 141, 10))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=90.0,
        prefix="MOF",
        batches=["MF1", "MF2"],
        instrument="PXRD",
        operator="demo-materials",
        source="demo-synthetic/mof-crystallization",
    )


def _zeolite_rows() -> list[dict[str, Any]]:
    temperatures = list(range(60, 181, 12))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=60.0,
        prefix="ZEO",
        batches=["Z01", "Z02", "Z03"],
        instrument="XRD (Cu Kα)",
        operator="demo-materials",
        source="demo-synthetic/zeolite-crystallization",
    )


def _thermoelectric_anneal_rows() -> list[dict[str, Any]]:
    temperatures = list(range(80, 281, 20))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=100.0,
        prefix="TE",
        batches=["G01", "G02", "G03"],
        instrument="XRD + Rietveld",
        operator="demo-materials",
        source="demo-synthetic/thermoelectric-anneal",
        uncertainty=0.01,
    )


def _thermoelectric_selenization_rows() -> list[dict[str, Any]]:
    temperatures = list(range(320, 521, 20))
    conversions = [0.08 + 0.84 * (1 - math.exp(-((temperature - 300) / 80) ** 1.55)) for temperature in temperatures]
    conversions[6] = 0.35
    return _rows(
        temperatures,
        conversions,
        prefix="TEF",
        batches=["F01", "F02", "F03"],
        instrument="XRD/XRF",
        operator="demo-materials",
        source="demo-synthetic/thermoelectric-selenization",
        uncertainty=0.012,
    )


def _solid_electrolyte_rows() -> list[dict[str, Any]]:
    temperatures = list(range(600, 1001, 40))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=1000.0,
        prefix="SE",
        batches=["S01", "S02", "S03"],
        instrument="XRD/Rietveld",
        operator="demo-materials",
        source="demo-synthetic/solid-electrolyte-sintering",
        uncertainty=0.01,
    )


def _cathode_rows() -> list[dict[str, Any]]:
    temperatures = list(range(650, 851, 25))
    conversions = [0.30 + 0.63 * (1 - math.exp(-((temperature - 640) / 70) ** 1.5)) for temperature in temperatures]
    conversions[4] = 0.48
    return _rows(
        temperatures,
        conversions,
        prefix="CAM",
        batches=["C01", "C02", "C03"],
        instrument="XRD/Rietveld",
        operator="demo-materials",
        source="demo-synthetic/lithium-cathode-calcination",
    )


def _ammonia_rows() -> list[dict[str, Any]]:
    temperatures = list(range(320, 501, 20))
    return _exp_saturating_rows(
        temperatures,
        base=0.08,
        amplitude=0.55,
        onset=300,
        scale=95,
        power=1.6,
        prefix="NH3",
        batches=["N01", "N02", "N03"],
        instrument="GC-TCD",
        operator="demo-chem",
        source="demo-synthetic/ammonia-synthesis",
    )


def _methane_reforming_rows() -> list[dict[str, Any]]:
    temperatures = list(range(600, 851, 25))
    return _exp_saturating_rows(
        temperatures,
        base=0.06,
        amplitude=0.72,
        onset=560,
        scale=110,
        power=1.7,
        prefix="DRM",
        batches=["D01", "D02", "D03"],
        instrument="GC-TCD",
        operator="demo-chem",
        source="demo-synthetic/methane-dry-reforming",
    )


def _cinnamaldehyde_rows() -> list[dict[str, Any]]:
    temperatures = [40, 50, 60, 70, 80, 90, 100, 110]
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=90.0,
        prefix="CAL",
        batches=["H01", "H02"],
        instrument="HPLC-UV",
        operator="demo-chem",
        source="demo-synthetic/cinnamaldehyde-hydrogenation",
    )


def _dimethyl_carbonate_rows() -> list[dict[str, Any]]:
    temperatures = list(range(90, 171, 10))
    return _exp_saturating_rows(
        temperatures,
        base=0.05,
        amplitude=0.52,
        onset=80,
        scale=55,
        power=1.55,
        prefix="DMC",
        batches=["C01", "C02", "C03"],
        instrument="GC-FID",
        operator="demo-chem",
        source="demo-synthetic/dimethyl-carbonate",
    )


def _nitrobenzene_rows() -> list[dict[str, Any]]:
    temperatures = list(range(80, 161, 10))
    return _exp_saturating_rows(
        temperatures,
        base=0.15,
        amplitude=0.70,
        onset=70,
        scale=50,
        power=1.6,
        anomalies={6: 0.42},
        prefix="NBH",
        batches=["B01", "B02", "B03"],
        instrument="GC-FID",
        operator="demo-chem",
        source="demo-synthetic/nitrobenzene-hydrogenation",
    )


def _tio2_rows() -> list[dict[str, Any]]:
    temperatures = list(range(350, 651, 30))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=180.0,
        prefix="TiO2",
        batches=["T01", "T02", "T03"],
        instrument="XRD (Cu Kα)",
        operator="demo-materials",
        source="demo-synthetic/tio2-sol-gel",
    )


def _spinel_rows() -> list[dict[str, Any]]:
    temperatures = list(range(500, 801, 30))
    return _exp_saturating_rows(
        temperatures,
        base=0.12,
        amplitude=0.68,
        onset=480,
        scale=75,
        power=1.7,
        anomalies={6: 0.36},
        prefix="SPN",
        batches=["S01", "S02", "S03"],
        instrument="XRD/Rietveld",
        operator="demo-materials",
        source="demo-synthetic/spinel-calcination",
    )


def _mof_post_rows() -> list[dict[str, Any]]:
    temperatures = list(range(40, 121, 10))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=75.0,
        prefix="PSE",
        batches=["M01", "M02"],
        instrument="PXRD / NMR",
        operator="demo-materials",
        source="demo-synthetic/mof-post-synthetic",
        uncertainty=0.008,
    )


def _carbon_dots_rows() -> list[dict[str, Any]]:
    temperatures = list(range(120, 221, 10))
    return _exp_saturating_rows(
        temperatures,
        base=0.10,
        amplitude=0.65,
        onset=110,
        scale=45,
        power=1.5,
        anomalies={8: 0.38},
        prefix="CQD",
        batches=["Q01", "Q02", "Q03"],
        instrument="UV-Vis / PL",
        operator="demo-materials",
        source="demo-synthetic/carbon-dots-hydrothermal",
        uncertainty=0.01,
    )


def _half_heusler_rows() -> list[dict[str, Any]]:
    temperatures = list(range(500, 801, 30))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=400.0,
        prefix="HH",
        batches=["H01", "H02", "H03"],
        instrument="XRD + Rietveld",
        operator="demo-materials",
        source="demo-synthetic/half-heusler-anneal",
        uncertainty=0.012,
    )


def _snse_rows() -> list[dict[str, Any]]:
    temperatures = list(range(400, 601, 20))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=300.0,
        prefix="SNSE",
        batches=["N01", "N02", "N03"],
        instrument="Archimedes / XRD",
        operator="demo-materials",
        source="demo-synthetic/snse-sintering",
        uncertainty=0.008,
    )


def _bi2te3_rows() -> list[dict[str, Any]]:
    temperatures = list(range(250, 451, 20))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=180.0,
        prefix="BTE",
        batches=["T01", "T02", "T03"],
        instrument="XRD/XRF",
        operator="demo-materials",
        source="demo-synthetic/bi2te3-zone-melting",
        uncertainty=0.01,
    )


def _silicon_carbon_rows() -> list[dict[str, Any]]:
    temperatures = list(range(600, 901, 30))
    return _exp_saturating_rows(
        temperatures,
        base=0.15,
        amplitude=0.62,
        onset=580,
        scale=65,
        power=1.6,
        anomalies={7: 0.42},
        prefix="SiC",
        batches=["C01", "C02", "C03"],
        instrument="TGA / XRD",
        operator="demo-energy",
        source="demo-synthetic/silicon-carbon-anode",
        uncertainty=0.01,
    )


def _sodium_cathode_rows() -> list[dict[str, Any]]:
    temperatures = list(range(650, 951, 30))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=560.0,
        prefix="NAC",
        batches=["N01", "N02", "N03"],
        instrument="XRD/Rietveld",
        operator="demo-energy",
        source="demo-synthetic/sodium-cathode",
        uncertainty=0.01,
    )


def _sulfide_electrolyte_rows() -> list[dict[str, Any]]:
    temperatures = list(range(180, 321, 14))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=120.0,
        prefix="SSE",
        batches=["S01", "S02", "S03"],
        instrument="XRD/Raman",
        operator="demo-energy",
        source="demo-synthetic/sulfide-electrolyte",
        uncertainty=0.012,
    )


def _perovskite_solar_rows() -> list[dict[str, Any]]:
    temperatures = list(range(80, 161, 10))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=100.0,
        prefix="PVS",
        batches=["P01", "P02", "P03"],
        instrument="XRD / UV-Vis",
        operator="demo-energy",
        source="demo-synthetic/perovskite-solar",
        uncertainty=0.01,
    )


def _fenton_rows() -> list[dict[str, Any]]:
    temperatures = [30, 35, 40, 45, 50, 55, 60, 65, 70]
    return _exp_saturating_rows(
        temperatures,
        base=0.20,
        amplitude=0.65,
        onset=25,
        scale=18,
        power=1.3,
        prefix="FEN",
        batches=["F01", "F02", "F03"],
        instrument="HPLC / TOC",
        operator="demo-env",
        source="demo-synthetic/fenton-phenol",
    )


def _voc_rows() -> list[dict[str, Any]]:
    temperatures = [150, 165, 180, 195, 210, 225, 240, 255, 270, 285, 300, 315]
    return _exp_saturating_rows(
        temperatures,
        base=0.05,
        amplitude=0.80,
        onset=130,
        scale=65,
        power=1.6,
        anomalies={9: 0.40},
        prefix="VOC",
        batches=["V01", "V02", "V03"],
        instrument="GC-FID",
        operator="demo-env",
        source="demo-synthetic/voc-catalytic-oxidation",
    )


def _epoxy_rows() -> list[dict[str, Any]]:
    temperatures = list(range(90, 171, 10))
    return _saturating_rows(
        temperatures,
        capacity=0.95,
        affinity=140.0,
        prefix="EPX",
        batches=["E01", "E02", "E03"],
        instrument="DSC / FTIR",
        operator="demo-polymer",
        source="demo-synthetic/epoxy-curing",
    )


def _pla_rows() -> list[dict[str, Any]]:
    temperatures = list(range(140, 201, 6))
    return _exp_saturating_rows(
        temperatures,
        base=0.10,
        amplitude=0.75,
        onset=130,
        scale=28,
        power=1.7,
        anomalies={8: 0.44},
        prefix="PLA",
        batches=["P01", "P02", "P03"],
        instrument="GPC / HPLC",
        operator="demo-polymer",
        source="demo-synthetic/pla-depolymerization",
    )


def demo_scenarios() -> list[dict[str, Any]]:
    """Return the three quick cases plus the thirty-case data library."""

    scenarios: list[dict[str, Any]] = [
        {
            "id": "evidence-gap",
            "index": 1,
            "short_label": "证据补全",
            "title": "催化转化 · 证据补全",
            "focus": "拒答与补证",
            "category": "核心演示",
            "description": "12 个温度点、2 个待复核异常：拟合很好，但库外机制仍有解释空间。",
            "featured": True,
            "quick": True,
            "dataset": {"data": _evidence_gap_rows(), "config": _config()},
        },
        {
            "id": "evidence-closed",
            "index": 2,
            "short_label": "证据闭环",
            "title": "饱和吸附 · 证据闭环",
            "focus": "机制确认",
            "category": "核心演示",
            "description": "干净的饱和吸附曲线，让 Langmuir-Hinshelwood 在完整门控下胜出。",
            "featured": False,
            "quick": True,
            "dataset": {"data": _evidence_closed_rows(), "config": _config()},
        },
        {
            "id": "anomaly-review",
            "index": 3,
            "short_label": "异常复核",
            "title": "批次漂移 · 异常复核",
            "focus": "数据质量优先",
            "category": "核心演示",
            "description": "高温点出现突升：系统保留原始值，识别异常压力并优先安排复核。",
            "featured": False,
            "quick": True,
            "dataset": {"data": _anomaly_review_rows(), "config": _config()},
        },
        {
            "id": "methanol-synthesis",
            "index": 4,
            "short_label": "甲醇合成",
            "title": "甲醇合成 · Cu/ZnO/Al₂O₃",
            "focus": "高温点异常",
            "category": "化学催化",
            "description": "10 个温度点考察 CO₂ 加氢转化率；250°C 附近出现一个偏离趋势的记录，适合讲异常来源与补证顺序。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _methanol_rows(),
                "config": _config(temperature_min=180, temperature_max=290, safety_max_temperature=285),
            },
        },
        {
            "id": "propane-dehydrogenation",
            "index": 5,
            "short_label": "丙烷脱氢",
            "title": "丙烷脱氢 · Pt/Al₂O₃",
            "focus": "高温边界",
            "category": "化学催化",
            "description": "11 个温度点考察丙烷转化率；高温端边界残差提示模型还不稳定，适合讲何时不该急着放大。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _propane_rows(),
                "config": _config(temperature_min=440, temperature_max=620, safety_max_temperature=600),
            },
        },
        {
            "id": "ethyl-acetate",
            "index": 6,
            "short_label": "酯化反应",
            "title": "酯化反应 · 离子交换树脂",
            "focus": "低温动力学",
            "category": "化学工艺",
            "description": "9 个温度点考察乙酸转化率；干净的饱和曲线适合演示证据闭环和暂定结论。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _ethyl_acetate_rows(),
                "config": _config(temperature_min=35, temperature_max=95, safety_max_temperature=90),
            },
        },
        {
            "id": "perovskite-anneal",
            "index": 7,
            "short_label": "钙钛矿",
            "title": "钙钛矿退火 · 相转化",
            "focus": "异常退火点",
            "category": "材料合成",
            "description": "11 个退火温度点，以钙钛矿相转化率作为响应；150°C 附近有一个明显偏低的异常记录。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _perovskite_rows(),
                "config": _config(temperature_min=85, temperature_max=200, safety_max_temperature=195),
            },
        },
        {
            "id": "mof-crystallization",
            "index": 8,
            "short_label": "MOF 陈化",
            "title": "MOF 陈化 · 晶化转化",
            "focus": "晶化动力学",
            "category": "材料合成",
            "description": "11 个陈化温度点，以晶化转化率记录 MOF 框架形成；干净的饱和曲线适合讲机制确认。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _mof_rows(),
                "config": _config(temperature_min=35, temperature_max=150, safety_max_temperature=145),
            },
        },
        {
            "id": "zeolite-crystallization",
            "index": 9,
            "short_label": "分子筛",
            "title": "分子筛晶化 · 相对结晶度",
            "focus": "晶化窗口",
            "category": "材料合成",
            "description": "11 个晶化温度点，以相对结晶度作为转化率；适合讲另一条干净的 Langmuir-Hinshelwood 曲线。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _zeolite_rows(),
                "config": _config(temperature_min=55, temperature_max=190, safety_max_temperature=185),
            },
        },
        {
            "id": "thermoelectric-anneal",
            "index": 10,
            "short_label": "热电晶体",
            "title": "热电晶体 · 退火相转化",
            "focus": "退火相转化",
            "category": "热电材料",
            "description": "11 个退火温度点，以 XRD 定量的目标相转化率作为响应；包含样品号、仪器与不确定度，适合讲热电晶体数据契约。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _thermoelectric_anneal_rows(),
                "config": _config(temperature_min=75, temperature_max=300, safety_max_temperature=290),
            },
        },
        {
            "id": "thermoelectric-selenization",
            "index": 11,
            "short_label": "热电薄膜",
            "title": "热电薄膜 · 硒化相转化",
            "focus": "硒化异常点",
            "category": "热电材料",
            "description": "11 个硒化温度点，以目标相转化率作为响应；440°C 附近出现一个高严重度异常，适合讲复核优先。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _thermoelectric_selenization_rows(),
                "config": _config(temperature_min=310, temperature_max=540, safety_max_temperature=520),
            },
        },
        {
            "id": "solid-electrolyte-sintering",
            "index": 12,
            "short_label": "固态电解质",
            "title": "固态电解质 · 烧结相转化",
            "focus": "烧结窗口",
            "category": "能源材料",
            "description": "11 个烧结温度点，以目标相转化率作为响应；没有异常点，但开放集风险仍略高于门槛，适合讲“干净数据也需要补证”。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _solid_electrolyte_rows(),
                "config": _config(temperature_min=580, temperature_max=1030, safety_max_temperature=1000),
            },
        },
        {
            "id": "lithium-cathode-calcination",
            "index": 13,
            "short_label": "正极煅烧",
            "title": "锂电正极 · 煅烧相转化",
            "focus": "异常煅烧点",
            "category": "能源材料",
            "description": "9 个煅烧温度点，以层状相转化率作为响应；750°C 附近出现一个高严重度异常，适合对比异常复核。",
            "featured": False,
            "quick": False,
            "dataset": {
                "data": _cathode_rows(),
                "config": _config(temperature_min=640, temperature_max=880, safety_max_temperature=860),
            },
        },
        _library_case(
            case_id="ammonia-synthesis",
            index=14,
            short_label="氨合成",
            title="氨合成 · Ru/CeO₂",
            focus="活性窗口",
            category="化学催化",
            description="10 个温度点考察 Ru/CeO₂ 上氨合成转化率；低端记录偏离明显，H_other 偏高，适合讲拟合好也要补证。",
            rows=_ammonia_rows(),
            temperature_min=310,
            temperature_max=520,
            safety_max_temperature=500,
        ),
        _library_case(
            case_id="methane-dry-reforming",
            index=15,
            short_label="甲烷重整",
            title="甲烷干重整 · Ni/La₂O₃",
            focus="高温失活",
            category="化学催化",
            description="11 个温度点考察 Ni/La₂O₃ 的甲烷干重整转化率；高温端出现偏离记录，开放集风险较高。",
            rows=_methane_reforming_rows(),
            temperature_min=590,
            temperature_max=870,
            safety_max_temperature=850,
        ),
        _library_case(
            case_id="cinnamaldehyde-hydrogenation",
            index=16,
            short_label="肉桂醛加氢",
            title="肉桂醛加氢 · Pd/C",
            focus="选择性加氢",
            category="化学催化",
            description="8 个温度点考察 Pd/C 上肉桂醛转化率；干净饱和曲线让 Langmuir-Hinshelwood 通过完整门控。",
            rows=_cinnamaldehyde_rows(),
            temperature_min=35,
            temperature_max=120,
            safety_max_temperature=115,
        ),
        _library_case(
            case_id="dimethyl-carbonate",
            index=17,
            short_label="碳酸二甲酯",
            title="碳酸二甲酯 · 甲醇氧化羰基化",
            focus="低温活化",
            category="化学工艺",
            description="9 个温度点考察甲醇氧化羰基化制碳酸二甲酯的转化率；拟合尚可，但证据仍不足以闭环。",
            rows=_dimethyl_carbonate_rows(),
            temperature_min=85,
            temperature_max=185,
            safety_max_temperature=175,
        ),
        _library_case(
            case_id="nitrobenzene-hydrogenation",
            index=18,
            short_label="硝基苯加氢",
            title="硝基苯加氢 · 连续流微反应器",
            focus="异常加氢点",
            category="化学工艺",
            description="9 个温度点考察连续流硝基苯加氢转化率；140°C 附近出现高严重度异常，适合复核优先。",
            rows=_nitrobenzene_rows(),
            temperature_min=75,
            temperature_max=170,
            safety_max_temperature=165,
        ),
        _library_case(
            case_id="tio2-sol-gel",
            index=19,
            short_label="TiO₂ 晶化",
            title="二氧化钛晶化 · 溶胶-凝胶",
            focus="晶化窗口",
            category="材料合成",
            description="11 个焙烧温度点考察溶胶-凝胶 TiO₂ 的目标相结晶度；干净曲线通过全部门控，H_other 接近门槛。",
            rows=_tio2_rows(),
            temperature_min=340,
            temperature_max=670,
            safety_max_temperature=650,
        ),
        _library_case(
            case_id="spinel-calcination",
            index=20,
            short_label="尖晶石",
            title="尖晶石合成 · 固相煅烧",
            focus="异常煅烧点",
            category="材料合成",
            description="11 个煅烧温度点考察尖晶石目标相转化率；680°C 附近出现高严重度异常，开放集风险明显抬升。",
            rows=_spinel_rows(),
            temperature_min=490,
            temperature_max=820,
            safety_max_temperature=800,
        ),
        _library_case(
            case_id="mof-post-synthetic",
            index=21,
            short_label="MOF 修饰",
            title="MOF 后修饰 · UiO-66-NH₂",
            focus="后修饰动力学",
            category="材料合成",
            description="9 个陈化温度点考察 UiO-66-NH₂ 的后修饰转化率；带不确定度字段，曲线干净、证据闭环。",
            rows=_mof_post_rows(),
            temperature_min=35,
            temperature_max=130,
            safety_max_temperature=125,
        ),
        _library_case(
            case_id="carbon-dots-hydrothermal",
            index=22,
            short_label="碳点水热",
            title="碳点水热 · 柠檬酸体系",
            focus="水热异常点",
            category="材料合成",
            description="11 个水热温度点考察碳点前驱体转化率；200°C 附近出现高严重度异常，H_other 偏高。",
            rows=_carbon_dots_rows(),
            temperature_min=115,
            temperature_max=230,
            safety_max_temperature=225,
        ),
        _library_case(
            case_id="half-heusler-anneal",
            index=23,
            short_label="半赫斯勒",
            title="半赫斯勒合金 · 退火有序化",
            focus="有序化窗口",
            category="热电材料",
            description="11 个退火温度点考察半赫斯勒合金有序化转化率；曲线干净、带不确定度，但开放集风险略高于门槛。",
            rows=_half_heusler_rows(),
            temperature_min=490,
            temperature_max=820,
            safety_max_temperature=800,
        ),
        _library_case(
            case_id="snse-sintering",
            index=24,
            short_label="SnSe 烧结",
            title="SnSe 陶瓷 · 热压烧结",
            focus="致密化窗口",
            category="热电材料",
            description="11 个烧结温度点考察 SnSe 陶瓷目标相转化率；带密度与 XRD 元数据，数据干净但高温外推仍需补证。",
            rows=_snse_rows(),
            temperature_min=390,
            temperature_max=610,
            safety_max_temperature=600,
        ),
        _library_case(
            case_id="bi2te3-zone-melting",
            index=25,
            short_label="Bi₂Te₃ 区熔",
            title="Bi₂Te₃ 晶体 · 区熔退火",
            focus="相纯度确认",
            category="热电材料",
            description="11 个区熔退火温度点考察 Bi₂Te₃ 目标相转化率；带不确定度字段，证据闭环。",
            rows=_bi2te3_rows(),
            temperature_min=240,
            temperature_max=460,
            safety_max_temperature=450,
        ),
        _library_case(
            case_id="silicon-carbon-anode",
            index=26,
            short_label="硅碳负极",
            title="硅碳负极 · 热解包覆",
            focus="高温异常点",
            category="能源材料",
            description="11 个热解温度点考察硅碳负极碳包覆转化率；810°C 附近出现高严重度异常，适合先复核。",
            rows=_silicon_carbon_rows(),
            temperature_min=590,
            temperature_max=910,
            safety_max_temperature=900,
        ),
        _library_case(
            case_id="sodium-cathode",
            index=27,
            short_label="钠电正极",
            title="钠电正极 · 煅烧相转化",
            focus="高温相窗口",
            category="能源材料",
            description="11 个煅烧温度点考察钠电层状正极相转化率；带不确定度字段，数据干净但开放集风险略高。",
            rows=_sodium_cathode_rows(),
            temperature_min=640,
            temperature_max=960,
            safety_max_temperature=950,
        ),
        _library_case(
            case_id="sulfide-electrolyte",
            index=28,
            short_label="硫化物电解质",
            title="硫化物电解质 · 退火晶化",
            focus="晶化动力学",
            category="能源材料",
            description="11 个退火温度点考察硫化物固态电解质目标相转化率；带不确定度字段，证据闭环。",
            rows=_sulfide_electrolyte_rows(),
            temperature_min=170,
            temperature_max=330,
            safety_max_temperature=320,
        ),
        _library_case(
            case_id="perovskite-solar",
            index=29,
            short_label="钙钛矿吸光层",
            title="钙钛矿吸光层 · 热退火结晶",
            focus="成膜结晶",
            category="能源材料",
            description="9 个退火温度点考察钙钛矿吸光层相对结晶度；带不确定度字段，干净曲线通过全部门控。",
            rows=_perovskite_solar_rows(),
            temperature_min=75,
            temperature_max=170,
            safety_max_temperature=165,
        ),
        _library_case(
            case_id="fenton-phenol",
            index=30,
            short_label="芬顿氧化",
            title="芬顿氧化 · 苯酚降解",
            focus="低温动力学",
            category="环境化学",
            description="9 个温度点考察芬顿氧化苯酚降解率；45°C 附近出现中等级别异常，H_other 高于门槛。",
            rows=_fenton_rows(),
            temperature_min=25,
            temperature_max=75,
            safety_max_temperature=70,
        ),
        _library_case(
            case_id="voc-catalytic-oxidation",
            index=31,
            short_label="VOC 氧化",
            title="VOCs 催化氧化 · Mn-Ce 氧化物",
            focus="高温异常点",
            category="环境化学",
            description="12 个温度点考察 Mn-Ce 氧化物催化氧化甲苯转化率；285°C 附近出现高严重度异常。",
            rows=_voc_rows(),
            temperature_min=140,
            temperature_max=330,
            safety_max_temperature=320,
        ),
        _library_case(
            case_id="epoxy-curing",
            index=32,
            short_label="环氧固化",
            title="环氧树脂固化 · 胺类固化剂",
            focus="固化动力学",
            category="高分子材料",
            description="9 个固化温度点考察环氧基转化率；干净曲线通过全部门控，H_other 较低。",
            rows=_epoxy_rows(),
            temperature_min=80,
            temperature_max=180,
            safety_max_temperature=170,
        ),
        _library_case(
            case_id="pla-depolymerization",
            index=33,
            short_label="PLA 醇解",
            title="PLA 醇解 · 丙交酯收率",
            focus="高温解聚点",
            category="高分子材料",
            description="11 个醇解温度点考察 PLA 解聚的丙交酯收率；188°C 附近出现高严重度异常。",
            rows=_pla_rows(),
            temperature_min=135,
            temperature_max=210,
            safety_max_temperature=200,
        ),
    ]
    _validate_scenario_list(scenarios)
    return scenarios


def _validate_scenario_list(scenarios: list[dict[str, Any]]) -> None:
    """Validate the case-library contract used by the UI and API."""

    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("scenario list must not be empty")
    seen_ids: set[str] = set()
    quick_ids: set[str] = set()
    featured_count = 0
    for position, scenario in enumerate(scenarios, start=1):
        if not isinstance(scenario, dict):
            raise ValueError(f"scenario #{position} must be an object")
        for field in ("id", "short_label", "title", "focus", "category", "description"):
            value = scenario.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"scenario #{position} has empty field {field!r}")
        scenario_id = str(scenario["id"])
        if scenario_id in seen_ids:
            raise ValueError(f"duplicate scenario id: {scenario_id}")
        seen_ids.add(scenario_id)
        if scenario.get("index") != position:
            raise ValueError(f"scenario {scenario_id} must have sequential index {position}")
        if scenario["category"] not in CATEGORY_ORDER:
            raise ValueError(f"scenario {scenario_id} uses unknown category {scenario['category']!r}")
        if scenario.get("quick"):
            quick_ids.add(scenario_id)
        if scenario.get("featured"):
            featured_count += 1
        dataset = scenario.get("dataset")
        if not isinstance(dataset, dict):
            raise ValueError(f"scenario {scenario_id} is missing dataset")
        rows = dataset.get("data")
        config = dataset.get("config")
        if not isinstance(rows, list) or len(rows) < 4:
            raise ValueError(f"scenario {scenario_id} needs at least four rows")
        if not isinstance(config, dict):
            raise ValueError(f"scenario {scenario_id} is missing config")
        constraints = config.get("experiment_constraints")
        if not isinstance(constraints, dict):
            raise ValueError(f"scenario {scenario_id} is missing experiment constraints")
        for field in ("temperature_min", "temperature_max", "safety_max_temperature", "budget", "cost_weight"):
            if field not in constraints:
                raise ValueError(f"scenario {scenario_id} is missing constraint {field!r}")
        try:
            temp_min = float(constraints["temperature_min"])
            temp_max = float(constraints["temperature_max"])
            safety = float(constraints["safety_max_temperature"])
            budget = float(constraints["budget"])
            cost_weight = float(constraints["cost_weight"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"scenario {scenario_id} has non-numeric constraints") from exc
        if not all(math.isfinite(value) for value in (temp_min, temp_max, safety, budget, cost_weight)):
            raise ValueError(f"scenario {scenario_id} has non-finite constraints")
        if temp_min >= temp_max or not (temp_min <= safety <= temp_max):
            raise ValueError(f"scenario {scenario_id} has inconsistent temperature constraints")
        if budget <= 0 or cost_weight < 0:
            raise ValueError(f"scenario {scenario_id} has invalid budget or cost weight")
        temperatures: list[float] = []
        for row_index, row in enumerate(rows, start=1):
            if not isinstance(row, dict):
                raise ValueError(f"scenario {scenario_id} row {row_index} must be an object")
            for field in ("temperature", "conversion"):
                if field not in row:
                    raise ValueError(f"scenario {scenario_id} row {row_index} is missing {field!r}")
                try:
                    number = float(row[field])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"scenario {scenario_id} row {row_index} has non-numeric {field!r}") from exc
                if not math.isfinite(number):
                    raise ValueError(f"scenario {scenario_id} row {row_index} has non-finite {field!r}")
            conversion = float(row["conversion"])
            if conversion < -1e-9 or conversion > 1 + 1e-9:
                raise ValueError(f"scenario {scenario_id} row {row_index} conversion is outside [0, 1]")
            if not scenario.get("quick"):
                for field in ("batch", "sample_id", "instrument", "operator", "source"):
                    if not str(row.get(field, "")).strip():
                        raise ValueError(f"scenario {scenario_id} row {row_index} is missing provenance field {field!r}")
            temperatures.append(float(row["temperature"]))
        if min(temperatures) < temp_min or max(temperatures) > temp_max:
            raise ValueError(f"scenario {scenario_id} observations exceed the configured temperature range")
        if max(temperatures) > safety:
            raise ValueError(f"scenario {scenario_id} observations exceed the safety temperature")
    if quick_ids != set(QUICK_SCENARIO_IDS):
        raise ValueError(f"quick scenario set must be exactly {sorted(QUICK_SCENARIO_IDS)}")
    if featured_count != 1:
        raise ValueError("exactly one featured scenario is required")


def validate_scenarios(scenarios: list[dict[str, Any]] | None = None) -> None:
    """Public validation helper; validates the live library when called without arguments."""

    _validate_scenario_list(list(scenarios) if scenarios is not None else demo_scenarios())


def scenario_catalog(scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Return lightweight case-library metadata for browsing and API clients."""

    items = list(scenarios) if scenarios is not None else demo_scenarios()
    categories: list[dict[str, Any]] = []
    for category in CATEGORY_ORDER:
        group = [scenario for scenario in items if scenario.get("category") == category]
        if not group:
            continue
        categories.append(
            {
                "name": category,
                "count": len(group),
                "quick_count": sum(1 for scenario in group if scenario.get("quick")),
                "library_count": sum(1 for scenario in group if not scenario.get("quick")),
            }
        )
    catalog_scenarios: list[dict[str, Any]] = []
    for scenario in items:
        rows = scenario["dataset"]["data"]
        temperatures = [float(row["temperature"]) for row in rows]
        constraints = scenario["dataset"]["config"]["experiment_constraints"]
        catalog_scenarios.append(
            {
                "id": scenario["id"],
                "index": scenario["index"],
                "short_label": scenario["short_label"],
                "title": scenario["title"],
                "focus": scenario["focus"],
                "category": scenario["category"],
                "description": scenario["description"],
                "featured": bool(scenario.get("featured")),
                "quick": bool(scenario.get("quick")),
                "sample_count": len(rows),
                "temperature_range_c": [min(temperatures), max(temperatures)],
                "safety_max_temperature": constraints["safety_max_temperature"],
            }
        )
    return {
        "total": len(items),
        "quick": sum(1 for scenario in items if scenario.get("quick")),
        "library": sum(1 for scenario in items if not scenario.get("quick")),
        "featured": next((scenario["id"] for scenario in items if scenario.get("featured")), None),
        "categories": categories,
        "scenarios": catalog_scenarios,
    }


def get_scenario(scenario_id: str, scenarios: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Return one full scenario (including dataset) by id."""

    items = list(scenarios) if scenarios is not None else demo_scenarios()
    return next((scenario for scenario in items if scenario.get("id") == scenario_id), None)
