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
from ._utils import _utc_now, _load_json_dict, _is_revision_batch_recoverable
from ._reporter import (
    record_revision_batch_event, _revision_batch_status_response,
    _revision_item_event_message, _revision_item_event_payload,
)
from ._db_ops import (
    _set_revision_batch_status, _skip_pending_revision_batch_items,
    _reset_failed_revision_batch_items, _reset_active_revision_batch_items,
    _refresh_revision_batch_counts,
)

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
    post_rollback_warning = None
    try:
        from web.api.services.chapter_result_contract import save_chapter_result_contract_sync

        save_chapter_result_contract_sync(
            novel_id=snapshot.get("novel_id") or "",
            chapter_id=snapshot.get("chapter_id") or "",
            chapter_number=int(snapshot.get("chapter_number") or 0),
            title=snapshot.get("title") or "",
            content=snapshot.get("before_content") or "",
            source="revision_rollback",
        )
    except Exception as exc:
        logger.warning("章节正文已回滚，但成稿契约刷新失败: %s", exc, exc_info=True)
        post_rollback_warning = "正文已恢复，但成稿契约未能刷新；请稍后重新检查。"

    result = {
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
    if post_rollback_warning:
        result["post_rollback_warning"] = post_rollback_warning
    return result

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

def _rollback_revision_snapshot(
    snapshot: dict[str, Any],
    before_summary: dict[str, Any],
    rolled_back_at: str,
) -> bool:
    if snapshot.get("source") == "editor_save":
        from web.api.services.chapter_edit_store import rollback_editor_snapshot

        rollback_editor_snapshot(snapshot.get("id") or "", rolled_back_at)
        return False
    from web.api.services.chapter_edit_store import ChapterVersionConflictError, chapter_content_version

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        snapshot_row = conn.execute(
            "SELECT * FROM chapter_revision_snapshots WHERE id = ?", (snapshot.get("id"),)
        ).fetchone()
        if snapshot_row is None:
            raise LookupError("revision snapshot not found")
        snapshot = dict(snapshot_row)
        if snapshot.get("status") != "applied" or snapshot.get("source") == "editor_save":
            raise ValueError("revision snapshot is not rollbackable")
        chapter_row = conn.execute(
            "SELECT * FROM chapters WHERE id = ?", (snapshot.get("chapter_id"),)
        ).fetchone()
        if chapter_row is None:
            raise LookupError("chapter not found")
        chapter = dict(chapter_row)
        if (
            chapter.get("novel_id") != snapshot.get("novel_id")
            or int(chapter.get("chapter_number") or 0) != int(snapshot.get("chapter_number") or 0)
            or (chapter.get("content") or "") != (snapshot.get("after_content") or "")
            or int(chapter.get("word_count") or 0) != int(snapshot.get("after_word_count") or 0)
        ):
            raise ChapterVersionConflictError(chapter_content_version(chapter))

        # 旧快照没有可靠的修订后标题；只恢复正文、字数与原有自检，不覆盖新标题。
        before_summary = _load_json_dict(snapshot.get("before_self_check"))
        self_check_restored = bool(before_summary)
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
    except Exception as e:
        logger.error("自检回滚失败: %s", e)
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
