"""Unified metadata-only task snapshots for the Web task center."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from web.api.services.chapter_self_check_plan import (
    REVISION_BATCH_ACTIVE_STATUSES,
    REVISION_BATCH_LEASE_SECONDS,
    REVISION_BATCH_STALE_AFTER_SECONDS,
    REVISION_BATCH_TERMINAL_STATUSES,
    get_low_score_revision_batch,
    list_revision_batch_events,
)
from web.api.services.generation_batch_store import (
    BATCH_TERMINAL_STATUSES,
    GenerationBatchStore,
)
from web.api.services.generation_run_strategy import build_generation_run_strategy
from web.api.services.generation_task_store import GenerationTaskStore, redact_sensitive_text
from web.database import fetch_all, fetch_one


GENERATION_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
BATCH_ACTIVE_STATUSES = {"pending", "running", "paused", "cancelling"}


async def build_task_snapshot_index(
    task_manager: Any,
    *,
    novel_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """Aggregate generation and revision batch tasks without returning content."""

    safe_limit = max(1, min(int(limit or 100), 200))
    generation_tasks = await task_manager.get_all_tasks()
    snapshots: list[dict[str, Any]] = []

    for task in generation_tasks:
        if novel_id and task.get("novel_id") != novel_id:
            continue
        snapshots.append(_generation_task_snapshot(task))

    for batch in _list_generation_batches(novel_id=novel_id, limit=safe_limit):
        snapshots.append(_generation_batch_snapshot(batch))

    for batch in _list_revision_batches(novel_id=novel_id, limit=safe_limit):
        snapshots.append(_revision_batch_snapshot(batch))

    snapshots.sort(key=_snapshot_sort_key, reverse=True)
    snapshots = snapshots[:safe_limit]

    return {
        "items": snapshots,
        "summary": _snapshot_summary(snapshots),
        "filters": {
            "novel_id": novel_id,
            "limit": safe_limit,
        },
        "content_included": False,
        "safeguards": {
            "metadata_only": True,
            "manuscript_content_returned": False,
            "draft_content_returned": False,
            "raw_self_check_returned": False,
            "config_returned": False,
            "secret_values_redacted": True,
        },
    }


async def get_task_snapshot_detail(
    task_manager: Any,
    task_type: str,
    task_id: str,
    *,
    event_limit: int = 20,
) -> dict[str, Any]:
    """Return metadata-only detail for one unified task snapshot."""

    normalized_type = _normalize_task_type(task_type)
    if normalized_type == "generation":
        return await _generation_task_detail(task_manager, task_id, event_limit=event_limit)
    if normalized_type == "batch_generation":
        return _generation_batch_task_detail(task_id, event_limit=event_limit)
    if normalized_type == "low_score_revision_batch":
        return _revision_batch_task_detail(task_id)
    raise ValueError("unsupported task snapshot type")


async def build_unified_task_events(
    task_manager: Any,
    *,
    novel_id: str | None = None,
    limit: int = 100,
    offset: int = 0,
    task_type: str | None = None,
    severity: str | None = None,
    event_type: str | None = None,
    time_range: str | None = None,
) -> dict[str, Any]:
    """Build a metadata-only timeline across generation and revision tasks."""

    safe_limit = max(1, min(int(limit or 100), 200))
    safe_offset = max(0, min(int(offset or 0), 1000))
    event_filters = _normalize_event_filters(
        task_type=task_type,
        severity=severity,
        event_type=event_type,
        time_range=time_range,
    )
    fetch_limit = min(200, max(safe_limit + safe_offset, safe_limit))
    if any(value for key, value in event_filters.items() if key != "time_range") or event_filters["time_range"] != "all":
        fetch_limit = 200
    generation_events = (
        _generation_timeline_events(novel_id=novel_id, limit=fetch_limit)
        if _event_filter_allows_task_type(event_filters, "generation")
        else []
    )
    revision_events = (
        _revision_batch_timeline_events(novel_id=novel_id, limit=fetch_limit)
        if _event_filter_allows_task_type(event_filters, "low_score_revision_batch")
        else []
    )
    batch_events = (
        _generation_batch_timeline_events(novel_id=novel_id, limit=fetch_limit)
        if _event_filter_allows_task_type(event_filters, "batch_generation")
        else []
    )
    events = [*generation_events, *batch_events, *revision_events]
    events = _filter_timeline_events(events, event_filters)
    events.sort(key=_event_sort_key, reverse=True)
    total_count = len(events)
    paged_events = events[safe_offset:safe_offset + safe_limit]

    return {
        "events": paged_events,
        "summary": _event_timeline_summary(paged_events, total_count=total_count),
        "pagination": {
            "limit": safe_limit,
            "offset": safe_offset,
            "returned_count": len(paged_events),
            "total_count": total_count,
            "has_more": safe_offset + safe_limit < total_count,
            "next_offset": safe_offset + len(paged_events) if safe_offset + safe_limit < total_count else None,
        },
        "filters": {
            "novel_id": novel_id,
            "limit": safe_limit,
            "offset": safe_offset,
            "task_type": event_filters["task_type"],
            "severity": event_filters["severity"],
            "event_type": event_filters["event_type"],
            "time_range": event_filters["time_range"],
        },
        "content_included": False,
        "safeguards": {
            "metadata_only": True,
            "manuscript_content_returned": False,
            "draft_content_returned": False,
            "raw_self_check_returned": False,
            "event_payload_returned": False,
            "config_returned": False,
            "secret_values_redacted": True,
        },
    }


async def build_task_monitoring_summary(
    task_manager: Any,
    *,
    novel_id: str | None = None,
    limit: int = 100,
    event_limit: int = 100,
) -> dict[str, Any]:
    """Return a compact metadata-only production monitoring summary."""

    safe_limit = max(1, min(int(limit or 100), 200))
    safe_event_limit = max(1, min(int(event_limit or 100), 200))
    snapshot_index = await build_task_snapshot_index(
        task_manager,
        novel_id=novel_id,
        limit=safe_limit,
    )
    event_index = await build_unified_task_events(
        task_manager,
        novel_id=novel_id,
        limit=safe_event_limit,
    )
    snapshots = snapshot_index.get("items") or []
    events = event_index.get("events") or []
    problem_events = [
        _monitor_problem_event(event)
        for event in events
        if str(event.get("severity") or "info") in {"error", "warning"}
    ][:8]
    summary = _monitoring_summary(snapshots, events)

    return {
        "health": _monitoring_health(summary),
        "summary": summary,
        "attention_items": _monitor_attention_items(snapshots)[:8],
        "recent_problem_events": problem_events,
        "filters": {
            "novel_id": novel_id,
            "limit": safe_limit,
            "event_limit": safe_event_limit,
        },
        "content_included": False,
        "safeguards": {
            "metadata_only": True,
            "manuscript_content_returned": False,
            "draft_content_returned": False,
            "raw_self_check_returned": False,
            "event_payload_returned": False,
            "config_returned": False,
            "secret_values_redacted": True,
        },
    }


async def build_operations_summary(
    task_manager: Any,
    *,
    novel_id: str | None = None,
    limit: int = 100,
    event_limit: int = 100,
) -> dict[str, Any]:
    """Return a metadata-only Web operations summary for the main workspace."""

    task_monitor = await build_task_monitoring_summary(
        task_manager,
        novel_id=novel_id,
        limit=limit,
        event_limit=event_limit,
    )
    publish_readiness = _operations_publish_readiness(novel_id)
    semantic_health = _operations_semantic_health()
    narrative_context = _operations_narrative_context(novel_id)
    manual_actions = _operations_manual_actions(
        task_monitor,
        publish_readiness,
        semantic_health,
        narrative_context,
    )
    health = _operations_health(task_monitor, publish_readiness, semantic_health, narrative_context, manual_actions)

    return {
        "health": health,
        "task_monitor": task_monitor,
        "publish_readiness": publish_readiness,
        "semantic_dependency_health": semantic_health,
        "narrative_context": narrative_context,
        "manual_actions": manual_actions,
        "summary": {
            "health_level": health["level"],
            "manual_action_count": len(manual_actions),
            "task_health_level": (task_monitor.get("health") or {}).get("level", "unknown"),
            "readiness_status": publish_readiness.get("status"),
            "semantic_status": semantic_health.get("status"),
            "narrative_context_status": narrative_context.get("status"),
            "narrative_go_no_go_saved": (narrative_context.get("go_no_go") or {}).get("snapshot_saved"),
            "narrative_shadow_prompt_audit_saved": (
                narrative_context.get("shadow_prompt_audit") or {}
            ).get("audit_saved"),
            "content_included": False,
        },
        "filters": {
            "novel_id": novel_id,
            "limit": max(1, min(int(limit or 100), 200)),
            "event_limit": max(1, min(int(event_limit or 100), 200)),
        },
        "content_included": False,
        "safeguards": {
            "metadata_only": True,
            "manuscript_content_returned": False,
            "draft_content_returned": False,
            "raw_self_check_returned": False,
            "event_payload_returned": False,
            "config_returned": False,
            "secret_values_redacted": True,
        },
    }


async def _generation_task_detail(
    task_manager: Any,
    task_id: str,
    *,
    event_limit: int,
) -> dict[str, Any]:
    status = await task_manager.get_task_status(task_id)
    if not status:
        raise LookupError("task snapshot not found")

    events_payload = await task_manager.get_task_events(task_id, limit=event_limit)
    events = _safe_generation_events((events_payload or {}).get("events") or [])
    event_summary = dict((events_payload or {}).get("summary") or {})
    event_summary.pop("recent_events", None)

    return {
        "task_id": task_id,
        "task_type": "generation",
        "snapshot": _generation_task_snapshot(status),
        "detail": {
            "events": events,
            "event_summary": event_summary,
            "failed_chapter_numbers": _safe_int_list(status.get("failed_chapter_numbers")),
            "completed_chapter_numbers": _safe_int_list(status.get("completed_chapter_numbers")),
        },
        "content_included": False,
        "safeguards": _detail_safeguards(),
    }


def _revision_batch_task_detail(batch_id: str) -> dict[str, Any]:
    batch_row = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch_row:
        raise LookupError("task snapshot not found")

    batch = get_low_score_revision_batch(batch_id)
    return {
        "task_id": batch_id,
        "task_type": "low_score_revision_batch",
        "snapshot": _revision_batch_snapshot(batch_row),
        "detail": {
            "summary": batch.get("summary") or {},
            "items": [_safe_revision_batch_item(item) for item in batch.get("results") or []],
            "recoverable": bool(batch.get("recoverable")),
        },
        "content_included": False,
        "safeguards": _detail_safeguards(),
    }


def _generation_batch_task_detail(batch_id: str, *, event_limit: int) -> dict[str, Any]:
    store = GenerationBatchStore()
    batch = store.get_batch(batch_id)
    if not batch:
        raise LookupError("task snapshot not found")

    events = store.list_events(batch_id, limit=event_limit)
    return {
        "task_id": batch_id,
        "task_type": "batch_generation",
        "snapshot": _generation_batch_snapshot(batch),
        "detail": {
            "items": [_safe_generation_batch_item(item) for item in store.list_items(batch_id)],
            "events": [_safe_generation_batch_event(event) for event in events],
            "fuse_summary": _latest_batch_fuse_summary(events),
        },
        "content_included": False,
        "safeguards": _detail_safeguards(),
    }


def _list_generation_batches(*, novel_id: str | None, limit: int) -> list[dict[str, Any]]:
    store = GenerationBatchStore()
    store.ensure_schema()
    safe_limit = max(1, min(int(limit or 100), 200))
    if novel_id:
        rows = fetch_all(
            """SELECT DISTINCT b.id
               FROM generation_batches b
               JOIN generation_batch_items i ON i.batch_id = b.id
               WHERE i.novel_id = ?
               ORDER BY b.updated_at DESC, b.created_at DESC
               LIMIT ?""",
            (novel_id, safe_limit),
        )
    else:
        rows = fetch_all(
            """SELECT id
               FROM generation_batches
               ORDER BY updated_at DESC, created_at DESC
               LIMIT ?""",
            (safe_limit,),
        )
    batches = [store.get_batch(str(row.get("id") or "")) for row in rows]
    return [batch for batch in batches if batch]


def _list_revision_batches(*, novel_id: str | None, limit: int) -> list[dict[str, Any]]:
    params: tuple[Any, ...]
    where = ""
    if novel_id:
        where = "WHERE novel_id = ?"
        params = (novel_id, limit)
    else:
        params = (limit,)
    return fetch_all(
        f"""SELECT *
            FROM chapter_revision_batches
            {where}
            ORDER BY updated_at DESC, created_at DESC
            LIMIT ?""",
        params,
    )


def _generation_timeline_events(*, novel_id: str | None, limit: int) -> list[dict[str, Any]]:
    store = GenerationTaskStore()
    events = store.list_recent_events(novel_id=novel_id, limit=limit)
    return [_safe_generation_timeline_event(event) for event in events]


def _generation_batch_timeline_events(*, novel_id: str | None, limit: int) -> list[dict[str, Any]]:
    store = GenerationBatchStore()
    store.ensure_schema()
    safe_limit = max(1, min(int(limit or 100), 200))
    if novel_id:
        rows = fetch_all(
            """SELECT DISTINCT e.*
               FROM generation_batch_events e
               JOIN generation_batch_items i ON i.batch_id = e.batch_id
               WHERE i.novel_id = ?
               ORDER BY e.created_at DESC
               LIMIT ?""",
            (novel_id, safe_limit),
        )
    else:
        rows = fetch_all(
            """SELECT *
               FROM generation_batch_events
               ORDER BY created_at DESC
               LIMIT ?""",
            (safe_limit,),
        )
    events = [store._event_row_to_record(row) for row in rows]
    return [_safe_generation_batch_timeline_event(event) for event in events]


def _revision_batch_timeline_events(*, novel_id: str | None, limit: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    persisted_events = list_revision_batch_events(novel_id=novel_id, limit=limit)
    batch_ids_with_events = {str(event.get("batch_id") or "") for event in persisted_events}
    events.extend(_safe_revision_batch_persisted_event(event) for event in persisted_events)
    for batch in _list_revision_batches(novel_id=novel_id, limit=limit):
        batch_id = str(batch.get("id") or "")
        if batch_id in batch_ids_with_events:
            continue
        batch_event = _revision_batch_lifecycle_event(batch)
        if batch_event:
            events.append(batch_event)
        for item in _list_revision_batch_event_items(batch_id=batch_id, limit=limit):
            events.append(_revision_batch_item_event(batch, item))
    events.sort(key=_event_sort_key, reverse=True)
    return events[:limit]


def _list_revision_batch_event_items(*, batch_id: str, limit: int) -> list[dict[str, Any]]:
    return fetch_all(
        """SELECT *
           FROM chapter_revision_batch_items
           WHERE batch_id = ?
             AND execution_status IN ('completed', 'failed', 'skipped', 'running')
           ORDER BY updated_at DESC, created_at DESC
           LIMIT ?""",
        (batch_id, max(1, min(limit, 200))),
    )


def _generation_task_snapshot(task: dict[str, Any]) -> dict[str, Any]:
    task_id = str(task.get("task_id") or "")
    status = str(task.get("status") or "unknown")
    can_control = bool(task.get("can_control"))
    is_terminal = bool(task.get("is_done")) or status in GENERATION_TERMINAL_STATUSES
    error_message = _safe_text(task.get("error_message"))
    recovery_hint = _safe_text(task.get("recovery_hint"))
    lease = task.get("lease") if isinstance(task.get("lease"), dict) else {}
    next_action_summary = _generation_next_action_summary(
        task,
        status=status,
        is_terminal=is_terminal,
        error_message=error_message,
    )
    return {
        "id": f"generation:{task_id}",
        "task_id": task_id,
        "task_type": "generation",
        "source": "generation_task",
        "novel_id": task.get("novel_id"),
        "status": status,
        "is_terminal": is_terminal,
        "persisted": bool(task.get("persisted")),
        "recovered_from_db": bool(task.get("recovered_from_db")),
        "progress_percent": _safe_float(task.get("progress_percent")),
        "lease": {
            "leased": bool(lease.get("leased")),
            "expires_at": lease.get("expires_at") or "",
            "lease_seconds": _safe_int(task.get("lease_seconds")),
        },
        "summary": {
            "current_chapter": _safe_int(task.get("current_chapter")),
            "total_chapters": _safe_int(task.get("total_chapters")),
            "completed_chapters": _safe_int(task.get("completed_chapters")),
            "failed_chapters": _safe_int(task.get("failed_chapters")),
            "completed_chapter_numbers": _safe_int_list(task.get("completed_chapter_numbers")),
            "failed_chapter_numbers": _safe_int_list(task.get("failed_chapter_numbers")),
            "estimated_time_remaining": task.get("estimated_time_remaining"),
            "seconds_since_update": task.get("seconds_since_update"),
            "is_stale": bool(task.get("is_stale")),
            "has_checkpoint": bool(task.get("has_checkpoint")),
            "is_resumable": bool(task.get("is_resumable")),
            "checkpoint_completed_chapters": _safe_int(task.get("checkpoint_completed_chapters")),
            "checkpoint_total_chapters": _safe_int(task.get("checkpoint_total_chapters")),
            "event_count": _safe_int(task.get("event_count")),
            "error_count": _safe_int(task.get("error_count")),
            "warning_count": _safe_int(task.get("warning_count")),
        },
        "controls": {
            "can_cancel": can_control and status in {"pending", "running", "paused"},
            "can_pause": can_control and status in {"pending", "running"},
            "can_resume": can_control and status == "paused",
            "can_retry": bool(task.get("is_resumable")),
            "can_view_events": True,
        },
        "timestamps": {
            "created_at": task.get("created_at"),
            "started_at": task.get("started_at"),
            "updated_at": task.get("updated_at") or task.get("last_update_at"),
            "last_update_at": task.get("last_update_at"),
            "completed_at": task.get("completed_at"),
        },
        "error_message": error_message,
        "recovery_hint": recovery_hint,
        "next_action_summary": next_action_summary,
        "routes": {
            "status": f"/api/generator/status/{task_id}",
            "cancel": f"/api/generator/cancel/{task_id}",
            "pause": f"/api/generator/pause/{task_id}",
            "resume": f"/api/generator/continue/{task_id}",
            "retry": f"/api/generator/resume/{task_id}",
            "events": f"/api/generator/tasks/{task_id}/events",
        },
        "content_included": False,
    }


def _generation_batch_snapshot(batch: dict[str, Any]) -> dict[str, Any]:
    batch_id = str(batch.get("batch_id") or "")
    status = str(batch.get("status") or "unknown")
    store = GenerationBatchStore()
    items = store.list_items(batch_id) if batch_id else []
    events = store.list_events(batch_id, limit=20) if batch_id else []
    total_items = _safe_int(batch.get("total_items") or len(items))
    completed_items = _safe_int(batch.get("completed_items"))
    failed_items = _safe_int(batch.get("failed_items"))
    running_items = _safe_int(batch.get("running_items"))
    cancelled_items = sum(1 for item in items if item.get("status") == "cancelled")
    paused_items = sum(1 for item in items if item.get("status") == "paused")
    pending_items = sum(1 for item in items if item.get("status") == "pending")
    processed_items = completed_items + failed_items + cancelled_items
    is_terminal = status in BATCH_TERMINAL_STATUSES
    error_message = _safe_text(batch.get("error_summary"))
    fuse_summary = _latest_batch_fuse_summary(events)
    next_action_summary = _generation_batch_next_action_summary(
        status=status,
        failed_items=failed_items,
        is_terminal=is_terminal,
        error_message=error_message,
        fuse_summary=fuse_summary,
    )

    return {
        "id": f"batch_generation:{batch_id}",
        "task_id": batch_id,
        "task_type": "batch_generation",
        "source": "generation_batch",
        "novel_id": _batch_primary_novel_id(items),
        "status": status,
        "is_terminal": is_terminal,
        "persisted": True,
        "recovered_from_db": False,
        "progress_percent": _safe_batch_progress_percent(status, processed_items, total_items),
        "lease": {
            "leased": False,
            "expires_at": "",
            "lease_seconds": 0,
        },
        "summary": {
            "total_items": total_items,
            "completed_items": completed_items,
            "failed_items": failed_items,
            "running_items": running_items,
            "cancelled_items": cancelled_items,
            "paused_items": paused_items,
            "pending_items": pending_items,
            "event_count": len(events),
            "error_count": sum(1 for event in events if event.get("severity") == "error"),
            "warning_count": sum(1 for event in events if event.get("severity") == "warning"),
            "fuse_tripped": fuse_summary is not None,
        },
        "controls": {
            "can_cancel": status in BATCH_ACTIVE_STATUSES and status != "cancelling",
            "can_pause": status == "running",
            "can_resume": status == "paused",
            "can_retry": failed_items > 0 or status in {"failed", "completed_with_issues"},
            "can_view_events": True,
        },
        "timestamps": {
            "created_at": batch.get("created_at"),
            "started_at": batch.get("started_at"),
            "updated_at": batch.get("updated_at"),
            "last_update_at": batch.get("updated_at"),
            "completed_at": batch.get("completed_at"),
        },
        "error_message": error_message,
        "recovery_hint": "",
        "fuse_summary": fuse_summary,
        "next_action_summary": next_action_summary,
        "routes": {
            "status": f"/api/generator/batches/{batch_id}",
            "detail": f"/api/generator/task-snapshots/batch_generation/{batch_id}",
            "start": f"/api/generator/batches/{batch_id}/start",
            "pause": f"/api/generator/batches/{batch_id}/pause",
            "resume": f"/api/generator/batches/{batch_id}/resume",
            "continue": f"/api/generator/batches/{batch_id}/resume",
            "cancel": f"/api/generator/batches/{batch_id}/cancel",
            "retry": f"/api/generator/batches/{batch_id}/retry-failed",
            "events": f"/api/generator/batches/{batch_id}/events",
        },
        "content_included": False,
    }


def _revision_batch_snapshot(batch: dict[str, Any]) -> dict[str, Any]:
    batch_id = str(batch.get("id") or "")
    status = str(batch.get("status") or "unknown")
    total_items = _safe_int(batch.get("total_items"))
    completed_count = _safe_int(batch.get("completed_count"))
    failed_count = _safe_int(batch.get("failed_count"))
    skipped_count = _safe_int(batch.get("skipped_count"))
    processed_count = completed_count + failed_count + skipped_count
    pending_count = max(total_items - processed_count, 0)
    is_terminal = status in REVISION_BATCH_TERMINAL_STATUSES
    recoverable = _revision_batch_recoverable(batch)
    lease = _revision_batch_lease(batch)
    next_action_summary = _revision_batch_next_action_summary(
        status=status,
        failed_count=failed_count,
        recoverable=recoverable,
        is_terminal=is_terminal,
    )
    return {
        "id": f"low_score_revision_batch:{batch_id}",
        "task_id": batch_id,
        "task_type": "low_score_revision_batch",
        "source": "chapter_revision_batch",
        "novel_id": batch.get("novel_id"),
        "status": status,
        "is_terminal": is_terminal,
        "progress_percent": _batch_progress_percent(status, processed_count, total_items),
        "lease": lease,
        "summary": {
            "total_items": total_items,
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "pending_count": pending_count,
            "llm_calls_performed": _safe_int(batch.get("llm_calls_performed")),
            "max_llm_calls": _safe_int(batch.get("max_llm_calls")),
            "auto_apply": bool(batch.get("auto_apply")),
            "rerun_self_check": bool(batch.get("rerun_self_check")),
            "recoverable": recoverable,
        },
        "controls": {
            "can_cancel": status in REVISION_BATCH_ACTIVE_STATUSES,
            "can_pause": False,
            "can_resume": recoverable,
            "can_retry": status in {"completed_with_issues", "failed"} and failed_count > 0,
            "can_view_events": False,
        },
        "timestamps": {
            "created_at": batch.get("created_at"),
            "started_at": batch.get("created_at"),
            "updated_at": batch.get("updated_at"),
            "last_update_at": batch.get("updated_at"),
            "completed_at": batch.get("updated_at") if is_terminal else None,
        },
        "error_message": "",
        "recovery_hint": (
            "revision batch appears stale and can be resumed"
            if recoverable
            else ""
        ),
        "next_action_summary": next_action_summary,
        "routes": {
            "status": f"/api/chapters/revision-batches/{batch_id}",
            "cancel": f"/api/chapters/revision-batches/{batch_id}/cancel",
            "retry": f"/api/chapters/revision-batches/{batch_id}/retry-failed",
            "resume": f"/api/chapters/revision-batches/{batch_id}/resume",
        },
        "content_included": False,
    }


def _generation_next_action_summary(
    task: dict[str, Any],
    *,
    status: str,
    is_terminal: bool,
    error_message: str,
) -> dict[str, Any]:
    failed_count = _safe_int(task.get("failed_chapters"))
    if status == "cancel_requested":
        return _next_action_summary(
            "cancel_requested",
            "取消中",
            "任务正在取消，等待后台收敛状态。",
            "warning",
        )
    has_blocking_error = (
        failed_count > 0
        or status in {"failed", "completed_with_issues"}
        or (is_terminal and bool(error_message))
    )
    if has_blocking_error:
        return _next_action_summary(
            "pause_for_repair",
            "暂停修复",
            "存在失败章节或异常事件，先修复或重跑失败章节。",
            "error",
            requires_operator_action=True,
        )
    if not is_terminal and status in {"pending", "running"}:
        return _next_action_summary(
            "wait_for_completion",
            "生成中",
            "批次仍在运行，完成后再判断复盘、修复或扩批。",
            "active",
        )
    if not is_terminal and status == "paused":
        return _next_action_summary(
            "resume_checkpoint",
            "恢复断点",
            "任务已暂停，可从断点继续或先查看事件。",
            "warning",
            requires_operator_action=True,
        )

    phase_gate = _generation_phase_gate_state(task)
    if phase_gate.get("due") and phase_gate.get("completed"):
        return _next_action_summary(
            "continue_expand",
            "继续扩大",
            "阶段复核已完成，可启动下一批生成。",
            "success",
            start_next_batch_allowed=True,
        )
    if phase_gate.get("due"):
        return _next_action_summary(
            "phase_review",
            "阶段复核",
            "已到达阶段闸门，先完成人物状态、伏笔债务、主线漂移、失败恢复和发布合规复核。",
            "warning",
            requires_operator_action=True,
        )
    if is_terminal and status == "completed":
        return _next_action_summary(
            "review_batch",
            "批次复盘",
            "批次已完成，下一步查看批次复盘后决定是否扩大。",
            "info",
            requires_operator_action=True,
        )
    if is_terminal and status == "cancelled":
        return _next_action_summary(
            "cancelled",
            "已取消",
            "任务已取消，如需继续请重新启动或恢复可用断点。",
            "info",
        )
    return _next_action_summary(
        "pending_review",
        "待判断",
        "任务状态已同步，等待更多事件后判断下一步。",
        "info",
    )


def _revision_batch_next_action_summary(
    *,
    status: str,
    failed_count: int,
    recoverable: bool,
    is_terminal: bool,
) -> dict[str, Any]:
    if recoverable:
        return _next_action_summary(
            "resume_revision_batch",
            "恢复修订批次",
            "修订批次心跳超时且可恢复，建议先恢复再继续。",
            "warning",
            requires_operator_action=True,
        )
    if failed_count > 0 or status in {"failed", "completed_with_issues"}:
        return _next_action_summary(
            "retry_failed_revision_items",
            "重试失败项",
            "修订批次存在失败项，建议重试失败项或查看明细。",
            "warning",
            requires_operator_action=True,
        )
    if not is_terminal and status in {"pending", "running"}:
        return _next_action_summary(
            "wait_for_revision_completion",
            "修订运行中",
            "低分章节修订批次正在执行，等待完成后再处理结果。",
            "active",
        )
    if is_terminal and status == "completed":
        return _next_action_summary(
            "revision_completed",
            "修订完成",
            "低分章节修订已完成，可继续后续生产流程。",
            "success",
        )
    return _next_action_summary(
        "review_revision_batch",
        "查看修订状态",
        "修订批次状态已同步，必要时查看明细。",
        "info",
    )


def _generation_batch_next_action_summary(
    *,
    status: str,
    failed_items: int,
    is_terminal: bool,
    error_message: str,
    fuse_summary: dict[str, Any] | None,
) -> dict[str, Any]:
    if fuse_summary:
        return _next_action_summary(
            "inspect_integrity_fuse",
            "熔断复盘",
            fuse_summary.get("reason") or "批次因稿件结构 blocker 熔断，先修复稿件再重试。",
            "error",
            requires_operator_action=True,
        )
    if failed_items > 0 or status in {"failed", "completed_with_issues"} or error_message:
        return _next_action_summary(
            "retry_failed_batch_items",
            "重试失败作品",
            "批量生成存在失败作品，先查看事件和发布阻断后再重试失败项。",
            "error" if status == "failed" else "warning",
            requires_operator_action=True,
        )
    if not is_terminal and status in {"pending", "running"}:
        return _next_action_summary(
            "wait_for_batch_completion",
            "批次运行中",
            "批量生成仍在执行，等待完成或查看实时事件。",
            "active",
        )
    if not is_terminal and status == "paused":
        return _next_action_summary(
            "resume_batch_generation",
            "恢复批次",
            "批量生成已暂停，可从当前批次状态继续。",
            "warning",
            requires_operator_action=True,
        )
    if is_terminal and status == "completed":
        return _next_action_summary(
            "review_batch_generation",
            "批次复盘",
            "批量生成已完成，可查看发布就绪和导出摘要。",
            "success",
        )
    if is_terminal and status == "cancelled":
        return _next_action_summary(
            "batch_cancelled",
            "已取消",
            "批量生成已取消，如需继续请重新创建或重试失败项。",
            "info",
        )
    return _next_action_summary(
        "review_batch_generation",
        "查看批次",
        "批量生成状态已同步，必要时查看详情。",
        "info",
    )


def _generation_phase_gate_state(task: dict[str, Any]) -> dict[str, Any]:
    task_id = str(task.get("task_id") or "")
    if not task_id:
        return {"due": False, "completed": False}

    store = GenerationTaskStore()
    events = store.list_events(task_id, limit=200)
    task_started = next((event for event in events if event.get("event_type") == "task_started"), {})
    start_payload = task_started.get("payload") or {}
    config = task.get("config") if isinstance(task.get("config"), dict) else {}
    novel_id = str(task.get("novel_id") or config.get("novel_id") or "")
    start_chapter = _positive_int(start_payload.get("start_chapter"), 1)
    end_chapter = _positive_int(
        start_payload.get("total_chapters"),
        _positive_int(task.get("total_chapters"), start_chapter),
    )
    novel_defaults = _novel_generation_defaults(novel_id)
    target_total_chapters = max(
        end_chapter,
        _positive_int(novel_defaults.get("target_chapters"), end_chapter),
    )
    chapter_length = _positive_int(
        start_payload.get("chapter_length")
        or config.get("chapter_length")
        or novel_defaults.get("chapter_length"),
        3000,
    )
    long_serial_mode = bool(start_payload.get("long_serial_mode", config.get("long_serial_mode", False)))
    strategy = build_generation_run_strategy(
        total_chapters=target_total_chapters,
        written_chapters=min(end_chapter, target_total_chapters),
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    mode = str(strategy.get("mode") or "")
    manual_review_every = _positive_int(strategy.get("manual_review_every_chapters"), 0)
    due = (
        mode in {"long_form", "mega_serial"}
        and manual_review_every > 0
        and end_chapter > 0
        and end_chapter < target_total_chapters
        and end_chapter % manual_review_every == 0
    )
    completed = any(
        _phase_review_event_matches(event, start_chapter=start_chapter, end_chapter=end_chapter)
        for event in events
    )
    return {
        "due": due,
        "completed": completed,
        "start_chapter": start_chapter,
        "end_chapter": end_chapter,
        "manual_review_every_chapters": manual_review_every,
    }


def _phase_review_event_matches(event: dict[str, Any], *, start_chapter: int, end_chapter: int) -> bool:
    if event.get("event_type") != "phase_review_completed":
        return False
    payload = event.get("payload") or {}
    event_start = _positive_int(payload.get("start_chapter"), start_chapter)
    event_end = _positive_int(payload.get("end_chapter"), end_chapter)
    return event_start == start_chapter and event_end == end_chapter


def _novel_generation_defaults(novel_id: str) -> dict[str, Any]:
    if not novel_id:
        return {}
    row = fetch_one(
        "SELECT target_chapters, chapter_length FROM novels WHERE id = ?",
        (novel_id,),
    )
    return dict(row or {})


def _next_action_summary(
    action: str,
    label: str,
    message: str,
    severity: str,
    *,
    requires_operator_action: bool = False,
    start_next_batch_allowed: bool = False,
) -> dict[str, Any]:
    return {
        "action": action,
        "label": label,
        "message": message,
        "severity": severity,
        "requires_operator_action": bool(requires_operator_action),
        "start_next_batch_allowed": bool(start_next_batch_allowed),
        "content_included": False,
        "llm_calls": False,
    }


def _revision_batch_lease(batch: dict[str, Any]) -> dict[str, Any]:
    expires_at = batch.get("lease_expires_at") or ""
    return {
        "leased": _lease_is_active(expires_at),
        "expires_at": expires_at,
        "lease_seconds": REVISION_BATCH_LEASE_SECONDS,
    }


def _safe_generation_timeline_event(event: dict[str, Any]) -> dict[str, Any]:
    task_id = str(event.get("task_id") or "")
    return {
        "id": f"generation:{event.get('id') or ''}",
        "source": "generation_task_event",
        "task_type": "generation",
        "task_id": task_id,
        "novel_id": event.get("novel_id"),
        "event_type": event.get("event_type") or "",
        "severity": event.get("severity") or "info",
        "chapter_number": event.get("chapter_number"),
        "message": _safe_text(event.get("message")),
        "created_at": event.get("created_at") or "",
        "routes": {
            "task": f"/api/generator/status/{task_id}",
            "detail": f"/api/generator/task-snapshots/generation/{task_id}",
            "events": f"/api/generator/tasks/{task_id}/events",
        },
        "content_included": False,
    }


def _safe_generation_batch_timeline_event(event: dict[str, Any]) -> dict[str, Any]:
    batch_id = str(event.get("batch_id") or "")
    fuse_summary = _batch_fuse_summary(event)
    repair_summary = _batch_repair_summary(event)
    return {
        "id": f"batch_generation:{event.get('id') or ''}",
        "source": "generation_batch_event",
        "task_type": "batch_generation",
        "task_id": batch_id,
        "novel_id": event.get("novel_id"),
        "event_type": event.get("event_type") or "",
        "severity": event.get("severity") or "info",
        "chapter_number": (fuse_summary or {}).get("trigger_chapter_number"),
        "message": _safe_text(event.get("message")),
        "fuse_summary": fuse_summary,
        "repair_summary": repair_summary,
        "created_at": event.get("created_at") or "",
        "routes": {
            "status": f"/api/generator/batches/{batch_id}",
            "detail": f"/api/generator/task-snapshots/batch_generation/{batch_id}",
            "events": f"/api/generator/batches/{batch_id}/events",
        },
        "content_included": False,
    }


def _safe_generation_batch_event(event: dict[str, Any]) -> dict[str, Any]:
    fuse_summary = _batch_fuse_summary(event)
    repair_summary = _batch_repair_summary(event)
    return {
        "id": event.get("id") or "",
        "event_type": event.get("event_type") or "",
        "severity": event.get("severity") or "info",
        "novel_id": event.get("novel_id"),
        "task_id": event.get("task_id"),
        "chapter_number": (fuse_summary or {}).get("trigger_chapter_number"),
        "message": _safe_text(event.get("message")),
        "fuse_summary": fuse_summary,
        "repair_summary": repair_summary,
        "created_at": event.get("created_at") or "",
        "content_included": False,
    }


def _revision_batch_lifecycle_event(batch: dict[str, Any]) -> dict[str, Any] | None:
    batch_id = str(batch.get("id") or "")
    status = str(batch.get("status") or "")
    if not batch_id:
        return None
    return {
        "id": f"low_score_revision_batch:{batch_id}:status",
        "source": "chapter_revision_batch",
        "task_type": "low_score_revision_batch",
        "task_id": batch_id,
        "novel_id": batch.get("novel_id"),
        "event_type": f"revision_batch_{status or 'unknown'}",
        "severity": _revision_batch_status_severity(status),
        "chapter_number": None,
        "message": _revision_batch_status_message(batch),
        "created_at": batch.get("updated_at") or batch.get("created_at") or "",
        "routes": {
            "status": f"/api/chapters/revision-batches/{batch_id}",
            "detail": f"/api/generator/task-snapshots/low_score_revision_batch/{batch_id}",
        },
        "content_included": False,
    }


def _revision_batch_item_event(batch: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    batch_id = str(batch.get("id") or item.get("batch_id") or "")
    item_id = str(item.get("id") or "")
    status = str(item.get("execution_status") or "unknown")
    return {
        "id": f"low_score_revision_batch:{batch_id}:{item_id}",
        "source": "chapter_revision_batch_item",
        "task_type": "low_score_revision_batch",
        "task_id": batch_id,
        "novel_id": item.get("novel_id") or batch.get("novel_id"),
        "event_type": f"revision_item_{status}",
        "severity": _revision_item_status_severity(status),
        "chapter_number": item.get("chapter_number"),
        "message": _revision_item_event_message(item),
        "created_at": item.get("updated_at") or item.get("created_at") or "",
        "routes": {
            "status": f"/api/chapters/revision-batches/{batch_id}",
            "detail": f"/api/generator/task-snapshots/low_score_revision_batch/{batch_id}",
        },
        "content_included": False,
    }


def _safe_revision_batch_persisted_event(event: dict[str, Any]) -> dict[str, Any]:
    batch_id = str(event.get("batch_id") or "")
    return {
        "id": f"low_score_revision_batch_event:{event.get('id') or ''}",
        "source": "chapter_revision_batch_event",
        "task_type": "low_score_revision_batch",
        "task_id": batch_id,
        "novel_id": event.get("novel_id"),
        "event_type": event.get("event_type") or "",
        "severity": event.get("severity") or "info",
        "chapter_number": event.get("chapter_number"),
        "message": _safe_text(event.get("message")),
        "created_at": event.get("created_at") or "",
        "routes": {
            "status": f"/api/chapters/revision-batches/{batch_id}",
            "detail": f"/api/generator/task-snapshots/low_score_revision_batch/{batch_id}",
        },
        "content_included": False,
    }


def _operations_publish_readiness(novel_id: str | None) -> dict[str, Any]:
    if not novel_id:
        return {
            "checked": False,
            "status": "not_selected",
            "passed": None,
            "score": None,
            "issue_counts": {"blocker": 0, "warning": 0, "info": 0},
            "routes": {},
            "content_included": False,
        }
    try:
        from web.api.services.publish_readiness import evaluate_novel_publish_readiness

        readiness = evaluate_novel_publish_readiness(novel_id)
        summary = readiness.get("summary") or {}
        blockers = _safe_int(summary.get("blockers"))
        warnings = _safe_int(summary.get("warnings"))
        infos = _safe_int(summary.get("info"))
        if readiness.get("passed"):
            status = "passed"
        elif blockers:
            status = "blocked"
        elif warnings:
            status = "warning"
        else:
            status = "needs_review"

        issue_codes = []
        for issue in (readiness.get("issues") or [])[:12]:
            if not isinstance(issue, dict):
                continue
            issue_codes.append(
                {
                    "severity": _safe_text(issue.get("severity") or "info")[:60],
                    "code": _safe_text(issue.get("code") or "")[:120],
                }
            )

        return {
            "checked": True,
            "status": status,
            "passed": bool(readiness.get("passed")),
            "score": readiness.get("score"),
            "issue_counts": {
                "blocker": blockers,
                "warning": warnings,
                "info": infos,
            },
            "issue_codes": issue_codes,
            "routes": {
                "readiness": f"/api/novels/{novel_id}/publish-readiness",
            },
            "content_included": False,
        }
    except Exception as exc:
        return {
            "checked": False,
            "status": "unavailable",
            "passed": None,
            "score": None,
            "issue_counts": {"blocker": 0, "warning": 0, "info": 0},
            "error_type": type(exc).__name__,
            "error_message": _safe_text(exc),
            "routes": {
                "readiness": f"/api/novels/{novel_id}/publish-readiness",
            },
            "content_included": False,
        }


def _operations_semantic_health() -> dict[str, Any]:
    try:
        from web.api.services.vector_search import get_vector_diagnostics

        diagnostics = get_vector_diagnostics(check_model=False)
        runtime = diagnostics.get("runtime") or {}
        semantic_ready = diagnostics.get("semantic_search_ready")
        degraded = diagnostics.get("degraded_to_keyword")
        if semantic_ready is True:
            status = "ready"
        elif degraded is True or semantic_ready is False:
            status = "degraded"
        else:
            status = "unknown"
        return {
            "checked": True,
            "status": status,
            "semantic_search_ready": semantic_ready,
            "degraded_to_keyword": degraded,
            "total_vectors": diagnostics.get("total_vectors"),
            "runtime_model_status": runtime.get("model_status"),
            "degrade_reason": _safe_text(diagnostics.get("degrade_reason") or runtime.get("error") or "")[:300],
            "operator_action": _safe_text(
                diagnostics.get("operator_action") or runtime.get("operator_action") or ""
            )[:300],
            "routes": {
                "vector_index_stats": "/api/references/vector-index-stats?check_model=true",
            },
            "content_included": False,
        }
    except Exception as exc:
        return {
            "checked": False,
            "status": "unavailable",
            "semantic_search_ready": None,
            "degraded_to_keyword": None,
            "error_type": type(exc).__name__,
            "error_message": _safe_text(exc),
            "routes": {
                "vector_index_stats": "/api/references/vector-index-stats?check_model=true",
            },
            "content_included": False,
        }


def _operations_narrative_context(novel_id: str | None) -> dict[str, Any]:
    if not novel_id:
        return {
            "checked": False,
            "status": "not_selected",
            "ready": None,
            "decision": "",
            "routes": {},
            "content_included": False,
        }
    try:
        from web.api.services.narrative.prompt_preview import build_prompt_assembly_preview
        from web.api.services.narrative.go_no_go import list_go_no_go_snapshots
        from web.api.services.narrative.shadow_prompt_audit import (
            build_shadow_prompt_audit_trend,
            get_latest_shadow_prompt_audit,
        )

        preview = build_prompt_assembly_preview(novel_id)
        readiness = preview.readiness
        snapshots = list_go_no_go_snapshots(novel_id, limit=1)
        latest_snapshot = snapshots[0] if snapshots else None
        latest_shadow_audit = get_latest_shadow_prompt_audit(novel_id)
        shadow_trend = build_shadow_prompt_audit_trend(novel_id, limit=50)
        status = "ready" if readiness.ready else "blocked"
        if preview.summary.get("status") == "preview_only" and not preview.enabled_for_generation:
            status = "preview_ready"
        return {
            "checked": True,
            "status": status,
            "ready": bool(readiness.ready),
            "decision": readiness.decision,
            "audit_summary": {
                "audit_count": readiness.summary.get("audit_count"),
                "chapter_count": readiness.summary.get("chapter_count"),
                "avg_evidence_coverage": readiness.summary.get("avg_evidence_coverage"),
                "narrative_to_legacy_token_ratio": readiness.summary.get("narrative_to_legacy_token_ratio"),
                "total_warnings": readiness.summary.get("total_warnings"),
            },
            "prompt_preview": {
                "status": preview.summary.get("status"),
                "section_count": preview.summary.get("section_count", 0),
                "estimated_total_tokens": preview.summary.get("estimated_total_tokens", 0),
                "enabled_for_generation": preview.enabled_for_generation,
            },
            "go_no_go": {
                "snapshot_saved": latest_snapshot is not None,
                "latest_snapshot_id": latest_snapshot.id if latest_snapshot else "",
                "latest_decision": latest_snapshot.decision if latest_snapshot else "",
                "latest_ready": latest_snapshot.ready if latest_snapshot else None,
                "latest_created_at": latest_snapshot.created_at if latest_snapshot else "",
                "export_ready": latest_snapshot is not None,
                "content_included": False,
            },
            "shadow_prompt_audit": {
                "audit_saved": latest_shadow_audit is not None,
                "latest_audit_id": latest_shadow_audit.id if latest_shadow_audit else "",
                "latest_decision": latest_shadow_audit.decision if latest_shadow_audit else "",
                "latest_ready": latest_shadow_audit.ready if latest_shadow_audit else None,
                "latest_created_at": latest_shadow_audit.created_at if latest_shadow_audit else "",
                "export_ready": latest_shadow_audit is not None,
                "audit_count": shadow_trend.audit_count,
                "chapter_count": shadow_trend.chapter_count,
                "avg_token_ratio": shadow_trend.summary.get("avg_token_ratio", 0),
                "max_warning_count": shadow_trend.summary.get("max_warning_count", 0),
                "content_included": False,
            },
            "blocker_count": len(readiness.blockers),
            "warning_count": len(readiness.warnings),
            "routes": {
                "readiness": f"/api/novels/{novel_id}/narrative-context-pack-readiness",
                "prompt_preview": f"/api/novels/{novel_id}/narrative-prompt-assembly-preview",
                "trend": f"/api/novels/{novel_id}/narrative-context-shadow/trend",
                "drill": f"/api/novels/{novel_id}/narrative-context-shadow/drill",
                "go_no_go": f"/api/novels/{novel_id}/narrative-go-no-go",
                "go_no_go_export": f"/api/novels/{novel_id}/narrative-go-no-go/export?format=md",
                "shadow_prompt_audit": f"/api/novels/{novel_id}/narrative-shadow-prompt-audit",
                "shadow_prompt_audit_export": f"/api/novels/{novel_id}/narrative-shadow-prompt-audit/export?format=md",
            },
            "content_included": False,
        }
    except Exception as exc:
        return {
            "checked": False,
            "status": "unavailable",
            "ready": None,
            "decision": "",
            "error_type": type(exc).__name__,
            "error_message": _safe_text(exc),
            "routes": {
                "readiness": f"/api/novels/{novel_id}/narrative-context-pack-readiness",
            },
            "content_included": False,
        }


def _operations_manual_actions(
    task_monitor: dict[str, Any],
    publish_readiness: dict[str, Any],
    semantic_health: dict[str, Any],
    narrative_context: dict[str, Any],
) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    task_summary = task_monitor.get("summary") or {}
    task_health = task_monitor.get("health") or {}
    if task_health.get("level") in {"error", "warning"}:
        actions.append(
            {
                "code": "inspect_background_tasks",
                "severity": "error" if task_health.get("level") == "error" else "warning",
                "reason": _safe_text(task_health.get("message") or task_health.get("label") or ""),
                "counts": {
                    "failed_tasks": _safe_int(task_summary.get("failed_tasks")),
                    "stale_tasks": _safe_int(task_summary.get("stale_tasks")),
                    "recoverable_tasks": _safe_int(task_summary.get("recoverable_tasks")),
                    "error_events": _safe_int(task_summary.get("error_events")),
                    "warning_events": _safe_int(task_summary.get("warning_events")),
                },
                "route": "/api/generator/task-monitor",
            }
        )

    if publish_readiness.get("status") in {"blocked", "warning", "needs_review", "unavailable"}:
        actions.append(
            {
                "code": "review_publish_readiness",
                "severity": "error" if publish_readiness.get("status") == "blocked" else "warning",
                "reason": publish_readiness.get("status") or "",
                "score": publish_readiness.get("score"),
                "issue_counts": publish_readiness.get("issue_counts") or {},
                "route": (publish_readiness.get("routes") or {}).get("readiness") or "",
            }
        )

    if semantic_health.get("semantic_search_ready") is False or semantic_health.get("status") in {
        "degraded",
        "unavailable",
    }:
        actions.append(
            {
                "code": "repair_semantic_retrieval_dependencies",
                "severity": "warning",
                "reason": (
                    semantic_health.get("degrade_reason")
                    or semantic_health.get("error_message")
                    or semantic_health.get("status")
                    or ""
                ),
                "route": (semantic_health.get("routes") or {}).get("vector_index_stats") or "",
            }
        )

    if narrative_context.get("status") in {"blocked", "unavailable"}:
        actions.append(
            {
                "code": "review_narrative_context_readiness",
                "severity": "warning",
                "reason": narrative_context.get("decision") or narrative_context.get("status") or "",
                "counts": {
                    "blockers": _safe_int(narrative_context.get("blocker_count")),
                    "warnings": _safe_int(narrative_context.get("warning_count")),
                },
                "route": (narrative_context.get("routes") or {}).get("readiness") or "",
            }
        )

    return actions[:8]


def _operations_health(
    task_monitor: dict[str, Any],
    publish_readiness: dict[str, Any],
    semantic_health: dict[str, Any],
    narrative_context: dict[str, Any],
    manual_actions: list[dict[str, Any]],
) -> dict[str, str]:
    if any(action.get("severity") == "error" for action in manual_actions):
        return {
            "level": "error",
            "label": "需要处理",
            "message": "后台任务或发布门槛存在阻断项",
        }
    if manual_actions:
        return {
            "level": "warning",
            "label": "需要关注",
            "message": "存在发布、语义检索或人工动作提醒",
        }
    if (task_monitor.get("health") or {}).get("level") == "active":
        return {
            "level": "active",
            "label": "运行中",
            "message": "后台任务正在运行，暂无阻断项",
        }
    if (
        publish_readiness.get("status") == "passed"
        and semantic_health.get("status") == "ready"
        and narrative_context.get("status") in {"preview_ready", "ready", "not_selected"}
    ):
        return {
            "level": "ok",
            "label": "稳定",
            "message": "任务、发布门槛和语义检索均未发现阻断项",
        }
    return {
        "level": "ok",
        "label": "可继续",
        "message": "当前没有必须处理的阻断项",
    }


def _revision_batch_status_message(batch: dict[str, Any]) -> str:
    status = str(batch.get("status") or "unknown")
    total = _safe_int(batch.get("total_items"))
    completed = _safe_int(batch.get("completed_count"))
    failed = _safe_int(batch.get("failed_count"))
    skipped = _safe_int(batch.get("skipped_count"))
    return (
        f"Revision batch {status}: total {total}, "
        f"completed {completed}, failed {failed}, skipped {skipped}"
    )


def _revision_item_event_message(item: dict[str, Any]) -> str:
    status = str(item.get("execution_status") or "unknown")
    chapter_number = _safe_int(item.get("chapter_number"))
    title = _safe_text(item.get("title"))
    error = _safe_text(item.get("error"))
    prefix = f"Chapter {chapter_number}" if chapter_number else "Chapter"
    if title:
        prefix = f"{prefix} {title}"
    if error:
        return f"{prefix} revision {status}: {error}"
    return f"{prefix} revision {status}"


def _revision_batch_status_severity(status: str) -> str:
    if status in {"failed", "completed_with_issues"}:
        return "warning"
    if status == "cancelled":
        return "warning"
    return "info"


def _revision_item_status_severity(status: str) -> str:
    if status == "failed":
        return "error"
    if status == "skipped":
        return "warning"
    return "info"


def _normalize_task_type(task_type: str) -> str:
    normalized = (task_type or "").strip().lower().replace("-", "_")
    aliases = {
        "batch": "batch_generation",
        "generation_batch": "batch_generation",
        "batch_generation_task": "batch_generation",
        "revision_batch": "low_score_revision_batch",
        "chapter_revision_batch": "low_score_revision_batch",
        "low_score_revision": "low_score_revision_batch",
    }
    return aliases.get(normalized, normalized)


def _normalize_event_filters(
    *,
    task_type: str | None,
    severity: str | None,
    event_type: str | None,
    time_range: str | None = None,
) -> dict[str, str]:
    normalized_task_type = _normalize_task_type(task_type or "") if task_type else ""
    if normalized_task_type and normalized_task_type not in {
        "generation",
        "batch_generation",
        "low_score_revision_batch",
    }:
        raise ValueError("unsupported task event task_type")

    normalized_severity = (severity or "").strip().lower()
    if normalized_severity and normalized_severity not in {"info", "warning", "error"}:
        raise ValueError("unsupported task event severity")

    normalized_event_type = (event_type or "").strip().lower().replace("-", "_")
    normalized_time_range = _normalize_time_range(time_range)
    return {
        "task_type": normalized_task_type,
        "severity": normalized_severity,
        "event_type": normalized_event_type,
        "time_range": normalized_time_range,
    }


def _normalize_time_range(value: str | None) -> str:
    normalized = (value or "all").strip().lower().replace("_", "-")
    aliases = {
        "": "all",
        "all": "all",
        "1h": "1h",
        "hour": "1h",
        "last-hour": "1h",
        "24h": "24h",
        "day": "24h",
        "last-day": "24h",
    }
    if normalized not in aliases:
        raise ValueError("unsupported task event time_range")
    return aliases[normalized]


def _event_filter_allows_task_type(filters: dict[str, str], task_type: str) -> bool:
    return not filters.get("task_type") or filters.get("task_type") == task_type


def _filter_timeline_events(events: list[dict[str, Any]], filters: dict[str, str]) -> list[dict[str, Any]]:
    filtered = events
    if filters.get("task_type"):
        filtered = [event for event in filtered if str(event.get("task_type") or "") == filters["task_type"]]
    if filters.get("severity"):
        filtered = [event for event in filtered if str(event.get("severity") or "info").lower() == filters["severity"]]
    if filters.get("event_type"):
        filtered = [
            event
            for event in filtered
            if str(event.get("event_type") or "").strip().lower().replace("-", "_") == filters["event_type"]
        ]
    if filters.get("time_range") and filters["time_range"] != "all":
        cutoff = _event_time_range_cutoff(filters["time_range"])
        filtered = [event for event in filtered if _event_sort_key(event) >= cutoff]
    return filtered


def _event_time_range_cutoff(time_range: str) -> datetime:
    now = datetime.now(timezone.utc)
    if time_range == "1h":
        return now - timedelta(hours=1)
    if time_range == "24h":
        return now - timedelta(hours=24)
    return datetime.min.replace(tzinfo=timezone.utc)


def _safe_generation_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    safe_events = []
    for event in events[:50]:
        safe_events.append(
            {
                "id": event.get("id") or "",
                "event_type": event.get("event_type") or "",
                "severity": event.get("severity") or "info",
                "chapter_number": event.get("chapter_number"),
                "message": _safe_text(event.get("message")),
                "created_at": event.get("created_at") or "",
            }
        )
    return safe_events


def _event_timeline_summary(events: list[dict[str, Any]], *, total_count: int | None = None) -> dict[str, Any]:
    severities: dict[str, int] = {}
    task_types: dict[str, int] = {}
    for event in events:
        severity = str(event.get("severity") or "info")
        task_type = str(event.get("task_type") or "unknown")
        severities[severity] = severities.get(severity, 0) + 1
        task_types[task_type] = task_types.get(task_type, 0) + 1
    return {
        "event_count": len(events),
        "total_event_count": len(events) if total_count is None else total_count,
        "generation_event_count": task_types.get("generation", 0),
        "batch_generation_event_count": task_types.get("batch_generation", 0),
        "revision_batch_event_count": task_types.get("low_score_revision_batch", 0),
        "error_count": severities.get("error", 0),
        "warning_count": severities.get("warning", 0),
        "content_included": False,
    }


def _monitoring_summary(snapshots: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    active_statuses = {"pending", "running", "paused", "cancel_requested"}
    terminal_statuses = GENERATION_TERMINAL_STATUSES | REVISION_BATCH_TERMINAL_STATUSES
    error_events = [event for event in events if str(event.get("severity") or "info") == "error"]
    warning_events = [event for event in events if str(event.get("severity") or "info") == "warning"]
    next_action_items = [
        item.get("next_action_summary") or {}
        for item in snapshots
        if isinstance(item.get("next_action_summary"), dict)
    ]
    return {
        "total_tasks": len(snapshots),
        "active_tasks": sum(1 for item in snapshots if str(item.get("status") or "") in active_statuses),
        "terminal_tasks": sum(1 for item in snapshots if str(item.get("status") or "") in terminal_statuses),
        "generation_tasks": sum(1 for item in snapshots if item.get("task_type") == "generation"),
        "batch_generation_tasks": sum(1 for item in snapshots if item.get("task_type") == "batch_generation"),
        "revision_batch_tasks": sum(1 for item in snapshots if item.get("task_type") == "low_score_revision_batch"),
        "failed_tasks": sum(1 for item in snapshots if _snapshot_has_failure(item)),
        "stale_tasks": sum(1 for item in snapshots if _snapshot_is_stale(item)),
        "recoverable_tasks": sum(1 for item in snapshots if _snapshot_is_recoverable(item)),
        "leased_tasks": sum(1 for item in snapshots if ((item.get("lease") or {}).get("leased"))),
        "actionable_tasks": sum(1 for item in snapshots if _snapshot_is_actionable(item)),
        "operator_action_tasks": sum(
            1 for item in next_action_items if item.get("requires_operator_action")
        ),
        "next_batch_ready_tasks": sum(
            1 for item in next_action_items if item.get("action") == "continue_expand"
        ),
        "phase_review_tasks": sum(
            1 for item in next_action_items if item.get("action") == "phase_review"
        ),
        "error_events": len(error_events),
        "warning_events": len(warning_events),
        "recent_event_count": len(events),
        "content_included": False,
    }


def _monitoring_health(summary: dict[str, Any]) -> dict[str, str]:
    if summary["failed_tasks"] > 0 or summary["error_events"] > 0:
        return {
            "level": "error",
            "label": "需要处理",
            "message": f"{summary['failed_tasks']} 个任务异常，{summary['error_events']} 条错误事件",
        }
    if summary["stale_tasks"] > 0 or summary["recoverable_tasks"] > 0 or summary["warning_events"] > 0:
        return {
            "level": "warning",
            "label": "需要关注",
            "message": f"{summary['stale_tasks']} 个任务心跳异常，{summary['warning_events']} 条警告事件",
        }
    if summary["active_tasks"] > 0:
        return {
            "level": "active",
            "label": "运行中",
            "message": f"{summary['active_tasks']} 个后台任务正在运行",
        }
    return {
        "level": "ok",
        "label": "稳定",
        "message": "暂无需要处理的后台任务",
    }


def _monitor_attention_items(snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items = []
    for snapshot in snapshots:
        reasons = _monitor_attention_reasons(snapshot)
        if not reasons:
            continue
        next_action = snapshot.get("next_action_summary") or {}
        severity = (
            "error"
            if _snapshot_has_failure(snapshot)
            else _safe_attention_severity(next_action.get("severity"))
        )
        task_id = str(snapshot.get("task_id") or "")
        items.append(
            {
                "id": f"monitor:{snapshot.get('task_type') or 'task'}:{task_id}",
                "task_id": task_id,
                "task_type": snapshot.get("task_type") or "",
                "status": snapshot.get("status") or "",
                "severity": severity,
                "reasons": reasons,
                "message": _safe_text(snapshot.get("error_message") or snapshot.get("recovery_hint") or "; ".join(reasons)),
                "next_action_summary": next_action,
                "updated_at": (snapshot.get("timestamps") or {}).get("updated_at") or "",
                "routes": {
                    "detail": (snapshot.get("routes") or {}).get("status") or "",
                    "resume": (snapshot.get("routes") or {}).get("resume") or "",
                    "retry": (snapshot.get("routes") or {}).get("retry") or "",
                },
                "content_included": False,
            }
        )
    items.sort(key=lambda item: (item["severity"] == "error", _parse_timestamp(item["updated_at"]) or datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    return items


def _monitor_attention_reasons(snapshot: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    status = str(snapshot.get("status") or "")
    summary = snapshot.get("summary") or {}
    controls = snapshot.get("controls") or {}
    next_action = snapshot.get("next_action_summary") or {}
    if _snapshot_has_failure(snapshot):
        reasons.append("失败待处理")
    if summary.get("is_stale") or summary.get("recoverable"):
        reasons.append("心跳超时")
    if summary.get("is_resumable") or summary.get("recoverable") or controls.get("can_resume"):
        reasons.append("可恢复")
    if controls.get("can_retry"):
        reasons.append("可重试")
    if status == "cancel_requested":
        reasons.append("取消中")
    if next_action.get("requires_operator_action") or next_action.get("start_next_batch_allowed"):
        label = _safe_text(next_action.get("label"))
        if label and label not in reasons:
            reasons.append(label)
    return reasons


def _safe_attention_severity(value: Any) -> str:
    severity = str(value or "warning")
    if severity in {"error", "warning", "success", "active", "info"}:
        return severity
    return "warning"


def _monitor_problem_event(event: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": event.get("id") or "",
        "task_id": event.get("task_id") or "",
        "task_type": event.get("task_type") or "",
        "event_type": event.get("event_type") or "",
        "severity": event.get("severity") or "info",
        "chapter_number": event.get("chapter_number"),
        "message": _safe_text(event.get("message")),
        "fuse_summary": event.get("fuse_summary") or None,
        "repair_summary": event.get("repair_summary") or None,
        "created_at": event.get("created_at") or "",
        "routes": event.get("routes") or {},
        "content_included": False,
    }


def _snapshot_has_failure(snapshot: dict[str, Any]) -> bool:
    summary = snapshot.get("summary") or {}
    status = str(snapshot.get("status") or "")
    return (
        status in {"failed", "completed_with_issues"}
        or _safe_int(summary.get("failed_chapters")) > 0
        or _safe_int(summary.get("failed_count")) > 0
        or _safe_int(summary.get("failed_items")) > 0
        or bool(summary.get("fuse_tripped"))
        or bool(snapshot.get("error_message"))
    )


def _snapshot_is_stale(snapshot: dict[str, Any]) -> bool:
    summary = snapshot.get("summary") or {}
    return bool(summary.get("is_stale") or summary.get("recoverable"))


def _snapshot_is_recoverable(snapshot: dict[str, Any]) -> bool:
    summary = snapshot.get("summary") or {}
    controls = snapshot.get("controls") or {}
    return bool(summary.get("is_resumable") or summary.get("recoverable") or controls.get("can_resume"))


def _snapshot_is_actionable(snapshot: dict[str, Any]) -> bool:
    controls = snapshot.get("controls") or {}
    return any(bool(controls.get(flag)) for flag in ("can_cancel", "can_resume", "can_retry"))


def _safe_generation_batch_item(item: dict[str, Any]) -> dict[str, Any]:
    config = item.get("config") if isinstance(item.get("config"), dict) else {}
    return {
        "item_id": item.get("item_id") or "",
        "novel_id": item.get("novel_id") or "",
        "task_id": item.get("task_id") or "",
        "status": item.get("status") or "",
        "order_index": _safe_int(item.get("order_index")),
        "total_chapters": _safe_int(config.get("total_chapters")),
        "runtime_integrity_check_interval": _positive_int(
            config.get("runtime_integrity_check_interval"),
            1,
        ),
        "completed_chapter_count": _safe_int(item.get("completed_chapter_count")),
        "failed_chapter_count": _safe_int(item.get("failed_chapter_count")),
        "export_status": _safe_text(item.get("export_status")),
        "error_summary": _safe_text(item.get("error_summary")),
        "content_included": False,
    }


def _latest_batch_fuse_summary(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    for event in events:
        summary = _batch_fuse_summary(event)
        if summary:
            return summary
    return None


def _batch_fuse_summary(event: dict[str, Any]) -> dict[str, Any] | None:
    event_type = str(event.get("event_type") or "")
    if event_type not in {"item_integrity_fuse_tripped", "batch_integrity_fuse_tripped"}:
        return None
    payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    trigger_chapter = _safe_int(payload.get("trigger_chapter_number")) or None
    issues = payload.get("issues") if isinstance(payload.get("issues"), list) else []
    issue_codes = []
    for issue in issues[:5]:
        if isinstance(issue, dict):
            code = _safe_text(issue.get("code"))
            if code:
                issue_codes.append(code)
    return {
        "reason": _safe_text(payload.get("reason") or event.get("message") or "稿件结构熔断"),
        "trigger_chapter_number": trigger_chapter,
        "completed_chapter_count": _safe_int(payload.get("completed_chapter_count")),
        "runtime_integrity_check_interval": _positive_int(
            payload.get("runtime_integrity_check_interval"),
            1,
        ),
        "cancelled_pending_items": _safe_int(payload.get("cancelled_pending_items")),
        "blocker_count": _safe_int(payload.get("blocker_count")),
        "issue_codes": issue_codes,
        "repair_plan_target": _safe_api_target(payload.get("repair_plan_target")),
        "content_included": False,
    }


def _batch_repair_summary(event: dict[str, Any]) -> dict[str, Any] | None:
    event_type = str(event.get("event_type") or "")
    payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    target = _safe_api_target(payload.get("repair_plan_target"))
    novel_id = _safe_text(event.get("novel_id"))
    blocker_count = _safe_int(payload.get("blocker_count"))
    issue_codes: list[str] = []

    if event_type == "batch_retry_blocked":
        blocked_novels = payload.get("blocked_novels")
        if isinstance(blocked_novels, list) and blocked_novels:
            first = blocked_novels[0] if isinstance(blocked_novels[0], dict) else {}
            target = _safe_api_target(first.get("repair_plan_target")) or target
            novel_id = _safe_text(first.get("novel_id")) or novel_id
            blocker_count = _safe_int(first.get("blocker_count")) or blocker_count
            issues = first.get("issues") if isinstance(first.get("issues"), list) else []
            for issue in issues[:5]:
                if isinstance(issue, dict):
                    code = _safe_text(issue.get("code"))
                    if code:
                        issue_codes.append(code)
        if not target:
            return None
        return {
            "reason": _safe_text(payload.get("reason") or event.get("message") or "重试前仍有阻断项"),
            "novel_id": novel_id,
            "repair_plan_target": target,
            "blocker_count": blocker_count,
            "issue_codes": issue_codes,
            "content_included": False,
        }

    if event_type in {"item_integrity_fuse_tripped", "batch_integrity_fuse_tripped"} and target:
        issues = payload.get("issues") if isinstance(payload.get("issues"), list) else []
        for issue in issues[:5]:
            if isinstance(issue, dict):
                code = _safe_text(issue.get("code"))
                if code:
                    issue_codes.append(code)
        return {
            "reason": _safe_text(payload.get("reason") or event.get("message") or "稿件结构熔断"),
            "novel_id": novel_id,
            "repair_plan_target": target,
            "blocker_count": blocker_count,
            "issue_codes": issue_codes,
            "content_included": False,
        }

    return None


def _safe_api_target(value: Any) -> str:
    target = _safe_text(value)
    if not target:
        return ""
    if not target.startswith("/api/"):
        return ""
    if any(token in target.lower() for token in ("api_key", "token=", "authorization", "bearer")):
        return ""
    return target


def _batch_primary_novel_id(items: list[dict[str, Any]]) -> str | None:
    novel_ids = [str(item.get("novel_id") or "") for item in items if item.get("novel_id")]
    if not novel_ids:
        return None
    unique_ids = sorted(set(novel_ids))
    return unique_ids[0] if len(unique_ids) == 1 else None


def _safe_revision_batch_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": _safe_int(item.get("chapter_number")),
        "title": _safe_text(item.get("title")),
        "status_before": item.get("status_before") or "",
        "execution_status": item.get("execution_status") or "",
        "revision_id": item.get("revision_id") or "",
        "saved": bool(item.get("saved")),
        "snapshot_created": bool(item.get("snapshot_created")),
        "rollback_available": bool(item.get("rollback_available")),
        "passed_after_apply": bool(item.get("passed_after_apply")),
        "overall_score_before": item.get("overall_score_before"),
        "overall_score_after": item.get("overall_score_after"),
        "overall_rating_after": item.get("overall_rating_after") or "",
        "error": _safe_text(item.get("error")),
        "retryable": bool(item.get("retryable")),
        "content_included": False,
        "draft_content_included": False,
        "check_result_included": False,
    }


def _detail_safeguards() -> dict[str, bool]:
    return {
        "metadata_only": True,
        "manuscript_content_returned": False,
        "draft_content_returned": False,
        "raw_self_check_returned": False,
        "event_payload_returned": False,
        "config_returned": False,
        "secret_values_redacted": True,
    }


def _snapshot_summary(snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    active_statuses = {"pending", "running", "paused", "cancel_requested"}
    actionable = [
        item
        for item in snapshots
        if any(item["controls"].get(flag) for flag in ("can_cancel", "can_resume", "can_retry"))
    ]
    next_action_items = [
        item.get("next_action_summary") or {}
        for item in snapshots
        if isinstance(item.get("next_action_summary"), dict)
    ]
    return {
        "total": len(snapshots),
        "generation_count": sum(1 for item in snapshots if item["task_type"] == "generation"),
        "batch_generation_count": sum(1 for item in snapshots if item["task_type"] == "batch_generation"),
        "revision_batch_count": sum(
            1 for item in snapshots if item["task_type"] == "low_score_revision_batch"
        ),
        "active_count": sum(1 for item in snapshots if item["status"] in active_statuses),
        "terminal_count": sum(1 for item in snapshots if item["is_terminal"]),
        "actionable_count": len(actionable),
        "next_action_count": sum(1 for item in next_action_items if item.get("action")),
        "operator_action_count": sum(
            1 for item in next_action_items if item.get("requires_operator_action")
        ),
        "next_batch_ready_count": sum(
            1 for item in next_action_items if item.get("action") == "continue_expand"
        ),
        "phase_review_count": sum(
            1 for item in next_action_items if item.get("action") == "phase_review"
        ),
        "content_included": False,
    }


def _snapshot_sort_key(snapshot: dict[str, Any]) -> datetime:
    timestamps = snapshot.get("timestamps") or {}
    for key in ("updated_at", "last_update_at", "started_at", "created_at"):
        parsed = _parse_timestamp(timestamps.get(key))
        if parsed:
            return parsed
    return datetime.min.replace(tzinfo=timezone.utc)


def _event_sort_key(event: dict[str, Any]) -> datetime:
    return _parse_timestamp(event.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc)


def _revision_batch_recoverable(batch: dict[str, Any]) -> bool:
    status = str(batch.get("status") or "")
    if status not in {"pending", "running"}:
        return False
    if _lease_is_active(batch.get("lease_expires_at")):
        return False
    updated_at = _parse_timestamp(batch.get("updated_at") or batch.get("created_at"))
    if not updated_at:
        return False
    elapsed = datetime.now(timezone.utc) - updated_at
    return elapsed.total_seconds() >= REVISION_BATCH_STALE_AFTER_SECONDS


def _lease_is_active(value: Any) -> bool:
    expires_at = _parse_timestamp(value)
    return bool(expires_at and expires_at > datetime.now(timezone.utc))


def _parse_timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _batch_progress_percent(status: str, processed_count: int, total_items: int) -> float:
    if total_items <= 0:
        return 100.0 if status in REVISION_BATCH_TERMINAL_STATUSES else 0.0
    return round(min(max(processed_count / total_items * 100, 0.0), 100.0), 1)


def _safe_batch_progress_percent(status: str, processed_count: int, total_items: int) -> float:
    if total_items <= 0:
        return 100.0 if status in BATCH_TERMINAL_STATUSES else 0.0
    return round(min(max(processed_count / total_items * 100, 0.0), 100.0), 1)


def _safe_text(value: Any) -> str:
    if not value:
        return ""
    return redact_sensitive_text(str(value))[:500]


def _safe_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _positive_int(value: Any, default: int) -> int:
    parsed = _safe_int(value)
    return parsed if parsed > 0 else int(default)


def _safe_float(value: Any) -> float:
    try:
        return round(float(value or 0.0), 1)
    except (TypeError, ValueError):
        return 0.0


def _safe_int_list(value: Any) -> list[int]:
    if not isinstance(value, list):
        return []
    items: list[int] = []
    for item in value:
        try:
            number = int(item)
        except (TypeError, ValueError):
            continue
        if number > 0:
            items.append(number)
    return sorted(set(items))
