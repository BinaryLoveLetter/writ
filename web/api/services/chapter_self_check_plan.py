"""Metadata-only chapter self-check remediation plan."""

from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from llm_client import LLMClient
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one, get_connection

ACTION_STATUS_MAP = {
    "run_missing_self_checks": {"missing"},
    "rerun_invalid_self_checks": {"invalid"},
    "revise_low_score_chapters": {"low_score"},
    "all": {"missing", "invalid", "low_score"},
}

EXECUTABLE_QUEUE_STATUSES = {"missing", "invalid"}
MAX_EXECUTION_LIMIT = 10
REVISION_DRAFT_MAX_CHARS = 24000
MAX_REVISION_BATCH_LIMIT = 5
DEFAULT_REVISION_BATCH_LIMIT = 3
REVISION_BATCH_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
REVISION_BATCH_ACTIVE_STATUSES = {"pending", "running", "cancel_requested"}
REVISION_BATCH_ACTIONABLE_STATUSES = REVISION_BATCH_ACTIVE_STATUSES | {"completed_with_issues", "failed"}
REVISION_BATCH_STALE_AFTER_SECONDS = 300
REVISION_BATCH_LEASE_SECONDS = 120

SECRET_PATTERNS = [
    re.compile(r"sk-(?:cp|ant|proj)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]


async def _llm_generate(llm_client: Any, **kwargs: Any) -> str:
    if hasattr(llm_client, "async_generate_text"):
        return await llm_client.async_generate_text(**kwargs)
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: llm_client.generate_text(**kwargs))


def build_self_check_plan(novel_id: str) -> dict[str, Any]:
    """Return a safe plan for missing or weak chapter self-check records."""

    novel = fetch_one("SELECT id, title, quality_threshold FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    chapters = fetch_all(
        """SELECT id, chapter_number, title, word_count
           FROM chapters
           WHERE novel_id = ?
           ORDER BY chapter_number""",
        (novel_id,),
    )
    checks = fetch_all(
        """SELECT chapter_number, check_result, overall_rating, checked_at
           FROM chapter_self_checks
           WHERE novel_id = ?
           ORDER BY chapter_number, checked_at DESC""",
        (novel_id,),
    )
    checks_by_chapter = _latest_checks_by_chapter(checks)
    threshold_name = novel.get("quality_threshold") or "标准模式"
    preset = QUALITY_THRESHOLD_PRESETS.get(threshold_name, QUALITY_THRESHOLD_PRESETS["标准模式"])
    min_score = float(preset["min_overall_score"])

    items = []
    for chapter in chapters:
        chapter_number = int(chapter.get("chapter_number") or 0)
        check = checks_by_chapter.get(chapter_number)
        item = _chapter_plan_item(novel_id, chapter, check, min_score)
        items.append(item)

    status_counts = {
        "ok": sum(1 for item in items if item["status"] == "ok"),
        "missing": sum(1 for item in items if item["status"] == "missing"),
        "invalid": sum(1 for item in items if item["status"] == "invalid"),
        "low_score": sum(1 for item in items if item["status"] == "low_score"),
    }
    checked_count = len(items) - status_counts["missing"]
    total = len(items)
    coverage_pct = round(checked_count / max(total, 1) * 100, 1) if total else 0.0
    return {
        "novel_id": novel_id,
        "novel_title": novel.get("title") or "",
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "total_chapters": total,
            "checked_count": checked_count,
            "coverage_pct": coverage_pct,
            "missing_count": status_counts["missing"],
            "invalid_count": status_counts["invalid"],
            "low_score_count": status_counts["low_score"],
            "ok_count": status_counts["ok"],
            "min_required_score": min_score,
            "needs_action": any(item["status"] != "ok" for item in items),
        },
        "chapters": items,
        "actions": _summary_actions(status_counts),
        "latest_revision_batch": get_latest_low_score_revision_batch(novel_id),
    }


