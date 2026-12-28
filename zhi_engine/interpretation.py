"""LLM-assisted research interpretation for the decision brief.

The numerical analysis (constraints, evidence gates, open-set decision and
experiment selection) is always produced by the deterministic engine.  This
module only turns that result into a short, human note and an experiment
rationale.  The LLM is never allowed to invent or replace decision numbers.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from dataclasses import replace
from typing import Any, Callable

from zhi_engine.deepseek_client import (
    DeepSeekAPIError,
    DeepSeekSettings,
    _post_chat_completion,
)


TRIGGER_LABELS = {
    "extrapolation_disagreement": "外推区机制分歧",
    "structured_residual_or_anomaly_pressure": "结构化残差与异常压力",
    "no_hypothesis_passed_all_gates": "没有候选机制通过全部门控",
}

REGION_LABELS = {
    "interpolation": "观测区间内",
    "extrapolation": "外推区间",
}

FIELD_LIMITS = {
    "note_title": 28,
    "note": 190,
    "experiment_reason": 120,
    "follow_up": 72,
}

_CACHE_TTL_SECONDS = 1800
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_CACHE_LOCK = threading.Lock()


def _pct(value: Any, digits: int = 1) -> str:
    try:
        return f"{float(value) * 100:.{digits}f}%"
    except (TypeError, ValueError):
        return "—"


def _number(value: Any, digits: int = 1) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return "—"


def _temperature(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    rounded = round(number, 1)
    return str(int(rounded)) if rounded.is_integer() else f"{rounded:.1f}"


def _region_label(value: Any) -> str:
    return REGION_LABELS.get(str(value or ""), "当前约束区间内")


def _highest_severity(anomalies: list[dict[str, Any]]) -> str | None:
    order = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    if not anomalies:
        return None
    return max(
        (str(item.get("severity") or "medium").lower() for item in anomalies),
        key=lambda item: order.get(item, 0),
    )


def _safe_context(context: dict[str, Any] | None) -> dict[str, str] | None:
    if not isinstance(context, dict):
        return None
    allowed = ("title", "short_label", "category", "description", "response_label")
    safe = {
        key: str(context.get(key)).strip()[:180]
        for key in allowed
        if isinstance(context.get(key), str) and str(context.get(key)).strip()
    }
    return safe or None


def build_interpretation_digest(
    result: dict[str, Any],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the minimal, auditable context sent to the language model."""

    summary = result.get("summary") or {}
    best = result.get("recommended_model") or {}
    gates = best.get("gates") or {}
    evidence = best.get("evidence") or {}
    bootstrap = evidence.get("bootstrap") or {}
    physics = result.get("physics_constraints") or {}
    physical = (physics.get("data_profile") or {}).get("summary") or {}
    open_set = result.get("open_set_decision") or {}
    design = result.get("experiment_design") or {}
    experiment = design.get("recommended") or {}
    anomalies = result.get("anomalies") or []
    cause_labels = (result.get("anomaly_attribution") or {}).get("cause_labels") or {}
    digest = {
        "task": "为科研决策简报撰写克制的边栏解读",
        "decision": {
            "abstained": bool(summary.get("abstained") or open_set.get("abstain")),
            "verdict": open_set.get("decision"),
            "h_other": open_set.get("h_other_probability"),
            "posterior_entropy": open_set.get("posterior_entropy"),
            "triggers": [
                TRIGGER_LABELS.get(item, item)
                for item in (open_set.get("triggers") or [])
            ],
        },
        "data": {
            "sample_count": summary.get("sample_count"),
            "temperature_range": summary.get("temperature_range"),
            "conversion_range": summary.get("conversion_range"),
            "anomaly_count": len(anomalies),
            "highest_anomaly_severity": _highest_severity(anomalies),
            "anomalies": [
                {
                    "temperature_c": item.get("temperature"),
                    "severity": item.get("severity"),
                    "likely_cause": cause_labels.get(item.get("conclusion"), item.get("conclusion")),
                }
                for item in anomalies[:2]
            ],
        },
        "selected_model": {
            "name": best.get("name"),
            "key": best.get("key"),
            "r2": best.get("r2"),
            "rmse": best.get("rmse"),
            "gate_status": best.get("gate_status"),
            "evidence_score": best.get("evidence_score"),
            "gates": {
                "science": (gates.get("science") or {}).get("status"),
                "statistics": (gates.get("statistics") or {}).get("status"),
                "identifiability": (gates.get("identifiability") or {}).get("status"),
            },
            "science_score": (gates.get("science") or {}).get("score"),
            "aicc": (gates.get("statistics") or {}).get("aicc"),
            "cv_rmse": (gates.get("statistics") or {}).get("cv_rmse"),
            "bootstrap_score": (gates.get("identifiability") or {}).get("score"),
            "bootstrap_samples": bootstrap.get("samples"),
            "max_prediction_std": (gates.get("identifiability") or {}).get("max_prediction_std"),
        },
        "physics": {
            "score": physical.get("score"),
            "boundary_violations": physical.get("boundary_violations"),
            "trend_violation_count": physical.get("trend_violation_count"),
            "projection_gap_max": physical.get("projection_gap_max"),
        },
        "experiment": {
            "temperature_c": experiment.get("temperature"),
            "predicted_conversion": experiment.get("predicted_conversion"),
            "expected_information_gain": experiment.get("expected_information_gain"),
            "estimated_cost": experiment.get("estimated_cost"),
            "region": _region_label(experiment.get("region")),
            "utility": experiment.get("utility"),
            "constraints": design.get("constraints") or {},
            "human_confirmation_required": design.get("human_confirmation_required"),
        },
    }
    safe_context = _safe_context(context)
    if safe_context:
        digest["context"] = safe_context
    return digest


