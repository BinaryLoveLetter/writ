"""生成前 provider/API 可用性预检。

本模块复用项目现有 LLMRouter，不直接拼接 provider 接口。
返回结果只包含元信息和脱敏错误，不记录、不返回 API Key。
"""

from __future__ import annotations

import re
import time
from typing import Any


SAFE_PROMPT = "只回复 OK 两个字母，用于本地生成前连通性预检。"
SAFE_SYSTEM_PROMPT = "你是连通性检查助手。只返回 OK。"


def classify_provider_error(error: BaseException | str) -> dict[str, Any]:
    """把 provider 异常归类成可操作错误。"""
    raw = str(error or "")
    lower = raw.lower()

    if _contains_any(lower, ["timeout", "timed out", "read timed out", "超时"]):
        return _classification("timeout", raw, retryable=True)
    if _contains_any(lower, ["rate limit", "too many requests", "429", "限流", "频率"]):
        return _classification("rate_limited", raw, retryable=True)
    if _contains_any(lower, [
        "quota",
        "insufficient_quota",
        "billing",
        "余额",
        "额度",
        "用量上限",
        "token plan",
        "tokens limit",
    ]):
        return _classification("quota_exceeded", raw, retryable=False)
    if _contains_any(lower, [
        "unauthorized",
        "invalid api key",
        "incorrect api key",
        "authentication",
        "401",
        "403",
        "鉴权",
        "认证",
        "无效的 api key",
        "api key invalid",
    ]):
        return _classification("auth_failed", raw, retryable=False)
    if _contains_any(lower, [
        "model_not_found",
        "model not found",
        "does not exist",
        "not found",
        "404",
        "模型不存在",
        "未知模型",
    ]):
        return _classification("model_not_found", raw, retryable=False)
    if _contains_any(lower, [
        "connection",
        "connecterror",
        "connection refused",
        "dns",
        "name resolution",
        "network",
        "网络",
        "连接失败",
    ]):
        return _classification("network_error", raw, retryable=True)
    return _classification("unknown_provider_error", raw, retryable=False)


async def run_provider_preflight(
    *,
    router: Any | None = None,
    task_type: str = "generation",
    timeout_seconds: float = 20.0,
) -> dict[str, Any]:
    """执行一次最小 LLM 请求，验证生成前 provider 是否可用。"""
    started = time.perf_counter()
    metadata = _router_metadata(router, task_type)
    try:
        if router is None:
            from llm_client import get_router
            router = get_router()
            metadata = _router_metadata(router, task_type)

        response = await router.async_generate_text(
            task_type,
            prompt=SAFE_PROMPT,
            system_prompt=SAFE_SYSTEM_PROMPT,
            max_tokens=8,
            temperature=0,
            retry_count=1,
            timeout=timeout_seconds,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        response_text = str(response or "").strip()
        if not response_text:
            return {
                "success": False,
                "status": "failed",
                "category": "empty_response",
                "retryable": True,
                "operator_message": "Provider 返回空内容，建议稍后重试或检查模型兼容性。",
                "task_type": task_type,
                "latency_ms": latency_ms,
                **metadata,
            }
        return {
            "success": True,
            "status": "ok",
            "category": "ok",
            "retryable": False,
            "operator_message": "Provider 最小生成请求通过。",
            "task_type": task_type,
            "latency_ms": latency_ms,
            "response_preview": _sanitize_error(response_text)[:32],
            **metadata,
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        classified = classify_provider_error(exc)
        return {
            "success": False,
            "status": "failed",
            "task_type": task_type,
            "latency_ms": latency_ms,
            **metadata,
            **classified,
        }


def _router_metadata(router: Any | None, task_type: str) -> dict[str, Any]:
    if router is None:
        return {
            "client_type": "",
            "model": "",
            "has_base_url": False,
            "parallel_enabled": False,
        }
    try:
        client = router.get_client(task_type)
    except Exception:
        client = None
    model = str(getattr(client, "model", "") or "") if client is not None else ""
    base_url = str(getattr(client, "base_url", "") or "") if client is not None else ""
    parallel_info = {}
    try:
        if hasattr(router, "get_parallel_info"):
            parallel_info = router.get_parallel_info() or {}
    except Exception:
        parallel_info = {}
    return {
        "client_type": type(client).__name__ if client is not None else "",
        "model": model,
        "has_base_url": bool(base_url),
        "parallel_enabled": bool(parallel_info.get("enabled", False)),
    }


def _classification(category: str, raw_error: str, *, retryable: bool) -> dict[str, Any]:
    return {
        "category": category,
        "retryable": retryable,
        "operator_message": _operator_message(category),
        "error_hint": _sanitize_error(raw_error)[:300],
    }


def _operator_message(category: str) -> str:
    messages = {
        "auth_failed": "鉴权失败：检查 API Key 是否有效、是否填入当前 provider、是否被服务商禁用。",
        "quota_exceeded": "额度不足或套餐用量触顶：更换 Key、充值、等待额度恢复，或切换 provider。",
        "model_not_found": "模型不可用：检查模型名是否存在、当前 Key 是否有模型权限、base_url 是否匹配。",
        "rate_limited": "请求被限流：降低并发、降低每分钟请求数，或稍后重试。",
        "timeout": "请求超时：检查网络、provider 状态或调高预检超时。",
        "network_error": "网络连接失败：检查 base_url、代理、防火墙和 DNS。",
        "unknown_provider_error": "未知 provider 错误：查看脱敏 error_hint，再决定是否更换模型或 provider。",
    }
    return messages.get(category, "Provider 预检失败。")


def _sanitize_error(text: str) -> str:
    sanitized = str(text or "")
    patterns = [
        r"sk-[A-Za-z0-9_\-]{8,}",
        r"cpa-[A-Za-z0-9_\-]{8,}",
        r"Bearer\s+[A-Za-z0-9_\-\.]+",
        r"Authorization:\s*[A-Za-z0-9_\-\.\s]+",
        r"(api(?:[_\-\s]+)?key\s*[=:]\s*)[A-Za-z0-9_\-]{8,}",
        r"([A-Fa-f0-9]{32,})",
    ]
    for pattern in patterns:
        sanitized = re.sub(pattern, _redact_match, sanitized, flags=re.IGNORECASE)
    return sanitized


def _redact_match(match: re.Match[str]) -> str:
    if match.lastindex:
        return f"{match.group(1)}[REDACTED]"
    return "[REDACTED]"


def _contains_any(text: str, needles: list[str]) -> bool:
    return any(needle in text for needle in needles)