def build_self_check_queue(novel_id: str, action_type: str = "all", limit: int = 20) -> dict[str, Any]:
    """Return a dry-run execution queue for chapter self-check follow-up actions."""

    action_type = action_type if action_type in ACTION_STATUS_MAP else "all"
    limit = max(1, min(int(limit or 20), 50))
    plan = build_self_check_plan(novel_id)
    target_statuses = ACTION_STATUS_MAP[action_type]
    items = [
        _queue_item(item)
        for item in plan["chapters"]
        if item.get("status") in target_statuses
    ][:limit]
    estimated_llm_calls = sum(1 for item in items if item["llm_required_for_next_step"])
    revision_count = sum(1 for item in items if item["requires_revision"])
    estimated_revision_llm_calls = revision_count * 2
    first = items[0] if items else None
    return {
        "novel_id": novel_id,
        "action_type": action_type,
        "llm_calls": False,
        "content_included": False,
        "dry_run": True,
        "summary": {
            "total_items": len(items),
            "estimated_llm_calls": estimated_llm_calls,
            "estimated_revision_llm_calls": estimated_revision_llm_calls,
            "estimated_total_llm_calls": estimated_llm_calls + estimated_revision_llm_calls,
            "revision_count": revision_count,
            "requires_user_confirmation": bool(estimated_llm_calls or estimated_revision_llm_calls),
            "first_chapter_number": first.get("chapter_number") if first else None,
            "first_status": first.get("status") if first else "",
        },
        "items": items,
        "safeguards": {
            "no_llm_calls": True,
            "no_content_returned": True,
            "requires_explicit_execution": True,
        },
    }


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


def rollback_chapter_revision(
    revision_id: str,
    *,
    confirm_rollback: bool = False,
) -> dict[str, Any]:
    """Rollback an applied chapter revision snapshot without returning stored content."""

    if not confirm_rollback:
        raise ValueError("chapter revision rollback requires confirm_rollback=true")

    snapshot = fetch_one(
        """SELECT *
           FROM chapter_revision_snapshots
           WHERE id = ?""",
        (revision_id,),
    )
    if not snapshot:
        raise LookupError("revision snapshot not found")
    if snapshot.get("status") != "applied":
        raise ValueError("revision snapshot is not rollbackable")

    rolled_back_at = _utc_now()
    before_summary = _load_json_dict(snapshot.get("before_self_check"))
    self_check_restored = _rollback_revision_snapshot(snapshot, before_summary, rolled_back_at)

    return {
        "revision_id": revision_id,
        "novel_id": snapshot.get("novel_id") or "",
        "chapter_id": snapshot.get("chapter_id") or "",
        "chapter_number": int(snapshot.get("chapter_number") or 0),
        "title": snapshot.get("title") or "",
        "rolled_back": True,
        "status": "rolled_back",
        "self_check_restored": self_check_restored,
        "llm_calls": False,
        "content_included": False,
        "original_content_included": False,
        "restored_content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
        "restored_word_count": int(snapshot.get("before_word_count") or 0),
        "rolled_back_at": rolled_back_at,
        "safeguards": {
            "response_excludes_content": True,
            "response_excludes_raw_self_check": True,
            "rollback_requires_confirmation": True,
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


def acquire_revision_batch_lease(
    batch_id: str,
    *,
    lease_owner: str,
    ttl_seconds: int = REVISION_BATCH_LEASE_SECONDS,
) -> bool:
    """Claim a batch lease so only one worker process runs it at a time."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    now = _utc_now()
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_owner = ?, lease_expires_at = ?
           WHERE id = ?
             AND status NOT IN ('completed', 'completed_with_issues', 'failed', 'cancelled')
             AND (
               lease_owner = ''
               OR lease_owner = ?
               OR lease_expires_at = ''
               OR lease_expires_at IS NULL
               OR lease_expires_at <= ?
             )""",
        (lease_owner, _utc_after(ttl_seconds), batch_id, lease_owner, now),
    )
    conn.commit()
    return cursor.rowcount == 1


def refresh_revision_batch_lease(
    batch_id: str,
    *,
    lease_owner: str,
    ttl_seconds: int = REVISION_BATCH_LEASE_SECONDS,
) -> bool:
    """Extend an existing batch lease owned by this worker."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_expires_at = ?
           WHERE id = ? AND lease_owner = ?""",
        (_utc_after(ttl_seconds), batch_id, lease_owner),
    )
    conn.commit()
    return cursor.rowcount == 1


