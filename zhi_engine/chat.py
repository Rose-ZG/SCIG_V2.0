"""Deterministic, evidence-grounded answers for the local research assistant.

The answers below are intentionally derived from the current analysis result.
They keep the prototype useful without an external LLM and make the commercial
demo repeatable.  When DeepSeek is configured it receives the same result and
can produce a richer wording, while this module remains the safe fallback.
"""

from __future__ import annotations

from typing import Any


TRIGGER_LABELS = {
    "extrapolation_disagreement": "外推区机制分歧",
    "structured_residual_or_anomaly_pressure": "结构化残差 / 异常压力",
    "no_hypothesis_passed_all_gates": "没有候选机制通过全部门控",
}

CONCLUSION_LABELS = {
    "entry_error": "录入问题",
    "measurement_error": "测量误差",
    "model_mismatch": "模型失配",
    "mechanism_change": "候选机制变化",
}

REGION_LABELS = {
    "interpolation": "观测区间内",
    "extrapolation": "外推区间",
}


def infer_intent(text: str) -> str:
    lowered = text.lower()
    if any(word in text for word in ("报告", "汇报", "总结", "docx")):
        return "report"
    if any(
        word in text
        for word in ("拒答", "开放集", "h_other", "证据不够", "证据不足", "补证", "为什么不建议", "为什么仍不建议")
    ):
        return "open_set"
    if any(
        word in text
        for word in ("下一实验", "下一步实验", "实验设计", "实验点", "信息增益", "做什么实验", "怎么设计实验")
    ):
        return "experiment"
    if any(word in text for word in ("物理约束", "约束校验", "边界", "单调", "可行域")):
        return "physics"
    if any(word in text for word in ("符号回归", "符号", "候选方程", "机理解释", "公式")) or any(
        word in lowered for word in ("symbolic", "llm")
    ):
        return "symbolic"
    if any(word in text for word in ("假设", "排行", "排名", "排序", "推荐")):
        return "ranking"
    if any(word in text for word in ("曲线", "拟合", "模型", "动力学")) or any(
        word in lowered for word in ("fit", "curve", "model")
    ):
        return "fit"
    if any(word in text for word in ("异常", "离群", "问题", "偏差")):
        return "anomaly"
    if any(word in text for word in ("工作流", "agent", "api", "接入", "审计")):
        return "workflow"
    if any(word in text for word in ("订阅", "升级", "套餐")):
        return "subscription"
    if any(word in text for word in ("主题", "白蓝", "深蓝", "暗黑")):
        return "theme"
    return "general"


def _percent(value: Any) -> str:
    try:
        return f"{float(value) * 100:.1f}%"
    except (TypeError, ValueError):
        return "-"


def _number(value: Any, digits: int = 3) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return "-"


