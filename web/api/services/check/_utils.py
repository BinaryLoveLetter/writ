"""Metadata-only chapter self-check remediation plan."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

from llm_client import LLMClient
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one, get_connection


from ._constants import *

def _skipped_queue_result(item: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "skipped",
        "reason": reason,
        "saved": False,
        "llm_call_performed": False,
        "content_included": False,
        "check_result_included": False,
    }

def _failed_queue_result(item: dict[str, Any], error: Any) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "failed",
        "error": _safe_error_summary(error),
        "saved": False,
        "llm_call_performed": False,
        "content_included": False,
        "check_result_included": False,
    }

def _redact_sensitive_text(value: str) -> str:
    cleaned = value
    for pattern in SECRET_PATTERNS:
        cleaned = pattern.sub("[redacted-secret]", cleaned)
    return cleaned

def _sanitize_event_payload(value: Any) -> Any:
    if isinstance(value, str):
        return _redact_sensitive_text(value)
    if isinstance(value, list):
        return [_sanitize_event_payload(item) for item in value]
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(token in lowered for token in ("api_key", "apikey", "secret", "token", "password")):
                sanitized[key] = "[redacted-secret]"
            else:
                sanitized[key] = _sanitize_event_payload(item)
        return sanitized
    return value

def _min_required_score(novel: dict[str, Any]) -> float:
    threshold_name = novel.get("quality_threshold") or "标准模式"
    preset = QUALITY_THRESHOLD_PRESETS.get(threshold_name, QUALITY_THRESHOLD_PRESETS["标准模式"])
    return float(preset["min_overall_score"])

def _load_json_dict(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        loaded = json.loads(str(raw))
        return loaded if isinstance(loaded, dict) else {}
    except json.JSONDecodeError:
        return {}

def _safe_error_summary(error: Any) -> str:
    message = str(error or "")
    safe_fragments = (
        "confirm_llm",
        "confirm_apply",
        "confirm_rollback",
        "max_llm_calls",
        "no low-score self-check chapter found",
        "chapter content is empty",
        "draft_content is empty",
        "revision draft is empty",
        "revision draft exceeds",
        "auto_apply=true",
        "not found",
        "not rollbackable",
    )
    if any(fragment in message for fragment in safe_fragments):
        return message[:160]
    error_type = type(error).__name__ if not isinstance(error, str) else "Error"
    return f"{error_type}: details redacted"

def _is_revision_batch_recoverable(batch: dict[str, Any]) -> bool:
    status = batch.get("status") or ""
    if status not in {"pending", "running"}:
        return False
    if _is_revision_batch_lease_active(batch):
        return False
    updated_at = _parse_timestamp(batch.get("updated_at") or batch.get("created_at") or "")
    if not updated_at:
        return False
    elapsed = datetime.now(timezone.utc) - updated_at
    return elapsed.total_seconds() >= REVISION_BATCH_STALE_AFTER_SECONDS

def _is_revision_batch_lease_active(batch: dict[str, Any]) -> bool:
    lease_expires_at = _parse_timestamp(batch.get("lease_expires_at") or "")
    if not lease_expires_at:
        return False
    return lease_expires_at > datetime.now(timezone.utc)

def _parse_timestamp(value: str) -> datetime | None:
    if not value:
        return None
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

def _utc_after(seconds: int) -> str:
    safe_seconds = max(1, int(seconds or REVISION_BATCH_LEASE_SECONDS))
    return (datetime.now(timezone.utc) + timedelta(seconds=safe_seconds)).isoformat(
        timespec="seconds"
    ).replace("+00:00", "Z")

def _score_from_result(parsed: dict[str, Any], rating: Any) -> float | None:
    score = parsed.get("overall_score")
    if score is not None:
        try:
            return float(score)
        except (TypeError, ValueError):
            return None
    if rating in {"PASS", "excellent", "good"}:
        return 85.0
    if rating in {"PARTIAL", "qualified", "fair"}:
        return 70.0
    if rating in {"FAIL", "needs_edit", "bad"}:
        return 50.0
    return None