def local_interpretation(result: dict[str, Any]) -> dict[str, str]:
    """Deterministic, evidence-grounded fallback used without an LLM."""

    summary = result.get("summary") or {}
    best = result.get("recommended_model") or {}
    open_set = result.get("open_set_decision") or {}
    experiment = (result.get("experiment_design") or {}).get("recommended") or {}
    anomalies = result.get("anomalies") or []
    abstained = bool(summary.get("abstained") or open_set.get("abstain"))
    h_other = _pct(open_set.get("h_other_probability"))
    temperature = _temperature(experiment.get("temperature"))
    region = _region_label(experiment.get("region"))
    name = str(best.get("name") or "当前推荐机制")
    highest = _highest_severity(anomalies)
    anomaly_count = len(anomalies)

    if abstained and highest in {"high", "critical"}:
        return {
            "note_title": "先核实异常，再谈机制",
            "note": (
                f"这批数据里最该先看的不是 R²，而是被系统保留的 {anomaly_count} 个异常点。"
                f"库外解释力 H_other 仍有 {h_other}；在复核批次与原始记录之前，"
                f"把“{name}”当作唯一结论并不稳妥。"
            ),
            "experiment_reason": (
                f"先复核异常，再用 {temperature}°C 的判别实验区分机制分歧；"
                "该点仍在当前安全与预算约束内。"
            ),
            "follow_up": "如果复核后异常点仍需保留，下一步该怎么判断？",
        }

    if abstained:
        anomaly_sentence = (
            f"此外还有 {anomaly_count} 个异常点待复核。" if anomaly_count else ""
        )
        return {
            "note_title": "拟合很好，证据还没闭合",
            "note": (
                f"{name} 的 R² 已达到 {_number(best.get('r2'), 4)}，"
                f"但库外解释力 H_other 仍有 {h_other}。{anomaly_sentence}"
                "与其把“拟合最好”当作结论，不如先补一次判别实验。"
            ),
            "experiment_reason": (
                f"{temperature}°C 是当前约束下信息价值最高的候选点，"
                "用来降低候选机制之间的分歧。"
            ),
            "follow_up": "如果补证实验仍没有缩小分歧，下一步应该收集什么数据？",
        }

    if anomaly_count:
        return {
            "note_title": "可以暂定，但别忽略异常",
            "note": (
                f"{name} 已通过全部门控，H_other 降至 {h_other}；"
                f"但本轮仍有 {anomaly_count} 个异常点待复核。"
                "现在可以形成暂定结论，下一步实验应同时检查机制边界与异常来源。"
            ),
            "experiment_reason": (
                f"{temperature}°C 位于{region}，可用来验证推荐机制的预测稳定性，"
                "同时观察异常是否会复现。"
            ),
            "follow_up": "如果异常在同一边界点复现，这个暂定结论还成立吗？",
        }

    return {
        "note_title": "证据足够，先给暂定结论",
        "note": (
            f"{name} 通过全部门控，H_other 降至 {h_other}，本轮也没有待复核异常。"
            "可以形成暂定结论；下一步更像是在验证机制边界，而不是继续堆候选模型。"
        ),
        "experiment_reason": (
            f"{temperature}°C 位于{region}，可在当前安全与预算约束内"
            "检验推荐机制的预测稳定性。"
        ),
        "follow_up": "什么结果出现时，这个暂定结论需要被推翻？",
    }