def release_revision_batch_lease(batch_id: str, *, lease_owner: str) -> bool:
    """Release a batch lease owned by this worker."""

    if not lease_owner:
        raise ValueError("lease_owner is required")
    conn = get_connection()
    cursor = conn.execute(
        """UPDATE chapter_revision_batches
           SET lease_owner = '', lease_expires_at = ''
           WHERE id = ? AND lease_owner = ?""",
        (batch_id, lease_owner),
    )
    conn.commit()
    return cursor.rowcount == 1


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


def cancel_low_score_revision_batch(
    batch_id: str,
    *,
    confirm_cancel: bool = False,
) -> dict[str, Any]:
    """Cancel pending work in a low-score revision batch."""

    if not confirm_cancel:
        raise ValueError("revision batch cancel requires confirm_cancel=true")

    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")
    status = batch.get("status") or ""
    if status in REVISION_BATCH_TERMINAL_STATUSES:
        return _revision_batch_status_response(batch_id)
    if status not in REVISION_BATCH_ACTIVE_STATUSES:
        raise ValueError("revision batch is not cancellable")

    running_items = fetch_all(
        """SELECT id
           FROM chapter_revision_batch_items
           WHERE batch_id = ? AND execution_status = 'running'""",
        (batch_id,),
    )
    if running_items:
        _set_revision_batch_status(batch_id, "cancel_requested")
        record_revision_batch_event(
            batch_id,
            "revision_batch_cancel_requested",
            novel_id=batch.get("novel_id") or "",
            severity="warning",
            message="Revision batch cancel requested",
        )
    else:
        _skip_pending_revision_batch_items(batch_id, "cancelled_by_user")
        _refresh_revision_batch_counts(
            batch_id,
            int(batch.get("llm_calls_performed") or 0),
            status="cancelled",
        )
        record_revision_batch_event(
            batch_id,
            "revision_batch_cancelled",
            novel_id=batch.get("novel_id") or "",
            severity="warning",
            message="Revision batch cancelled",
        )
    return _revision_batch_status_response(batch_id)


def resume_interrupted_low_score_revision_batch(
    batch_id: str,
    *,
    confirm_resume: bool = False,
) -> dict[str, Any]:
    """Reset stale in-flight items so an interrupted batch can be restarted."""

    if not confirm_resume:
        raise ValueError("revision batch resume requires confirm_resume=true")

    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")
    status = batch.get("status") or ""
    if status in REVISION_BATCH_TERMINAL_STATUSES:
        return _revision_batch_status_response(batch_id)
    if status == "cancel_requested":
        raise ValueError("revision batch has a pending cancel request")
    if status not in {"pending", "running"}:
        raise ValueError("revision batch is not resumable")
    if not _is_revision_batch_recoverable(batch):
        raise ValueError("revision batch is not stale enough to resume")

    _reset_active_revision_batch_items(batch_id)
    _refresh_revision_batch_counts(
        batch_id,
        int(batch.get("llm_calls_performed") or 0),
        status="pending",
    )
    record_revision_batch_event(
        batch_id,
        "revision_batch_resumed",
        novel_id=batch.get("novel_id") or "",
        message="Revision batch reset for resume",
    )
    return _revision_batch_status_response(batch_id)


def retry_failed_low_score_revision_batch(batch_id: str) -> dict[str, Any]:
    """Reset failed items in a revision batch so the background runner can retry them."""

    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")
    if batch.get("status") in {"pending", "running", "cancel_requested"}:
        raise ValueError("revision batch is still active")

    failed_items = fetch_all(
        """SELECT id
           FROM chapter_revision_batch_items
           WHERE batch_id = ? AND execution_status = 'failed'""",
        (batch_id,),
    )
    if not failed_items:
        raise ValueError("revision batch has no failed items to retry")

    _reset_failed_revision_batch_items(batch_id)
    _refresh_revision_batch_counts(
        batch_id,
        int(batch.get("llm_calls_performed") or 0),
        status="pending",
    )
    record_revision_batch_event(
        batch_id,
        "revision_batch_retry_failed",
        novel_id=batch.get("novel_id") or "",
        message=f"Revision batch retry requested: failed {len(failed_items)}",
        payload={"failed_items": len(failed_items)},
    )
    return _revision_batch_status_response(batch_id)


