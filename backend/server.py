from __future__ import annotations

import asyncio
import json
import os
import re
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from zhi_engine.analysis import analyze_dataset, build_report_markdown, demo_dataset
from zhi_engine.chat import compose_answer, infer_intent
from zhi_engine.deepseek_client import DeepSeekAPIError, DeepSeekSettings, generate_deepseek_answer, load_deepseek_settings
from zhi_engine.interpretation import interpret_result
from zhi_engine.reporting import build_report_docx
from zhi_engine.scenarios import demo_scenarios, get_scenario, scenario_catalog
from zhi_engine.store import ConversationStore, EphemeralConversationStore


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
ASSETS = STATIC / "assets"
DATA = ROOT / "data"

if os.environ.get("VERCEL"):
    os.environ.setdefault("ZHIGOU_ENV", "production")

app = FastAPI(title="Zhigou Engine", version="0.7.0")
app.mount("/assets", StaticFiles(directory=ASSETS), name="assets")


@dataclass
class Runtime:
    store: ConversationStore | EphemeralConversationStore
    deepseek: DeepSeekSettings
    deployment_mode: str = "production"
    database_mode: str = "external"
    configuration_warning: str | None = None


_runtime: Runtime | None = None
_runtime_lock = threading.Lock()


def _clean_optional(value: object | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _deployment_mode() -> str:
    return os.environ.get("ZHIGOU_ENV", "production").strip().lower() or "production"


def _get_runtime() -> Runtime:
    global _runtime
    if _runtime is not None:
        return _runtime
    with _runtime_lock:
        if _runtime is None:
            deployment_mode = _deployment_mode()
            production = deployment_mode in {"prod", "production"}
            deepseek = load_deepseek_settings()
            require_deepseek = _env_bool("ZHIGOU_REQUIRE_DEEPSEEK", production)
            if require_deepseek and not deepseek.enabled:
                raise HTTPException(
                    status_code=500,
                    detail={"error": "服务未完成生产配置", "detail": "请配置 DEEPSEEK_API_KEY。"},
                )

            database_url = _clean_optional(os.environ.get("ZHIGOU_DATABASE_URL"))
            require_external_db = _env_bool("ZHIGOU_REQUIRE_EXTERNAL_DB", False)
            if not database_url and require_external_db:
                raise HTTPException(
                    status_code=500,
                    detail={"error": "服务未完成生产配置", "detail": "请配置 ZHIGOU_DATABASE_URL。"},
                )

            if database_url:
                try:
                    store: ConversationStore | EphemeralConversationStore = ConversationStore(
                        database_url,
                        legacy_json_path=DATA / "conversations.json",
                    )
                    database_mode = "external"
                    configuration_warning = None
                except Exception as exc:
                    if require_external_db:
                        raise HTTPException(
                            status_code=500,
                            detail={"error": "数据库连接失败", "detail": str(exc)},
                        ) from exc
                    store = EphemeralConversationStore()
                    database_mode = "ephemeral"
                    configuration_warning = "数据库暂不可用，已切换为临时会话模式；分析与智能对话可用，但历史不会持久保存。"
            else:
                store = EphemeralConversationStore()
                database_mode = "ephemeral"
                configuration_warning = "未配置外部数据库，当前使用临时会话模式；分析与智能对话可用，但历史不会持久保存。"

            _runtime = Runtime(
                store=store,
                deepseek=deepseek,
                deployment_mode=deployment_mode,
                database_mode=database_mode,
                configuration_warning=configuration_warning,
            )
    return _runtime


@app.exception_handler(HTTPException)
async def _http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        return JSONResponse(exc.detail, status_code=exc.status_code)
    return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)


@app.exception_handler(Exception)
async def _exception_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse({"error": "server error", "detail": str(exc)}, status_code=500)


async def _read_payload(request: Request) -> dict[str, Any]:
    body = await request.body()
    if not body:
        return {}
    try:
        payload = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail={"error": str(exc)}) from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail={"error": "request body must be a JSON object"})
    return payload


def _request_history(payload: dict[str, Any]) -> list[dict[str, str]]:
    raw_history = payload.get("history")
    if not isinstance(raw_history, list):
        return []
    history: list[dict[str, str]] = []
    for item in raw_history[-20:]:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", ""))
        content = str(item.get("content", "")).strip()
        if role not in {"user", "assistant"} or not content:
            continue
        history.append(
            {
                "role": role,
                "content": content[:4000],
                "time": str(item.get("time", "")),
            }
        )
    return history


def _unwrap_latex_command(text: str, command: str) -> str:
    token = f"\\{command}{{"
    chunks: list[str] = []
    index = 0
    while index < len(text):
        start = text.find(token, index)
        if start == -1:
            chunks.append(text[index:])
            break
        chunks.append(text[index:start])
        body_start = start + len(token)
        cursor = body_start
        depth = 1
        while cursor < len(text):
            char = text[cursor]
            escaped = cursor > 0 and text[cursor - 1] == "\\"
            if char == "{" and not escaped:
                depth += 1
            elif char == "}" and not escaped:
                depth -= 1
                if depth == 0:
                    break
            cursor += 1
        if depth == 0:
            chunks.append(text[body_start:cursor])
            index = cursor + 1
        else:
            chunks.append(text[start:])
            break
    return "".join(chunks)


