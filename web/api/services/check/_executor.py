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
    _utc_now, _utc_after, _safe_error_summary,
    _min_required_score, _load_json_dict,
    _skipped_queue_result, _failed_queue_result, _score_from_result,
    _redact_sensitive_text, _sanitize_event_payload,
)
from ._planner import build_self_check_queue, _validate_revision_batch_request
from ._reporter import (
    record_revision_batch_event, _revision_batch_status_response,
    _revision_batch_event_message, _revision_item_event_message,
    _revision_item_event_payload, _safe_check_summary, _self_check_payload_summary,
    _revision_batch_counts, _batch_item_response,
)
from ._db_ops import (
    _create_revision_batch_record, _create_revision_batch_item,
    _update_revision_batch_item, _mark_revision_batch_running,
    _mark_revision_batch_item_running, _update_revision_batch_record,
    _refresh_revision_batch_counts, _skip_pending_revision_batch_items,
)
from ._rollback import _rollback_revision_snapshot, _latest_self_check
from ._lease import acquire_revision_batch_lease, release_revision_batch_lease, refresh_revision_batch_lease

async def execute_self_check_queue(
    novel_id: str,
    action_type: str = "all",
    limit: int = 5,
    *,
    confirm_llm: bool = False,
    max_llm_calls: int = 5,
) -> dict[str, Any]:
    """Execute a bounded self-check queue and return metadata-only results."""

    action_type = action_type if action_type in ACTION_STATUS_MAP else "all"
    limit = max(1, min(int(limit or 5), MAX_EXECUTION_LIMIT))
    max_llm_calls = max(1, min(int(max_llm_calls or 5), MAX_EXECUTION_LIMIT))
    queue = build_self_check_queue(novel_id, action_type=action_type, limit=limit)
    executable_items = [
        item for item in queue["items"]
        if item.get("status") in EXECUTABLE_QUEUE_STATUSES
    ]

    if executable_items and not confirm_llm:
        raise ValueError("self-check batch execution requires confirm_llm=true")
    if len(executable_items) > max_llm_calls:
        raise ValueError("self-check batch exceeds max_llm_calls guard")

    novel = fetch_one("SELECT id, genre FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    results: list[dict[str, Any]] = []
    for item in queue["items"]:
        if item.get("status") not in EXECUTABLE_QUEUE_STATUSES:
            results.append(_skipped_queue_result(item, "requires_revision"))
            continue
        try:
            results.append(await _execute_queue_item(novel, item))
        except Exception as exc:  # keep batch progress even if one chapter fails
            results.append(_failed_queue_result(item, exc))

    completed_count = sum(1 for item in results if item["execution_status"] == "completed")
    failed_count = sum(1 for item in results if item["execution_status"] == "failed")
    skipped_count = sum(1 for item in results if item["execution_status"] == "skipped")
    llm_calls_performed = sum(1 for item in results if item.get("llm_call_performed"))

    return {
        "novel_id": novel_id,
        "action_type": action_type,
        "llm_calls": llm_calls_performed > 0,
        "content_included": False,
        "dry_run": False,
        "summary": {
            "total_items": len(results),
            "executable_items": len(executable_items),
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "llm_calls_performed": llm_calls_performed,
            "max_llm_calls": max_llm_calls,
            "content_returned": False,
        },
        "results": results,
        "safeguards": {
            "content_returned": False,
            "check_result_returned": False,
            "max_execution_limit": MAX_EXECUTION_LIMIT,
            "low_score_requires_revision": True,
        },
    }

async def create_low_score_revision_draft(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    confirm_llm: bool = False,
) -> dict[str, Any]:
    """Generate a revision draft for one low-score chapter without saving it."""

    if not confirm_llm:
        raise ValueError("revision draft generation requires confirm_llm=true")

    queue = build_self_check_queue(novel_id, action_type="revise_low_score_chapters", limit=50)
    candidates = [item for item in queue["items"] if item.get("requires_revision")]
    if chapter_number is not None:
        candidates = [
            item for item in candidates
            if int(item.get("chapter_number") or 0) == int(chapter_number)
        ]
    if not candidates:
        raise ValueError("no low-score self-check chapter found")

    item = candidates[0]
    novel = fetch_one("SELECT id, title, genre FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")
    chapter = fetch_one(
        """SELECT id, chapter_number, title, content, word_count
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, item.get("chapter_number")),
    )
    if not chapter:
        raise LookupError("chapter not found")
    content = chapter.get("content") or ""
    if not content.strip():
        raise ValueError("chapter content is empty")

    check = fetch_one(
        """SELECT check_result, overall_rating, checked_at
           FROM chapter_self_checks
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY checked_at DESC
           LIMIT 1""",
        (novel_id, item.get("chapter_number")),
    )
    prompt = _revision_draft_prompt(novel, chapter, check)
    draft_content = await _llm_generate(
        LLMClient(),
        prompt=prompt,
        system_prompt=(
            "You are a professional Chinese web-novel editor. "
            "Return only the revised full chapter text, with no analysis or markdown."
        ),
        max_tokens=8000,
        temperature=0.55,
    )
    draft_content = (draft_content or "").strip()
    if not draft_content:
        raise ValueError("revision draft is empty")

    return {
        "novel_id": novel_id,
        "chapter_id": chapter.get("id") or "",
        "chapter_number": int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
        "title": chapter.get("title") or item.get("title") or "",
        "status_before": item.get("status") or "low_score",
        "overall_score_before": item.get("overall_score"),
        "overall_rating_before": check.get("overall_rating") if check else "",
        "llm_calls": True,
        "saved": False,
        "draft_only": True,
        "original_content_included": False,
        "check_result_included": False,
        "draft_content_included": True,
        "original_word_count": int(chapter.get("word_count") or len(content)),
        "draft_word_count": len(draft_content),
        "draft_content": draft_content,
        "safeguards": {
            "does_not_overwrite_chapter": True,
            "requires_manual_apply": True,
            "rerun_self_check_after_apply": True,
        },
    }

async def apply_low_score_revision_draft(
    novel_id: str,
    *,
    draft_content: str,
    chapter_number: int | None = None,
    confirm_apply: bool = False,
    rerun_self_check: bool = True,
    confirm_llm: bool = False,
) -> dict[str, Any]:
    """Apply a confirmed revision draft, save a rollback snapshot, and optionally rerun self-check."""

    if not confirm_apply:
        raise ValueError("revision draft apply requires confirm_apply=true")
    if rerun_self_check and not confirm_llm:
        raise ValueError("revision draft apply self-check requires confirm_llm=true")

    draft_content = (draft_content or "").strip()
    if not draft_content:
        raise ValueError("draft_content is empty")
    if len(draft_content) > REVISION_DRAFT_MAX_CHARS:
        raise ValueError("draft_content exceeds revision draft limit")

    queue = build_self_check_queue(novel_id, action_type="revise_low_score_chapters", limit=50)
    candidates = [item for item in queue["items"] if item.get("requires_revision")]
    if chapter_number is not None:
        candidates = [
            item for item in candidates
            if int(item.get("chapter_number") or 0) == int(chapter_number)
        ]
    if not candidates:
        raise ValueError("no low-score self-check chapter found")

    item = candidates[0]
    novel = fetch_one(
        "SELECT id, title, genre, quality_threshold FROM novels WHERE id = ?",
        (novel_id,),
    )
    if not novel:
        raise LookupError("novel not found")
    chapter = fetch_one(
        """SELECT id, chapter_number, title, content, word_count
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, item.get("chapter_number")),
    )
    if not chapter:
        raise LookupError("chapter not found")

    before_content = chapter.get("content") or ""
    if not before_content.strip():
        raise ValueError("chapter content is empty")

    before_check = _latest_self_check(novel_id, int(chapter.get("chapter_number") or 0))
    before_summary = _safe_check_summary(before_check)
    revision_id = f"rev_{uuid4().hex}"
    applied_at = _utc_now()
    word_count_before = int(chapter.get("word_count") or len(before_content))
    word_count_after = len(draft_content)

    _save_revision_snapshot_and_apply(
        revision_id=revision_id,
        novel_id=novel_id,
        chapter=chapter,
        before_content=before_content,
        after_content=draft_content,
        before_word_count=word_count_before,
        after_word_count=word_count_after,
        before_summary=before_summary,
        applied_at=applied_at,
    )

    llm_call_performed = False
    self_check_status = "skipped"
    self_check_summary: dict[str, Any] = {}
    self_check_error = ""
    if rerun_self_check:
        llm_call_performed = True
        try:
            from web.api.services import ai_generation

            response = await ai_generation.self_check_chapter(
                ai_generation.SelfCheckRequest(
                    content=draft_content,
                    chapter_num=int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
                    genre=novel.get("genre") or "",
                    novel_id=novel_id,
                    chapter_id=chapter.get("id"),
                    auto_save=True,
                )
            )
            data = response.get("data") or {}
            self_check_summary = _self_check_payload_summary(data)
            self_check_status = "completed" if data.get("saved") else "completed_not_saved"
            _update_revision_after_self_check(revision_id, self_check_summary)
        except Exception as exc:  # keep the applied draft and rollback snapshot available
            self_check_status = "failed"
            self_check_error = _safe_error_summary(exc)

    min_score = _min_required_score(novel)
    score_after = self_check_summary.get("overall_score")
    passed_after_apply = (
        score_after is not None and float(score_after) >= min_score
    ) if self_check_summary else False
    status_after_apply = (
        "ok" if passed_after_apply
        else "self_check_failed" if self_check_status == "failed"
        else "low_score" if self_check_summary
        else "not_checked"
    )

    return {
        "revision_id": revision_id,
        "novel_id": novel_id,
        "chapter_id": chapter.get("id") or "",
        "chapter_number": int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
        "title": chapter.get("title") or item.get("title") or "",
        "status_before": item.get("status") or "low_score",
        "status_after_apply": status_after_apply,
        "saved": True,
        "draft_applied": True,
        "snapshot_created": True,
        "rollback_available": True,
        "rerun_self_check": rerun_self_check,
        "self_check_status": self_check_status,
        "self_check_error": self_check_error,
        "self_check": self_check_summary,
        "passed_after_apply": passed_after_apply,
        "min_required_score": min_score,
        "llm_calls": llm_call_performed,
        "content_included": False,
        "original_content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
        "word_count_before": word_count_before,
        "word_count_after": word_count_after,
        "applied_at": applied_at,
        "safeguards": {
            "before_content_snapshot_saved": True,
            "after_content_snapshot_saved": True,
            "rollback_requires_confirmation": True,
            "response_excludes_content": True,
            "response_excludes_raw_self_check": True,
        },
    }