def _latest_checks_by_chapter(checks: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    latest: dict[int, dict[str, Any]] = {}
    for check in checks:
        number = int(check.get("chapter_number") or 0)
        if number <= 0 or number in latest:
            continue
        latest[number] = check
    return latest


def _chapter_plan_item(
    novel_id: str,
    chapter: dict[str, Any],
    check: dict[str, Any] | None,
    min_score: float,
) -> dict[str, Any]:
    chapter_number = int(chapter.get("chapter_number") or 0)
    base = {
        "chapter_id": chapter.get("id") or "",
        "chapter_number": chapter_number,
        "title": chapter.get("title") or f"第{chapter_number}章",
        "word_count": int(chapter.get("word_count") or 0),
        "checked_at": check.get("checked_at") if check else None,
        "overall_rating": check.get("overall_rating") if check else "",
        "overall_score": None,
        "status": "missing",
        "reason": "self_check_missing",
        "action": {
            "type": "run_self_check",
            "label": "运行章节自检",
            "target": f"/api/ai/self-check",
            "chapter_number": chapter_number,
            "requires_llm": True,
        },
    }
    if not check:
        return base

    raw_result = check.get("check_result") or ""
    parsed: dict[str, Any] = {}
    if raw_result:
        try:
            loaded = json.loads(raw_result)
            parsed = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            base.update(
                {
                    "status": "invalid",
                    "reason": "self_check_invalid_json",
                    "action": {
                        **base["action"],
                        "label": "重新运行章节自检",
                    },
                }
            )
            return base

    score = _score_from_result(parsed, check.get("overall_rating"))
    base["overall_score"] = score
    if score is not None and score < min_score:
        base.update(
            {
                "status": "low_score",
                "reason": "self_check_low_score",
                "action": {
                    "type": "revise_and_rerun_self_check",
                    "label": "修订后重跑自检",
                    "target": f"/editor?novel_id={novel_id}&chapter_id={chapter.get('id')}",
                    "chapter_number": chapter_number,
                    "requires_llm": True,
                },
            }
        )
        return base

    base.update(
        {
            "status": "ok",
            "reason": "self_check_ok",
            "action": {
                "type": "review_self_check",
                "label": "查看自检结果",
                "target": f"/api/chapters/self-check/{novel_id}/{chapter_number}",
                "chapter_number": chapter_number,
                "requires_llm": False,
            },
        }
    )
    return base


def _queue_item(item: dict[str, Any]) -> dict[str, Any]:
    status = item.get("status") or ""
    action = item.get("action") or {}
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status": status,
        "overall_score": item.get("overall_score"),
        "checked_at": item.get("checked_at"),
        "next_action": action.get("type") or "",
        "next_step_label": action.get("label") or "",
        "target": action.get("target") or "",
        "llm_required_for_next_step": status in {"missing", "invalid"},
        "requires_revision": status == "low_score",
    }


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
    except Exception:
        conn.rollback()
        raise


