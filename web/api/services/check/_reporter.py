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
from ._utils import (
    _utc_now, _redact_sensitive_text, _sanitize_event_payload,
    _load_json_dict, _is_revision_batch_recoverable, _is_revision_batch_lease_active,
)

def get_low_score_revision_batch(batch_id: str) -> dict[str, Any]:
    """Return metadata-only status for a low-score revision batch."""

    return _revision_batch_status_response(batch_id)

def record_revision_batch_event(
    batch_id: str,
    event_type: str,
    *,
    novel_id: str | None = None,
    severity: str = "info",
    chapter_number: int | None = None,
    message: str = "",
    payload: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Persist a metadata-only append-only event for revision batch diagnostics."""

    batch = fetch_one("SELECT novel_id FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    resolved_novel_id = novel_id or (batch.get("novel_id") if batch else "")
    if not batch_id or not resolved_novel_id:
        return None
    event_id = f"rev_batch_event_{uuid4().hex}"
    created_at = _utc_now()
    clean_message = _redact_sensitive_text(message or "")[:500]
    clean_payload = _sanitize_event_payload(payload or {})
    conn = get_connection()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS chapter_revision_batch_events (
            id TEXT PRIMARY KEY,
            batch_id TEXT NOT NULL,
            novel_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT DEFAULT 'info',
            chapter_number INTEGER,
            message TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )"""
    )
    conn.execute(
        """INSERT INTO chapter_revision_batch_events
           (id, batch_id, novel_id, event_type, severity, chapter_number,
            message, payload_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            event_id,
            batch_id,
            resolved_novel_id,
            event_type,
            severity,
            chapter_number,
            clean_message,
            json.dumps(clean_payload, ensure_ascii=False),
            created_at,
        ),
    )
    conn.commit()
    return {
        "id": event_id,
        "batch_id": batch_id,
        "novel_id": resolved_novel_id,
        "event_type": event_type,
        "severity": severity,
        "chapter_number": chapter_number,
        "message": clean_message,
        "payload": clean_payload,
        "created_at": created_at,
    }

def list_revision_batch_events(
    *,
    novel_id: str | None = None,
    batch_id: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit or 100), 200))
    conn = get_connection()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS chapter_revision_batch_events (
            id TEXT PRIMARY KEY,
            batch_id TEXT NOT NULL,
            novel_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT DEFAULT 'info',
            chapter_number INTEGER,
            message TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (batch_id) REFERENCES chapter_revision_batches(id) ON DELETE CASCADE,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )"""
    )
    conn.commit()
    where: list[str] = []
    params: list[Any] = []
    if novel_id:
        where.append("novel_id = ?")
        params.append(novel_id)
    if batch_id:
        where.append("batch_id = ?")
        params.append(batch_id)
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    rows = fetch_all(
        f"""SELECT *
            FROM chapter_revision_batch_events
            {clause}
            ORDER BY created_at DESC
            LIMIT ?""",
        (*params, safe_limit),
    )
    return [_revision_batch_event_row(row) for row in rows]

def get_latest_low_score_revision_batch(novel_id: str) -> dict[str, Any] | None:
    """Return the latest actionable low-score revision batch for page recovery."""

    batch = fetch_one(
        f"""SELECT id
            FROM chapter_revision_batches
            WHERE novel_id = ?
              AND status IN ({",".join("?" for _ in REVISION_BATCH_ACTIONABLE_STATUSES)})
            ORDER BY updated_at DESC, created_at DESC
            LIMIT 1""",
        (novel_id, *REVISION_BATCH_ACTIONABLE_STATUSES),
    )
    if not batch:
        return None
    return _revision_batch_status_response(batch.get("id") or "")

def _revision_batch_counts(batch_id: str) -> dict[str, int]:
    batch = fetch_one("SELECT total_items, completed_count, failed_count, skipped_count FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        return {"total_items": 0, "completed_count": 0, "failed_count": 0, "skipped_count": 0}
    return {
        "total_items": int(batch.get("total_items") or 0),
        "completed_count": int(batch.get("completed_count") or 0),
        "failed_count": int(batch.get("failed_count") or 0),
        "skipped_count": int(batch.get("skipped_count") or 0),
    }

def _revision_batch_event_message(
    status: str,
    total_items: int,
    completed_count: int,
    failed_count: int,
    skipped_count: int,
) -> str:
    return (
        f"Revision batch {status}: total {total_items}, "
        f"completed {completed_count}, failed {failed_count}, skipped {skipped_count}"
    )

def _revision_item_event_message(status: str, item: dict[str, Any]) -> str:
    chapter_number = int(item.get("chapter_number") or 0)
    title = _redact_sensitive_text(str(item.get("title") or ""))[:120]
    error = _redact_sensitive_text(str(item.get("error") or ""))[:160]
    prefix = f"Chapter {chapter_number}" if chapter_number else "Chapter"
    if title:
        prefix = f"{prefix} {title}"
    if error:
        return f"{prefix} revision {status}: {error}"
    return f"{prefix} revision {status}"

def _revision_item_event_payload(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "execution_status": item.get("execution_status") or "",
        "revision_id": item.get("revision_id") or "",
        "overall_score_before": item.get("overall_score_before"),
        "overall_score_after": item.get("overall_score_after"),
        "overall_rating_after": item.get("overall_rating_after") or "",
        "saved": bool(item.get("saved")),
        "snapshot_created": bool(item.get("snapshot_created")),
        "rollback_available": bool(item.get("rollback_available")),
        "passed_after_apply": bool(item.get("passed_after_apply")),
        "error": item.get("error") or "",
    }

def _revision_batch_event_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id") or "",
        "batch_id": row.get("batch_id") or "",
        "novel_id": row.get("novel_id") or "",
        "event_type": row.get("event_type") or "",
        "severity": row.get("severity") or "info",
        "chapter_number": row.get("chapter_number"),
        "message": _redact_sensitive_text(row.get("message") or ""),
        "payload": _load_json_dict(row.get("payload_json")),
        "created_at": row.get("created_at") or "",
    }