async def execute_low_score_revision_batch(
    novel_id: str,
    *,
    limit: int = DEFAULT_REVISION_BATCH_LIMIT,
    confirm_llm: bool = False,
    max_llm_calls: int = DEFAULT_REVISION_BATCH_LIMIT * 2,
    auto_apply: bool = True,
    rerun_self_check: bool = True,
) -> dict[str, Any]:
    """Generate and optionally apply a bounded low-score revision batch."""

    if not confirm_llm:
        raise ValueError("revision batch execution requires confirm_llm=true")
    if not auto_apply:
        raise ValueError("revision batch currently requires auto_apply=true")

    limit = max(1, min(int(limit or DEFAULT_REVISION_BATCH_LIMIT), MAX_REVISION_BATCH_LIMIT))
    max_llm_calls = max(1, min(int(max_llm_calls or limit * 2), MAX_REVISION_BATCH_LIMIT * 2))
    queue = build_self_check_queue(novel_id, action_type="revise_low_score_chapters", limit=limit)
    items = [item for item in queue["items"] if item.get("requires_revision")][:limit]
    if not items:
        raise ValueError("no low-score self-check chapter found")

    estimated_llm_calls = len(items) * (2 if rerun_self_check else 1)
    if estimated_llm_calls > max_llm_calls:
        raise ValueError("revision batch exceeds max_llm_calls guard")

    if not fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        raise LookupError("novel not found")

    batch_id = f"rev_batch_{uuid4().hex}"
    started_at = _utc_now()
    _create_revision_batch_record(
        batch_id=batch_id,
        novel_id=novel_id,
        total_items=len(items),
        max_llm_calls=max_llm_calls,
        auto_apply=auto_apply,
        rerun_self_check=rerun_self_check,
        created_at=started_at,
    )
    record_revision_batch_event(
        batch_id,
        "revision_batch_started",
        novel_id=novel_id,
        message=f"Revision batch started: total {len(items)}",
        payload={
            "total_items": len(items),
            "max_llm_calls": max_llm_calls,
            "auto_apply": auto_apply,
            "rerun_self_check": rerun_self_check,
        },
    )

    results: list[dict[str, Any]] = []
    llm_calls_performed = 0
    for item in items:
        batch_item_id = f"rev_batch_item_{uuid4().hex}"
        _create_revision_batch_item(batch_item_id, batch_id, novel_id, item)
        record_revision_batch_event(
            batch_id,
            "revision_item_running",
            novel_id=novel_id,
            chapter_number=int(item.get("chapter_number") or 0),
            message=_revision_item_event_message("running", item),
        )
        try:
            draft = await create_low_score_revision_draft(
                novel_id,
                chapter_number=int(item.get("chapter_number") or 0),
                confirm_llm=True,
            )
            llm_calls_performed += 1
            apply_result = await apply_low_score_revision_draft(
                novel_id,
                chapter_number=int(item.get("chapter_number") or 0),
                draft_content=draft.get("draft_content") or "",
                confirm_apply=True,
                rerun_self_check=rerun_self_check,
                confirm_llm=True,
            )
            llm_calls_performed += 1 if rerun_self_check else 0
            result = _batch_completed_item(item, apply_result)
            _update_revision_batch_item(batch_item_id, result)
            record_revision_batch_event(
                batch_id,
                "revision_item_completed",
                novel_id=novel_id,
                chapter_number=int(item.get("chapter_number") or 0),
                message=_revision_item_event_message("completed", result),
                payload=_revision_item_event_payload(result),
            )
            results.append(result)
        except Exception as exc:
            result = _batch_failed_item(item, exc)
            _update_revision_batch_item(batch_item_id, result)
            record_revision_batch_event(
                batch_id,
                "revision_item_failed",
                novel_id=novel_id,
                severity="error",
                chapter_number=int(item.get("chapter_number") or 0),
                message=_revision_item_event_message("failed", result),
                payload=_revision_item_event_payload(result),
            )
            results.append(result)

    completed_count = sum(1 for item in results if item["execution_status"] == "completed")
    failed_count = sum(1 for item in results if item["execution_status"] == "failed")
    skipped_count = sum(1 for item in results if item["execution_status"] == "skipped")
    batch_status = "completed" if failed_count == 0 else "completed_with_issues"
    _update_revision_batch_record(
        batch_id=batch_id,
        status=batch_status,
        completed_count=completed_count,
        failed_count=failed_count,
        skipped_count=skipped_count,
        llm_calls_performed=llm_calls_performed,
    )
    record_revision_batch_event(
        batch_id,
        f"revision_batch_{batch_status}",
        novel_id=novel_id,
        severity="warning" if batch_status == "completed_with_issues" else "info",
        message=_revision_batch_event_message(batch_status, len(results), completed_count, failed_count, skipped_count),
        payload={
            "total_items": len(results),
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "llm_calls_performed": llm_calls_performed,
        },
    )

    return {
        "batch_id": batch_id,
        "novel_id": novel_id,
        "status": batch_status,
        "llm_calls": llm_calls_performed > 0,
        "content_included": False,
        "draft_content_included": False,
        "original_content_included": False,
        "check_result_included": False,
        "summary": {
            "total_items": len(results),
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "estimated_llm_calls": estimated_llm_calls,
            "llm_calls_performed": llm_calls_performed,
            "max_llm_calls": max_llm_calls,
            "auto_apply": auto_apply,
            "rerun_self_check": rerun_self_check,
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
        },
    }