def _normalize_assistant_text(text: str) -> str:
    normalized = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\\\\", "\\")
    normalized = re.sub(r"\bDeepSeek\b", "智能引擎", normalized, flags=re.IGNORECASE)
    normalized = _unwrap_latex_command(normalized, "boxed")
    normalized = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"(\1) / (\2)", normalized)
    normalized = normalized.replace("\\begin{aligned}", "").replace("\\end{aligned}", "")
    normalized = normalized.replace("\\[", "").replace("\\]", "")
    normalized = normalized.replace("$$", "")
    normalized = normalized.replace("\\times", "×").replace("\\cdot", "·").replace("\\pm", "±")
    normalized = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", normalized)
    normalized = re.sub(r"_\{([^{}]+)\}", r"_\1", normalized)
    normalized = normalized.replace("\\left", "").replace("\\right", "")
    normalized = normalized.replace("\\,", " ").replace("\\;", " ")
    normalized = re.sub(r"(?<=\d)([A-Za-z])", r" * \1", normalized)
    normalized = re.sub(r"\)([A-Za-z])", r") * \1", normalized)
    return normalized.strip()


@lru_cache(maxsize=1)
def _demo_analysis() -> dict[str, Any]:
    return analyze_dataset(demo_dataset())


@lru_cache(maxsize=1)
def _demo_scenarios() -> list[dict[str, Any]]:
    return demo_scenarios()


def _bootstrap_payload(runtime: Runtime | None = None) -> dict[str, Any]:
    sample_result = _demo_analysis()
    scenarios = _demo_scenarios()
    payload = {
        "deployment_mode": runtime.deployment_mode if runtime else _deployment_mode(),
        "database_mode": runtime.database_mode if runtime else "unconfigured",
        "llm_provider": runtime.deepseek.public_state() if runtime else load_deepseek_settings().public_state(mode="offline_demo"),
        "conversations": runtime.store.list_conversations() if runtime else [],
        "dataset": demo_dataset(),
        "demo_scenarios": scenarios,
        "case_library": scenario_catalog(scenarios),
        "themes": [
            {"key": "dark", "name": "暗黑"},
            {"key": "light", "name": "白蓝"},
            {"key": "blue", "name": "深蓝"},
        ],
        "subscription_plans": [
            {"key": "basic", "name": "基础版", "price": "0 元", "desc": "适合体验与课堂演示。"},
            {"key": "pro", "name": "专业版", "price": "49 元/月", "desc": "解锁完整分析、历史和 DOCX 报告。"},
            {"key": "enterprise", "name": "企业版", "price": "定制", "desc": "适合实验室和私有化部署。"},
        ],
        "core_technologies": sample_result["core_technologies"],
        "workflow": sample_result["workflow"],
        "application_scenarios": sample_result["application_scenarios"],
        "engine_profile": sample_result["engine_profile"],
        "physics_constraints": sample_result["physics_constraints"],
        "symbolic_regression_layer": sample_result["symbolic_regression_layer"],
        "hypothesis_ranking": sample_result["hypothesis_ranking"],
        "evidence_gates": sample_result["evidence_gates"],
        "open_set_decision": sample_result["open_set_decision"],
        "experiment_design": sample_result["experiment_design"],
        "data_contract": sample_result["data_contract"],
        "audit": sample_result["audit"],
    }
    if runtime and runtime.configuration_warning:
        payload["configuration_warning"] = runtime.configuration_warning
    return payload


@app.get("/api/bootstrap")
async def bootstrap():
    try:
        return _bootstrap_payload(_get_runtime())
    except Exception as exc:
        payload = _bootstrap_payload()
        payload["configuration_warning"] = f"服务配置不完整，当前仅返回离线演示能力：{exc}"
        return payload


@app.get("/api/health")
async def health() -> JSONResponse:
    try:
        runtime = _get_runtime()
    except Exception as exc:
        return JSONResponse(
            {
                "status": "degraded",
                "service": "zhigou-engine",
                "detail": str(exc),
            },
            status_code=503,
        )
    return JSONResponse(
        {
            "status": "ok",
            "service": "zhigou-engine",
            "deployment_mode": runtime.deployment_mode,
            "database_mode": runtime.database_mode,
            "persistence_enabled": runtime.database_mode == "external",
            "deepseek_configured": runtime.deepseek.enabled,
            "deepseek_model": runtime.deepseek.model,
            "configuration_warning": runtime.configuration_warning,
        }
    )


@app.get("/api/scenarios")
async def scenarios() -> JSONResponse:
    return JSONResponse(scenario_catalog(_demo_scenarios()))