def _batch_item_response(item: dict[str, Any]) -> dict[str, Any]:
    execution_status = item.get("execution_status") or ""
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": int(item.get("chapter_number") or 0),
        "title": item.get("title") or "",
        "status_before": item.get("status_before") or "",
        "execution_status": execution_status,
        "revision_id": item.get("revision_id") or "",
        "saved": execution_status == "completed",
        "snapshot_created": execution_status == "completed" and bool(item.get("revision_id")),
        "rollback_available": execution_status == "completed" and bool(item.get("revision_id")),
        "passed_after_apply": execution_status == "completed"
        and item.get("overall_score_after") is not None,
        "overall_score_before": item.get("overall_score_before"),
        "overall_score_after": item.get("overall_score_after"),
        "overall_rating_after": item.get("overall_rating_after") or "",
        "error": item.get("error") or "",
        "content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
        "retryable": execution_status == "failed",
    }

def _revision_batch_status_response(
    batch_id: str,
    *,
    estimated_llm_calls: int | None = None,
    include_items: bool = True,
) -> dict[str, Any]:
    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")

    rows = fetch_all(
        """SELECT *
           FROM chapter_revision_batch_items
           WHERE batch_id = ?
           ORDER BY chapter_number""",
        (batch_id,),
    ) if include_items else []
    results = [_batch_item_response(item) for item in rows]
    completed_count = int(batch.get("completed_count") or 0)
    failed_count = int(batch.get("failed_count") or 0)
    skipped_count = int(batch.get("skipped_count") or 0)
    total_items = int(batch.get("total_items") or len(results))
    pending_count = max(total_items - completed_count - failed_count - skipped_count, 0)
    llm_calls_performed = int(batch.get("llm_calls_performed") or 0)
    if estimated_llm_calls is None:
        estimated_llm_calls = total_items * (2 if batch.get("rerun_self_check") else 1)
    recoverable = _is_revision_batch_recoverable(batch)

    return {
        "batch_id": batch.get("id") or batch_id,
        "novel_id": batch.get("novel_id") or "",
        "status": batch.get("status") or "",
        "llm_calls": llm_calls_performed > 0,
        "content_included": False,
        "draft_content_included": False,
        "original_content_included": False,
        "check_result_included": False,
        "created_at": batch.get("created_at") or "",
        "updated_at": batch.get("updated_at") or "",
        "lease": {
            "leased": _is_revision_batch_lease_active(batch),
            "expires_at": batch.get("lease_expires_at") or "",
        },
        "recoverable": recoverable,
        "summary": {
            "total_items": total_items,
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "pending_count": pending_count,
            "estimated_llm_calls": estimated_llm_calls,
            "llm_calls_performed": llm_calls_performed,
            "max_llm_calls": int(batch.get("max_llm_calls") or 0),
            "auto_apply": bool(batch.get("auto_apply")),
            "rerun_self_check": bool(batch.get("rerun_self_check")),
            "rollback_available_count": sum(1 for item in results if item.get("rollback_available")),
            "passed_count": sum(1 for item in results if item.get("passed_after_apply")),
        },
        "results": results,
        "safeguards": {
            "max_batch_limit": MAX_REVISION_BATCH_LIMIT,
            "requires_confirm_llm": True,
            "requires_max_llm_calls_guard": True,
            "response_excludes_content": True,
            "per_chapter_rollback_snapshot": True,
            "failure_isolated_per_chapter": True,
            "background_task": True,
            "cancel_supported": True,
            "failed_item_retry_supported": True,
            "resume_supported": True,
            "stale_after_seconds": REVISION_BATCH_STALE_AFTER_SECONDS,
            "lease_supported": True,
            "lease_seconds": REVISION_BATCH_LEASE_SECONDS,
        },
    }

def _safe_check_summary(check: dict[str, Any] | None) -> dict[str, Any]:
    if not check:
        return {}
    raw = check.get("check_result") or ""
    parsed: dict[str, Any] = {}
    if raw:
        try:
            loaded = json.loads(raw)
            parsed = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            parsed = {"parse_error": True}
    return {
        "overall_rating": check.get("overall_rating") or parsed.get("overall_rating") or "",
        "overall_score": parsed.get("overall_score"),
        "fail_count": parsed.get("fail_count"),
        "partial_count": parsed.get("partial_count"),
        "checked_at": check.get("checked_at") or parsed.get("checked_at") or "",
    }

def _self_check_payload_summary(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "overall_rating": payload.get("overall_rating") or "",
        "overall_score": payload.get("overall_score"),
        "fail_count": payload.get("fail_count"),
        "partial_count": payload.get("partial_count"),
        "pass_count": payload.get("pass_count"),
        "saved": bool(payload.get("saved")),
    }