def prepare_low_score_revision_batch(
    novel_id: str,
    *,
    limit: int = DEFAULT_REVISION_BATCH_LIMIT,
    confirm_llm: bool = False,
    max_llm_calls: int = DEFAULT_REVISION_BATCH_LIMIT * 2,
    auto_apply: bool = True,
    rerun_self_check: bool = True,
) -> dict[str, Any]:
    """Create a persisted low-score revision batch without running LLM work."""

    items, estimated_llm_calls, limit, max_llm_calls = _validate_revision_batch_request(
        novel_id,
        limit=limit,
        confirm_llm=confirm_llm,
        max_llm_calls=max_llm_calls,
        auto_apply=auto_apply,
        rerun_self_check=rerun_self_check,
    )
    batch_id = f"rev_batch_{uuid4().hex}"
    started_at = _utc_now()
    _create_revision_batch_record(
        batch_id=batch_id,
        novel_id=novel_id,
        total_items=len(items),
        max_llm_calls=max_llm_calls,
        auto_apply=auto_apply,
        rerun_self_check=rerun_self_check,
        created_at=started_at,
        status="pending",
    )
    for item in items:
        _create_revision_batch_item(
            f"rev_batch_item_{uuid4().hex}",
            batch_id,
            novel_id,
            item,
            execution_status="pending",
        )
    record_revision_batch_event(
        batch_id,
        "revision_batch_prepared",
        novel_id=novel_id,
        message=f"Revision batch prepared: total {len(items)}",
        payload={
            "total_items": len(items),
            "estimated_llm_calls": estimated_llm_calls,
            "max_llm_calls": max_llm_calls,
            "auto_apply": auto_apply,
            "rerun_self_check": rerun_self_check,
        },
    )
    return _revision_batch_status_response(
        batch_id,
        estimated_llm_calls=estimated_llm_calls,
        include_items=True,
    )

