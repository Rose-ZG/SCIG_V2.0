"""Curated chemistry and materials scenarios for the commercial walkthrough.

The first three cases are the quick demo set: they show three different
evidence states (needs more evidence, evidence closed, anomaly review).  Ten
additional cases form the data library, covering catalysis, materials
synthesis, thermoelectric crystals and energy materials.

Every scenario runs through the real analysis pipeline.  No result is cached
or hard-coded here.  All rows are synthetic demonstration data.
"""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any

from zhi_engine.analysis import demo_dataset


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


def demo_scenarios() -> list[dict[str, Any]]:
    """Return the three quick cases plus the ten-case data library."""

    return [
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
    ]