def _clean_text(value: Any, fallback: str, limit: int) -> str:
    if not isinstance(value, str):
        return fallback
    text = re.sub(r"\s+", " ", value).strip().strip("\"'“”")
    text = text.replace("**", "").replace("`", "")
    if not text:
        return fallback
    if len(text) <= limit:
        return text
    clipped = text[:limit]
    boundary = max(clipped.rfind(mark) for mark in "。；！？.!?")
    if boundary >= max(12, limit // 2):
        clipped = clipped[: boundary + 1]
    return clipped.rstrip("，,、；; ") + ("…" if clipped[-1:] not in "。！？.!?" else "")


def parse_interpretation(text: str, fallback: dict[str, str]) -> dict[str, str]:
    """Parse a model response, keeping every field safely bounded."""

    cleaned = str(text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    parsed: dict[str, Any] = {}
    if start >= 0 and end > start:
        try:
            candidate = json.loads(cleaned[start : end + 1])
            if isinstance(candidate, dict):
                parsed = candidate
        except json.JSONDecodeError:
            parsed = {}
    return {
        field: _clean_text(parsed.get(field), fallback[field], limit)
        for field, limit in FIELD_LIMITS.items()
    }


def _cache_key(result: dict[str, Any], context: dict[str, Any] | None = None) -> str:
    digest = build_interpretation_digest(result, context)
    encoded = json.dumps(digest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _get_cached(key: str) -> dict[str, Any] | None:
    now = time.time()
    with _CACHE_LOCK:
        stale = [item for item, (expires, _) in _CACHE.items() if expires <= now]
        for item in stale:
            _CACHE.pop(item, None)
        cached = _CACHE.get(key)
        if not cached:
            return None
        return dict(cached[1])


def _set_cached(key: str, payload: dict[str, Any]) -> None:
    with _CACHE_LOCK:
        _CACHE[key] = (time.time() + _CACHE_TTL_SECONDS, dict(payload))


def clear_interpretation_cache() -> None:
    with _CACHE_LOCK:
        _CACHE.clear()


def _build_messages(result: dict[str, Any], context: dict[str, Any] | None = None) -> list[dict[str, str]]:
    digest = build_interpretation_digest(result, context)
    return [
        {
            "role": "system",
            "content": (
                "你在为知构引擎的科研决策简报写一段边栏“研究解读”。"
                "把它想象成一位资深科研合作者在评审会后写给同事的便笺：有判断、有轻重、"
                "说人话，能让人一眼看到问题所在。不要写成分析报告摘要，不要像 AI 客服，"
                "不要营销腔，不堆形容词，不用感叹号，不用“综上所述 / 值得注意的是 / 当前样本覆盖”这类套话。"
                "只使用提供的分析摘要，绝不编造数字、机理、因果关系或实验结论。"
                "如果开放集触发拒答，要尊重拒答并落到“先补什么证据”；"
                "如果证据充分，也要明确这只是暂定结论。"
                "如果存在高严重度异常（highest_anomaly_severity 为 high 或 critical），"
                "note 必须先指出“先复核异常/原始记录”，再谈补证；experiment_reason 也应保留这一先后顺序。"
                "如果摘要中的 context 给出了案例名称、类别或响应定义（例如热电晶体退火、相转化、结晶、烧结），"
                "请使用这些领域词汇，不要把不同材料的响应都笼统称为转化率，也不要提到其他案例。"
                "note 的首句要自然带出这个实验场景或材料对象（如热电晶体退火、钙钛矿相转化、MOF 陈化、分子筛晶化、"
                "锂电正极煅烧、催化加氢），不要只写抽象统计判断。"
                "尽量使用实验负责人日常会说的话；避免“数据契约、门控、开放集、候选机制库、信息增益”等系统术语，"
                "除非上下文确实无可替代。"
                "输出严格 JSON 对象，不要 Markdown 代码块，不要额外说明，全部字段使用简体中文。"
                "字段要求："
                "note_title（8–16 个汉字）是一个有洞察的判断标题，不要只复述指标，不要用“证据不足”“外推区证据不足”这类标签；"
                "note（60–110 个汉字）先点出数据里最有张力的地方，再说明当前决定，全文最多引用 2 个数字，不要罗列全部指标；"
                "experiment_reason（28–60 个汉字）回答“为什么把下一次实验放在这里”，"
                "强调它在候选点中承担的作用（例如区分机制、降低不确定性、验证边界或安全余量），"
                "不要把指标表翻译成句子，最多引用 1 个数字；"
                "follow_up（10–30 个汉字）是一句自然、具体的追问，能让讨论继续下去。"
            ),
        },
        {
            "role": "user",
            "content": (
                "请根据以下真实分析摘要写研究解读。数值和结论只能引用摘要，"
                "不要改写推荐机制、H_other、实验温度或安全约束。\n"
                "语气参考（只学语气，不要照抄内容）：\n"
                "note_title: 漂亮的拟合，还不是定论\n"
                "note: 曲线已经贴得很近，但库外解释力仍接近四成。现在更适合用一次判别实验去分开候选机制，"
                "而不是把“拟合最好”当作结论。\n"
                "experiment_reason: 把实验放在外推边界附近，是为了用最小成本撬开候选机制之间的分歧，"
                "同时保留安全余量。\n"
                "follow_up: 如果这次实验没有分开候选机制，下一步该查哪一段数据？\n"
                + json.dumps(digest, ensure_ascii=False, separators=(",", ":"))
            ),
        },
    ]


def interpret_result(
    result: dict[str, Any],
    settings: DeepSeekSettings,
    *,
    completion: Callable[..., tuple[str, dict[str, Any]]] | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a local or DeepSeek-generated interpretation.

    ``completion`` is injectable for tests.  Failures never propagate: the demo
    falls back to the deterministic note so a network problem cannot break the
    decision workbench.
    """

    fallback = local_interpretation(result)
    if not settings.enabled:
        return {
            **fallback,
            "source": "local",
            "cached": False,
            "llm": settings.public_state(mode="local_fallback"),
        }

    key = _cache_key(result, context)
    cached = _get_cached(key)
    if cached:
        return {**cached, "cached": True}

    call = completion or _post_chat_completion
    fast_settings = replace(
        settings,
        timeout=min(float(settings.timeout), 18.0),
        max_tokens=min(int(settings.max_tokens), 560),
        temperature=min(max(float(settings.temperature), 0.2), 0.65),
    )
    try:
        text, meta = call(fast_settings, _build_messages(result, context))
        parsed = parse_interpretation(text, fallback)
        payload = {**parsed, "source": "deepseek", "llm": meta}
        _set_cached(key, payload)
        return {**payload, "cached": False}
    except DeepSeekAPIError as exc:
        return {
            **fallback,
            "source": "local_fallback",
            "cached": False,
            "fallback_reason": "deepseek_unavailable",
            "llm": settings.public_state(mode="error", error=str(exc)),
        }
    except Exception as exc:  # Defensive: interpretation must never break analysis.
        return {
            **fallback,
            "source": "local_fallback",
            "cached": False,
            "fallback_reason": "interpretation_error",
            "llm": settings.public_state(mode="error", error=str(exc)),
        }