def _update_revision_after_self_check(revision_id: str, self_check_summary: dict[str, Any]) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_snapshots
           SET after_self_check = ?
           WHERE id = ?""",
        (json.dumps(self_check_summary, ensure_ascii=False), revision_id),
    )
    conn.commit()


def _rollback_revision_snapshot(
    snapshot: dict[str, Any],
    before_summary: dict[str, Any],
    rolled_back_at: str,
) -> bool:
    conn = get_connection()
    self_check_restored = bool(before_summary)
    try:
        conn.execute("BEGIN")
        conn.execute(
            """UPDATE chapters
               SET content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (
                snapshot.get("before_content") or "",
                int(snapshot.get("before_word_count") or len(snapshot.get("before_content") or "")),
                snapshot.get("chapter_id"),
            ),
        )
        if self_check_restored:
            checked_at = before_summary.get("checked_at") or rolled_back_at
            existing = conn.execute(
                """SELECT id
                   FROM chapter_self_checks
                   WHERE novel_id = ? AND chapter_number = ?""",
                (snapshot.get("novel_id"), snapshot.get("chapter_number")),
            ).fetchone()
            restored_payload = {
                **before_summary,
                "source": "revision_rollback",
                "restored_from_revision_id": snapshot.get("id"),
                "checked_at": checked_at,
            }
            if existing:
                conn.execute(
                    """UPDATE chapter_self_checks
                       SET check_result = ?, overall_rating = ?, checked_at = ?
                       WHERE novel_id = ? AND chapter_number = ?""",
                    (
                        json.dumps(restored_payload, ensure_ascii=False),
                        restored_payload.get("overall_rating") or "",
                        checked_at,
                        snapshot.get("novel_id"),
                        snapshot.get("chapter_number"),
                    ),
                )
            else:
                conn.execute(
                    """INSERT INTO chapter_self_checks
                       (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        f"check_{snapshot.get('novel_id')}_ch{snapshot.get('chapter_number')}_{uuid4().hex[:8]}",
                        snapshot.get("novel_id"),
                        snapshot.get("chapter_number"),
                        json.dumps(restored_payload, ensure_ascii=False),
                        restored_payload.get("overall_rating") or "",
                        checked_at,
                    ),
                )
        conn.execute(
            """UPDATE chapter_revision_snapshots
               SET status = 'rolled_back', rolled_back_at = ?
               WHERE id = ?""",
            (rolled_back_at, snapshot.get("id")),
        )
        conn.commit()
        return self_check_restored
    except Exception:
        conn.rollback()
        raise


def _latest_self_check(novel_id: str, chapter_number: int) -> dict[str, Any] | None:
    return fetch_one(
        """SELECT check_result, overall_rating, checked_at
           FROM chapter_self_checks
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY checked_at DESC
           LIMIT 1""",
        (novel_id, chapter_number),
    )


def _validate_revision_batch_request(
    novel_id: str,
    *,
    limit: int,
    confirm_llm: bool,
    max_llm_calls: int,
    auto_apply: bool,
    rerun_self_check: bool,
) -> tuple[list[dict[str, Any]], int, int, int]:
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

    return items, estimated_llm_calls, limit, max_llm_calls


def _create_revision_batch_record(
    *,
    batch_id: str,
    novel_id: str,
    total_items: int,
    max_llm_calls: int,
    auto_apply: bool,
    rerun_self_check: bool,
    created_at: str,
    status: str = "running",
) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, max_llm_calls, auto_apply, rerun_self_check,
            content_included, lease_owner, lease_expires_at, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            batch_id,
            novel_id,
            status,
            total_items,
            max_llm_calls,
            1 if auto_apply else 0,
            1 if rerun_self_check else 0,
            0,
            "",
            "",
            created_at,
            created_at,
        ),
    )
    conn.commit()


def _create_revision_batch_item(
    batch_item_id: str,
    batch_id: str,
    novel_id: str,
    item: dict[str, Any],
    execution_status: str = "running",
) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO chapter_revision_batch_items
           (id, batch_id, novel_id, chapter_id, chapter_number, title,
            status_before, execution_status, overall_score_before)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            batch_item_id,
            batch_id,
            novel_id,
            item.get("chapter_id") or "",
            int(item.get("chapter_number") or 0),
            item.get("title") or "",
            item.get("status") or "",
            execution_status,
            item.get("overall_score"),
        ),
    )
    conn.commit()


def _update_revision_batch_item(batch_item_id: str, result: dict[str, Any]) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batch_items
           SET execution_status = ?, revision_id = ?, overall_score_after = ?,
               overall_rating_after = ?, error = ?, updated_at = ?
           WHERE id = ?""",
        (
            result.get("execution_status") or "",
            result.get("revision_id") or "",
            result.get("overall_score_after"),
            result.get("overall_rating_after") or "",
            result.get("error") or "",
            _utc_now(),
            batch_item_id,
        ),
    )
    conn.commit()


def _mark_revision_batch_running(batch_id: str) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batches
           SET status = 'running', updated_at = ?
           WHERE id = ? AND status = 'pending'""",
        (_utc_now(), batch_id),
    )
    conn.commit()


def _mark_revision_batch_item_running(batch_item_id: str) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = ?
           WHERE id = ? AND execution_status = 'pending'""",
        (_utc_now(), batch_item_id),
    )
    conn.commit()