@app.get("/api/scenarios/{scenario_id}")
async def scenario(scenario_id: str) -> JSONResponse:
    item = get_scenario(scenario_id, _demo_scenarios())
    if item is None:
        raise HTTPException(status_code=404, detail={"error": "scenario not found"})
    return JSONResponse(item)


@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> JSONResponse:
    conversation = _get_runtime().store.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail={"error": "conversation not found"})
    return JSONResponse(conversation)


@app.post("/api/analyze")
async def analyze(request: Request) -> JSONResponse:
    payload = await _read_payload(request)
    try:
        dataset = payload.get("dataset") or demo_dataset()
        result = analyze_dataset(dataset)
        _get_runtime().store.record_analysis(
            source="manual",
            dataset=dataset,
            result=result,
            conversation_id=_clean_optional(payload.get("conversationId")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error": str(exc)}) from exc
    return JSONResponse(result)


@app.post("/api/interpret")
async def interpret(request: Request) -> JSONResponse:
    payload = await _read_payload(request)
    result = payload.get("result")
    if not isinstance(result, dict) or not result.get("summary"):
        try:
            result = analyze_dataset(payload.get("dataset") or demo_dataset())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={"error": str(exc)}) from exc
    context = payload.get("context")
    response = await asyncio.to_thread(
        interpret_result,
        result,
        _get_runtime().deepseek,
        context=context if isinstance(context, dict) else None,
    )
    return JSONResponse(response)


@app.post("/api/chat")
async def chat(request: Request) -> JSONResponse:
    payload = await _read_payload(request)
    text = str(payload.get("message", "")).strip()
    if not text:
        raise HTTPException(status_code=400, detail={"error": "message is required"})

    runtime = _get_runtime()
    conversation_id = str(payload.get("conversationId") or uuid.uuid4())
    dataset = payload.get("dataset") or demo_dataset()
    try:
        result = analyze_dataset(dataset)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error": str(exc)}) from exc

    intent = infer_intent(text)
    local_answer = compose_answer(intent, result)
    existing_conversation = runtime.store.get_conversation(conversation_id)
    request_history = _request_history(payload)
    conversation_context = existing_conversation or ({"messages": request_history} if request_history else None)
    answer = local_answer
    llm_meta = runtime.deepseek.public_state(mode="local_fallback")
    if runtime.deepseek.enabled:
        try:
            answer, llm_meta = generate_deepseek_answer(
                settings=runtime.deepseek,
                user_text=text,
                intent=intent,
                result=result,
                conversation=conversation_context,
            )
        except DeepSeekAPIError as exc:
            llm_meta = runtime.deepseek.public_state(mode="error", error=str(exc))
            answer = local_answer

    answer = _normalize_assistant_text(answer)
    user_message = {"role": "user", "content": text, "time": datetime.now().isoformat(timespec="seconds")}
    assistant_message = {
        "role": "assistant",
        "content": answer,
        "time": datetime.now().isoformat(timespec="seconds"),
        "result": result,
        "intent": intent,
        "llm": llm_meta,
    }
    conversation = runtime.store.append_messages(
        conversation_id,
        user_message,
        assistant_message,
        plan=payload.get("plan"),
        theme=payload.get("theme"),
    )
    if runtime.database_mode == "ephemeral" and existing_conversation is None and request_history:
        conversation["messages"] = [*request_history, *conversation.get("messages", [])]
    runtime.store.record_analysis(source="chat", dataset=dataset, result=result, conversation_id=conversation_id)
    return JSONResponse({"conversation": conversation, "result": result, "intent": intent, "llm": llm_meta})


@app.post("/api/report")
async def report(request: Request) -> Response:
    payload = await _read_payload(request)
    try:
        result = payload.get("result") or analyze_dataset(payload.get("dataset") or demo_dataset())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error": str(exc)}) from exc

    title = str(payload.get("title") or "知构引擎科研分析报告")
    format_name = str(payload.get("format") or "docx").lower()
    _get_runtime().store.record_report(
        title=title,
        result=result,
        report_format=format_name,
        conversation_id=_clean_optional(payload.get("conversationId")),
    )

    if format_name == "markdown":
        body = build_report_markdown(result, title).encode("utf-8")
        return Response(
            body,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="zhigou-analysis-report.md"'},
        )

    body = build_report_docx(result, title, logo_path=ASSETS / "logo-report.png")
    return Response(
        body,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="zhigou-analysis-report.docx"'},
    )


def _static_response(relative_path: str) -> FileResponse:
    requested = "index.html" if relative_path in {"", "/"} else relative_path
    target = (STATIC / requested).resolve()
    try:
        target.relative_to(STATIC.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"error": "file not found"}) from exc
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail={"error": "file not found"})
    return FileResponse(target)


@app.get("/")
def index() -> FileResponse:
    return _static_response("index.html")


@app.get("/{path:path}")
def static_files(path: str) -> FileResponse:
    return _static_response(path)