def compose_answer(intent: str, result: dict[str, Any]) -> str:
    best = result.get("recommended_model") or {}
    summary = result.get("summary") or {}
    physics = result.get("physics_constraints") or {}
    physics_summary = (physics.get("data_profile") or {}).get("summary") or {}
    open_set = result.get("open_set_decision") or {}
    design = result.get("experiment_design") or {}
    recommended_experiment = design.get("recommended") or {}
    evidence = best.get("evidence") or {}
    bootstrap = evidence.get("bootstrap") or {}
    gates = best.get("gates") or {}
    abstained = bool(summary.get("abstained") or open_set.get("abstain"))
    triggers = [
        TRIGGER_LABELS.get(item, item)
        for item in open_set.get("triggers", [])
    ]

    if intent == "report":
        return (
            "当前分析已整理成可交付报告。点击右上角“生成报告”可预览正文，"
            "并下载 DOCX 或 Markdown。报告会保留拒答状态、数据指纹、随机种子和人工确认要求。"
        )
    if intent == "open_set":
        verdict = "触发开放集拒答，暂不形成唯一机制结论" if abstained else "未触发开放集拒答，可形成暂定结论"
        trigger_text = "、".join(triggers) if triggers else "没有额外触发项"
        return (
            f"当前系统{verdict}。H_other = {_percent(open_set.get('h_other_probability'))}，"
            f"对照 35% 的开放集阈值；后验熵为 {_number(open_set.get('posterior_entropy'), 3)}。"
            f"本次触发因素：{trigger_text}。"
            "H_other 表示候选机制库之外的剩余解释力，是可解释的启发式概率，不是经领域校准的真实因果概率。"
            "因此当证据存在冲突时，系统宁可建议补证，也不强制给出唯一答案。"
        )
    if intent == "experiment":
        temperature = recommended_experiment.get("temperature")
        region = REGION_LABELS.get(
            str(recommended_experiment.get("region", "")),
            recommended_experiment.get("region", "-"),
        )
        if temperature is None:
            return "当前分析没有生成可用的实验建议，请先检查数据契约或重新运行分析。"
        candidates = design.get("candidates") or []
        next_candidates = "、".join(
            f"{float(item.get('temperature', 0)):.1f}°C"
            for item in candidates[1:3]
            if item.get("temperature") is not None
        )
        follow_up = f"；备选点依次为 {next_candidates}" if next_candidates else ""
        return (
            f"建议下一实验点为 {float(temperature):.1f}°C（{region}）。"
            f"该点预计转化率 {_percent(recommended_experiment.get('predicted_conversion'))}，"
            f"期望信息增益 {_number(recommended_experiment.get('expected_information_gain'), 3)}，"
            f"估算成本 {_number(recommended_experiment.get('estimated_cost'), 2)}{follow_up}。"
            "该点满足当前温度、安全、预算与成本权重约束；系统只给建议，不直接控制设备，执行前仍需研究人员和安全负责人确认。"
        )
    if intent == "physics":
        return (
            "科学约束门控已完成："
            f"数据物理评分 {_number(physics_summary.get('score', summary.get('physics_score')), 1)}，"
            f"边界越界 {physics_summary.get('boundary_violations', 0)} 个，"
            f"单调违例 {physics_summary.get('trend_violation_count', 0)} 个，"
            f"可行域投影最大修正 {_number(physics_summary.get('projection_gap_max'), 3)}。"
            f"推荐机制“{best.get('name', '-')}”的科学约束评分为 {_number((best.get('constraint') or {}).get('score'), 1)}。"
            "所有原始实验值只读保留，异常点只标记、不删除。"
        )
    if intent == "symbolic":
        symbolic = result.get("symbolic_regression_layer") or {}
        best_formula = symbolic.get("best_formula") or {}
        formula = best_formula.get("equation") or best.get("equation") or "-"
        names = "、".join(model.get("name", "-") for model in (result.get("models") or [])[:3])
        return (
            "符号回归层在受限的 + - * / 表达式池中生成并评估候选公式，"
            f"当前靠前的候选包括 {names}。"
            f"当前推荐公式为：{formula}。"
            "公式求值采用受限语法树，不允许任意 Python 执行；完整参数与拟合指标可在“候选机制排行”中查看。"
        )
    if intent == "ranking":
        items = (result.get("hypothesis_ranking") or {}).get("items") or []
        top = items[0] if items else best
        pass_count = int(summary.get("models_passing_all_gates") or 0)
        return (
            f"候选机制排行第 1 名是“{top.get('name', '-')}”，"
            f"综合证据分 {_number(top.get('evidence_score'), 1)}，R² = {_number(top.get('r2'), 4)}，"
            f"交叉验证 RMSE = {_number(top.get('cv_rmse'), 4)}。"
            f"当前共有 {summary.get('sample_count', '-')} 个样本、{len(items) or len(result.get('models') or [])} 个候选机制，"
            f"其中 {pass_count} 个通过全部门控。"
        )
    if intent == "fit":
        return (
            f"基于当前数据，系统推荐“{best.get('name', '-')}”："
            f"R² = {_number(best.get('r2'), 4)}，RMSE = {_number(best.get('rmse'), 4)}，"
            f"交叉验证 RMSE = {_number(evidence.get('cv_rmse'), 4)}。"
            f"显式公式为：{best.get('equation', '-')}。"
            f"综合证据置信度为 {_percent(summary.get('confidence'))}，但拟合优度不等于机制成立，仍需结合开放集判断。"
        )
    if intent == "anomaly":
        anomalies = result.get("anomalies") or []
        if not anomalies:
            return "本次数据未发现需要标记的异常点；系统仍保留原始值、单位和来源字段，便于后续追溯。"
        labels = (result.get("anomaly_attribution") or {}).get("cause_labels") or CONCLUSION_LABELS
        items = "；".join(
            f"{_number(item.get('temperature'), 1)}°C（严重度 {item.get('severity', '-')}，"
            f"倾向“{labels.get(item.get('conclusion'), item.get('conclusion', '-'))}”）"
            for item in anomalies[:3]
        )
        return (
            f"当前识别到 {summary.get('anomaly_count', len(anomalies))} 个异常点：{items}。"
            "异常点均保留在原始数据中，不会被静默删除。建议先复核对应批次、原始记录与仪器校准，再决定是否复测。"
        )
    if intent == "workflow":
        titles = " → ".join(step.get("title", "") for step in (result.get("workflow") or []))
        trace = " → ".join((result.get("audit") or {}).get("decision_trace") or [])
        chain = titles or trace or "数据契约 → 物理约束 → 统计证据 → 稳定性 → 开放集 → 实验设计"
        return (
            f"当前判断流程为：{chain}。"
            f"数据 SHA-256 前缀为 {(result.get('audit') or {}).get('data_sha256', '-')[:12]}，"
            f"随机种子为 {(result.get('audit') or {}).get('random_seed', '-')}，"
            "完整决策轨迹与原始值均可在“数据与审计”区查看。"
        )
    if intent == "subscription":
        return "当前是面向商业演示的科研决策原型，聚焦证据链、实验建议与报告交付，不展示订阅或付费入口。"
    if intent == "theme":
        return "当前演示工作台采用统一的浅色证据界面，保证投屏、打印与报告导出的视觉一致性。"
    if abstained:
        decision_text = f"开放集未通过（H_other {_percent(open_set.get('h_other_probability'))}），建议先补证"
    else:
        decision_text = f"开放集通过（H_other {_percent(open_set.get('h_other_probability'))}），可形成暂定结论"
    return (
        f"当前首推“{best.get('name', '-')}”，拟合 R² = {_number(best.get('r2'), 4)}；"
        f"{decision_text}。下一实验建议点为 {_number(recommended_experiment.get('temperature'), 1)}°C。"
        "你可以继续问我：为什么触发拒答、解释当前拟合公式、检查物理约束，或下一步实验怎么做。"
    )