def _set_revision_batch_status(batch_id: str, status: str) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batches
           SET status = ?, updated_at = ?
           WHERE id = ?""",
        (status, _utc_now(), batch_id),
    )
    conn.commit()


def _skip_pending_revision_batch_items(batch_id: str, reason: str) -> None:
    items = fetch_all(
        """SELECT novel_id, chapter_number, title
           FROM chapter_revision_batch_items
           WHERE batch_id = ? AND execution_status IN ('pending', 'running')""",
        (batch_id,),
    )
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'skipped', error = ?, updated_at = ?
           WHERE batch_id = ? AND execution_status IN ('pending', 'running')""",
        (reason, _utc_now(), batch_id),
    )
    conn.commit()
    for item in items:
        record_revision_batch_event(
            batch_id,
            "revision_item_skipped",
            novel_id=item.get("novel_id") or "",
            severity="warning",
            chapter_number=int(item.get("chapter_number") or 0),
            message=_revision_item_event_message("skipped", {**item, "error": reason}),
            payload={"reason": reason},
        )


def _reset_failed_revision_batch_items(batch_id: str) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'pending', revision_id = '', overall_score_after = NULL,
               overall_rating_after = '', error = '', updated_at = ?
           WHERE batch_id = ? AND execution_status = 'failed'""",
        (_utc_now(), batch_id),
    )
    conn.commit()


def _reset_active_revision_batch_items(batch_id: str) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'pending', error = '', updated_at = ?
           WHERE batch_id = ? AND execution_status = 'running'""",
        (_utc_now(), batch_id),
    )
    conn.commit()


def _update_revision_batch_record(
    *,
    batch_id: str,
    status: str,
    completed_count: int,
    failed_count: int,
    skipped_count: int,
    llm_calls_performed: int,
) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE chapter_revision_batches
           SET status = ?, completed_count = ?, failed_count = ?, skipped_count = ?,
               llm_calls_performed = ?, updated_at = ?
           WHERE id = ?""",
        (
            status,
            completed_count,
            failed_count,
            skipped_count,
            llm_calls_performed,
            _utc_now(),
            batch_id,
        ),
    )
    conn.commit()


def _refresh_revision_batch_counts(
    batch_id: str,
    llm_calls_performed: int,
    *,
    status: str | None = None,
) -> None:
    rows = fetch_all(
        """SELECT execution_status
           FROM chapter_revision_batch_items
           WHERE batch_id = ?""",
        (batch_id,),
    )
    completed_count = sum(1 for item in rows if item.get("execution_status") == "completed")
    failed_count = sum(1 for item in rows if item.get("execution_status") == "failed")
    skipped_count = sum(1 for item in rows if item.get("execution_status") == "skipped")
    if status is None:
        batch = fetch_one("SELECT status FROM chapter_revision_batches WHERE id = ?", (batch_id,))
        status = "cancel_requested" if batch and batch.get("status") == "cancel_requested" else "running"
    _update_revision_batch_record(
        batch_id=batch_id,
        status=status,
        completed_count=completed_count,
        failed_count=failed_count,
        skipped_count=skipped_count,
        llm_calls_performed=llm_calls_performed,
    )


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


def _summary_actions(status_counts: dict[str, int]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    if status_counts["missing"]:
        actions.append(
            {
                "type": "run_missing_self_checks",
                "label": "补齐缺失自检",
                "count": status_counts["missing"],
                "requires_llm": True,
            }
        )
    if status_counts["invalid"]:
        actions.append(
            {
                "type": "rerun_invalid_self_checks",
                "label": "重跑异常自检",
                "count": status_counts["invalid"],
                "requires_llm": True,
            }
        )
    if status_counts["low_score"]:
        actions.append(
            {
                "type": "revise_low_score_chapters",
                "label": "修订低分章节",
                "count": status_counts["low_score"],
                "requires_llm": False,
            }
        )
    if not actions:
        actions.append(
            {
                "type": "self_checks_ready",
                "label": "自检覆盖已满足",
                "count": status_counts["ok"],
                "requires_llm": False,
            }
        )
    return actions
