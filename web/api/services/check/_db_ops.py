from __future__ import annotations

import logging
from typing import Any

from web.database import fetch_all, fetch_one, get_connection

from ._constants import *
from ._utils import _utc_now
from ._reporter import record_revision_batch_event, _revision_item_event_message

logger = logging.getLogger(__name__)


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