async def run_prepared_low_score_revision_batch(
    batch_id: str,
    *,
    lease_owner: str | None = None,
) -> dict[str, Any]:
    """Run a persisted low-score revision batch and update progress per item."""

    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")
    if batch.get("status") in REVISION_BATCH_TERMINAL_STATUSES:
        if lease_owner:
            release_revision_batch_lease(batch_id, lease_owner=lease_owner)
        return _revision_batch_status_response(batch_id)

    active_lease_owner = lease_owner or f"runner-{uuid4().hex}"
    if not acquire_revision_batch_lease(batch_id, lease_owner=active_lease_owner):
        raise RuntimeError("revision batch is already leased")
    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        release_revision_batch_lease(batch_id, lease_owner=active_lease_owner)
        raise LookupError("revision batch not found")
    llm_calls_performed = int(batch.get("llm_calls_performed") or 0)
    results: list[dict[str, Any]] = []
    try:
        if batch.get("status") == "cancel_requested":
            _skip_pending_revision_batch_items(batch_id, "cancelled_by_user")
            _refresh_revision_batch_counts(batch_id, llm_calls_performed, status="cancelled")
            record_revision_batch_event(
                batch_id,
                "revision_batch_cancelled",
                novel_id=batch.get("novel_id") or "",
                severity="warning",
                message="Revision batch cancelled before running",
            )
            return _revision_batch_status_response(batch_id)

        _mark_revision_batch_running(batch_id)
        record_revision_batch_event(
            batch_id,
            "revision_batch_running",
            novel_id=batch.get("novel_id") or "",
            message="Revision batch runner started",
        )
        refresh_revision_batch_lease(batch_id, lease_owner=active_lease_owner)
        novel_id = batch.get("novel_id") or ""
        rerun_self_check = bool(batch.get("rerun_self_check"))
        items = fetch_all(
            """SELECT *
               FROM chapter_revision_batch_items
               WHERE batch_id = ?
               ORDER BY chapter_number""",
            (batch_id,),
        )

        for item in items:
            refresh_revision_batch_lease(batch_id, lease_owner=active_lease_owner)
            latest_batch = fetch_one("SELECT status FROM chapter_revision_batches WHERE id = ?", (batch_id,))
            if latest_batch and latest_batch.get("status") == "cancel_requested":
                _skip_pending_revision_batch_items(batch_id, "cancelled_by_user")
                _refresh_revision_batch_counts(batch_id, llm_calls_performed, status="cancelled")
                record_revision_batch_event(
                    batch_id,
                    "revision_batch_cancelled",
                    novel_id=novel_id,
                    severity="warning",
                    message="Revision batch cancelled while running",
                )
                return _revision_batch_status_response(batch_id)
            if item.get("execution_status") not in {"pending", "running"}:
                results.append(_batch_item_response(item))
                continue
            _mark_revision_batch_item_running(item.get("id") or "")
            record_revision_batch_event(
                batch_id,
                "revision_item_running",
                novel_id=novel_id,
                chapter_number=int(item.get("chapter_number") or 0),
                message=_revision_item_event_message("running", item),
            )
            queue_item = _batch_db_item_to_queue_item(item)
            try:
                draft = await create_low_score_revision_draft(
                    novel_id,
                    chapter_number=int(item.get("chapter_number") or 0),
                    confirm_llm=True,
                )
                llm_calls_performed += 1
                apply_result = await apply_low_score_revision_draft(
                    novel_id,
                    chapter_number=int(item.get("chapter_number") or 0),
                    draft_content=draft.get("draft_content") or "",
                    confirm_apply=True,
                    rerun_self_check=rerun_self_check,
                    confirm_llm=True,
                )
                llm_calls_performed += 1 if rerun_self_check else 0
                result = _batch_completed_item(queue_item, apply_result)
                _update_revision_batch_item(item.get("id") or "", result)
                record_revision_batch_event(
                    batch_id,
                    "revision_item_completed",
                    novel_id=novel_id,
                    chapter_number=int(item.get("chapter_number") or 0),
                    message=_revision_item_event_message("completed", result),
                    payload=_revision_item_event_payload(result),
                )
                results.append(result)
            except Exception as exc:
                result = _batch_failed_item(queue_item, exc)
                _update_revision_batch_item(item.get("id") or "", result)
                record_revision_batch_event(
                    batch_id,
                    "revision_item_failed",
                    novel_id=novel_id,
                    severity="error",
                    chapter_number=int(item.get("chapter_number") or 0),
                    message=_revision_item_event_message("failed", result),
                    payload=_revision_item_event_payload(result),
                )
                results.append(result)

            _refresh_revision_batch_counts(batch_id, llm_calls_performed)

        status = _status_from_batch_results(results)
        _refresh_revision_batch_counts(batch_id, llm_calls_performed, status=status)
        counts = _revision_batch_counts(batch_id)
        record_revision_batch_event(
            batch_id,
            f"revision_batch_{status}",
            novel_id=novel_id,
            severity="warning" if status == "completed_with_issues" else "info",
            message=_revision_batch_event_message(
                status,
                counts["total_items"],
                counts["completed_count"],
                counts["failed_count"],
                counts["skipped_count"],
            ),
            payload={**counts, "llm_calls_performed": llm_calls_performed},
        )
        return _revision_batch_status_response(batch_id)
    except Exception as exc:
        _refresh_revision_batch_counts(batch_id, llm_calls_performed, status="failed")
        record_revision_batch_event(
            batch_id,
            "revision_batch_failed",
            novel_id=batch.get("novel_id") or "",
            severity="error",
            message=_safe_error_summary(exc),
            payload={"llm_calls_performed": llm_calls_performed},
        )
        return _revision_batch_status_response(batch_id)
    finally:
        release_revision_batch_lease(batch_id, lease_owner=active_lease_owner)

async def _llm_generate(llm_client: Any, **kwargs: Any) -> str:
    return await llm_client.async_generate_text(**kwargs)

async def _execute_queue_item(novel: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    from web.database import async_fetch_one
    from web.api.services import ai_generation

    novel_id = novel.get("id") or ""
    chapter = await async_fetch_one(
        """SELECT id, chapter_number, title, content
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, item.get("chapter_number")),
    )
    if not chapter:
        raise LookupError("chapter not found")
    content = chapter.get("content") or ""
    if not content.strip():
        raise ValueError("chapter content is empty")

    response = await ai_generation.self_check_chapter(
        ai_generation.SelfCheckRequest(
            content=content,
            chapter_num=int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
            genre=novel.get("genre") or "",
            novel_id=novel_id,
            chapter_id=chapter.get("id"),
            auto_save=True,
        )
    )
    data = response.get("data") or {}
    return {
        "chapter_id": chapter.get("id") or item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or chapter.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "completed",
        "saved": bool(data.get("saved")),
        "overall_rating": data.get("overall_rating") or "",
        "overall_score": data.get("overall_score"),
        "llm_call_performed": True,
        "content_included": False,
        "check_result_included": False,
    }

def _revision_draft_prompt(
    novel: dict[str, Any],
    chapter: dict[str, Any],
    check: dict[str, Any] | None,
) -> str:
    check_payload = _safe_check_summary(check)
    content = (chapter.get("content") or "")[:REVISION_DRAFT_MAX_CHARS]
    return f"""Revise the following Chinese web-novel chapter so it can pass the saved self-check.

Rules:
- Keep the same chapter events, continuity, character intent, and ending beat.
- Improve weak motivation, scene clarity, conflict pressure, sensory specificity, and dialogue utility.
- Remove generic AI-like filler and vague abstract phrasing.
- Do not add analysis, headings, markdown fences, or explanations.
- Return only the revised full chapter text.

Novel title: {novel.get("title") or ""}
Genre: {novel.get("genre") or ""}
Chapter number: {chapter.get("chapter_number") or ""}
Chapter title: {chapter.get("title") or ""}
Previous self-check metadata: {json.dumps(check_payload, ensure_ascii=False)}

Current chapter:
{content}
"""

def _save_revision_snapshot_and_apply(
    *,
    revision_id: str,
    novel_id: str,
    chapter: dict[str, Any],
    before_content: str,
    after_content: str,
    before_word_count: int,
    after_word_count: int,
    before_summary: dict[str, Any],
    applied_at: str,
) -> None:
    from web.api.services.chapter_result_contract import save_chapter_result_contract_sync
    from web.api.services.chapter_write_service import (
        ensure_chapter_contract_sync,
        ensure_chapter_integrity_sync,
    )

    chapter_number = int(chapter.get("chapter_number") or 0)
    ensure_chapter_integrity_sync(
        novel_id,
        chapter_number,
        chapter.get("title") or "",
        after_content,
    )
    ensure_chapter_contract_sync(
        novel_id,
        chapter_number,
        chapter.get("title") or "",
        after_content,
    )
    conn = get_connection()
    source = before_summary.get("source", "low_score_revision_draft")
    try:
        conn.execute("BEGIN")
        conn.execute(
            """INSERT INTO chapter_revision_snapshots
               (id, novel_id, chapter_id, chapter_number, title, source,
                before_content, after_content, before_word_count, after_word_count,
                before_self_check, after_self_check, status, applied_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                revision_id,
                novel_id,
                chapter.get("id") or "",
                int(chapter.get("chapter_number") or 0),
                chapter.get("title") or "",
                source,
                before_content,
                after_content,
                before_word_count,
                after_word_count,
                json.dumps(before_summary, ensure_ascii=False),
                "{}",
                "applied",
                applied_at,
            ),
        )
        conn.execute(
            """UPDATE chapters
               SET content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (after_content, after_word_count, chapter.get("id")),
        )
        conn.commit()
    except Exception as e:
        logger.error("自检快照保存失败: %s", e)
        conn.rollback()
        raise
    save_chapter_result_contract_sync(
        novel_id=novel_id,
        chapter_id=chapter.get("id") or "",
        chapter_number=chapter_number,
        title=chapter.get("title") or "",
        content=after_content,
        source="low_score_revision_apply",
    )

def _update_revision_after_self_check(revision_id: str, self_check_summary: dict[str, Any]) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_snapshots
           SET after_self_check = ?
           WHERE id = ?""",
        (json.dumps(self_check_summary, ensure_ascii=False), revision_id),
    )
    conn.commit()

def _batch_completed_item(item: dict[str, Any], apply_result: dict[str, Any]) -> dict[str, Any]:
    self_check = apply_result.get("self_check") or {}
    return {
        "chapter_id": item.get("chapter_id") or apply_result.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number") or apply_result.get("chapter_number"),
        "title": item.get("title") or apply_result.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "completed",
        "revision_id": apply_result.get("revision_id") or "",
        "saved": bool(apply_result.get("saved")),
        "snapshot_created": bool(apply_result.get("snapshot_created")),
        "rollback_available": bool(apply_result.get("rollback_available")),
        "passed_after_apply": bool(apply_result.get("passed_after_apply")),
        "overall_score_before": item.get("overall_score"),
        "overall_score_after": self_check.get("overall_score"),
        "overall_rating_after": self_check.get("overall_rating") or "",
        "self_check_status": apply_result.get("self_check_status") or "",
        "llm_call_performed": True,
        "content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
    }

def _batch_failed_item(item: dict[str, Any], error: Any) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "failed",
        "error": _safe_error_summary(error),
        "saved": False,
        "snapshot_created": False,
        "rollback_available": False,
        "passed_after_apply": False,
        "overall_score_before": item.get("overall_score"),
        "overall_score_after": None,
        "overall_rating_after": "",
        "self_check_status": "not_run",
        "llm_call_performed": False,
        "content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
    }

def _status_from_batch_results(results: list[dict[str, Any]]) -> str:
    failed_count = sum(1 for item in results if item.get("execution_status") == "failed")
    return "completed" if failed_count == 0 else "completed_with_issues"

def _batch_db_item_to_queue_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": int(item.get("chapter_number") or 0),
        "title": item.get("title") or "",
        "status": item.get("status_before") or "low_score",
        "overall_score": item.get("overall_score_before"),
        "requires_revision": True,
    }
