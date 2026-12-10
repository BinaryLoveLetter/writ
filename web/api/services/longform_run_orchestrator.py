"""千万字长跑总控器。

职责边界：
- 只保存 run 状态、决策事件和批次元数据。
- 复用 readiness、repair executor、GenerationBatchStore。
- 默认不启动 LLM 生成；创建批次和启动批次必须显式确认。
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from web.api.services.generation_batch_store import (
    BATCH_TERMINAL_STATUSES,
    GenerationBatchStore,
)
from web.api.services.generation_readiness import build_generation_readiness
from web.api.services.generation_task_store import (
    _json_dumps,
    _json_loads,
    _utc_now,
    redact_sensitive_text,
    sanitize_runtime_metadata,
)
from web.api.services.longform_repair_executor import (
    build_longform_repair_execution_queue,
    execute_longform_repair_queue,
)


RUN_STATUSES = {
    "pending",
    "blocked",
    "waiting_confirmation",
    "waiting_batch_start",
    "running",
    "completed",
    "failed",
}
RUN_TERMINAL_STATUSES = {"completed", "failed"}
LOCAL_GO_STATUSES = {"ready", "review"}
SWEEP_CANDIDATE_STATUSES = RUN_STATUSES - RUN_TERMINAL_STATUSES


def ensure_schema() -> None:
    """初始化长跑总控器表。"""

    import web.database as db

    db.DB_DIR.mkdir(parents=True, exist_ok=True)
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS longform_runs (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            phase TEXT NOT NULL DEFAULT 'created',
            target_chapters INTEGER,
            chapter_length INTEGER,
            long_serial_mode INTEGER DEFAULT 1,
            policy_json TEXT DEFAULT '{}',
            latest_batch_id TEXT DEFAULT '',
            latest_repair_required INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT DEFAULT '',
            error_summary TEXT DEFAULT '',
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )"""
    )
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS longform_run_events (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            novel_id TEXT NOT NULL,
            phase TEXT NOT NULL,
            event_type TEXT NOT NULL,
            severity TEXT DEFAULT 'info',
            message TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (run_id) REFERENCES longform_runs(id) ON DELETE CASCADE
        )"""
    )
    db.execute_query("CREATE INDEX IF NOT EXISTS idx_longform_runs_novel ON longform_runs(novel_id)")
    db.execute_query("CREATE INDEX IF NOT EXISTS idx_longform_runs_status ON longform_runs(status)")
    db.execute_query("CREATE INDEX IF NOT EXISTS idx_longform_run_events_run ON longform_run_events(run_id, created_at)")


def create_longform_run(
    novel_id: str,
    *,
    target_chapters: int | None = None,
    chapter_length: int | None = None,
    long_serial_mode: bool = True,
    smoke_chapters: int = 3,
    stable_batch_chapters: int = 30,
    confirm_start_generation: bool = False,
    confirm_llm_repairs: bool = False,
    auto_start_batch: bool = False,
    max_llm_calls: int = 10,
) -> dict[str, Any]:
    """创建一个受控长跑 run，不自动调用 LLM。"""

    ensure_schema()
    novel = _get_novel(novel_id)
    if not novel:
        raise LookupError("novel not found")

    safe_target = _positive_int(target_chapters, _positive_int(novel.get("target_chapters"), 1))
    safe_length = _positive_int(chapter_length, _positive_int(novel.get("chapter_length"), 3000))
    run_id = str(uuid4())
    now = _utc_now()
    policy = {
        "smoke_chapters": _bounded(smoke_chapters, default=3, maximum=30),
        "stable_batch_chapters": _bounded(stable_batch_chapters, default=30, maximum=30),
        "max_llm_calls": _bounded(max_llm_calls, default=10, maximum=100),
        "confirm_start_generation": bool(confirm_start_generation),
        "confirm_llm_repairs": bool(confirm_llm_repairs),
        "auto_start_batch": bool(auto_start_batch),
        "requires_explicit_generation_confirmation": True,
        "requires_explicit_llm_repair_confirmation": True,
        "metadata_only": True,
    }

    import web.database as db

    db.execute_query(
        """INSERT INTO longform_runs
           (id, novel_id, status, phase, target_chapters, chapter_length,
            long_serial_mode, policy_json, latest_batch_id, latest_repair_required,
            created_at, updated_at, completed_at, error_summary)
           VALUES (?, ?, 'pending', 'created', ?, ?, ?, ?, '', 0, ?, ?, '', '')""",
        (
            run_id,
            novel_id,
            safe_target,
            safe_length,
            1 if long_serial_mode else 0,
            _json_dumps(policy),
            now,
            now,
        ),
    )
    _record_event(
        run_id,
        novel_id,
        "created",
        "run_created",
        message="长跑总控 run 已创建，等待本地 gate 推进。",
        payload={
            "target_chapters": safe_target,
            "chapter_length": safe_length,
            "long_serial_mode": bool(long_serial_mode),
            "llm_calls": False,
            "metadata_only": True,
        },
    )
    return get_longform_run(run_id) or {}


def get_longform_run(run_id: str) -> dict[str, Any] | None:
    ensure_schema()
    import web.database as db

    return _run_row_to_record(
        db.fetch_one("SELECT * FROM longform_runs WHERE id = ?", (run_id,))
    )


def list_longform_runs(novel_id: str, *, limit: int = 20) -> list[dict[str, Any]]:
    ensure_schema()
    if not _get_novel(novel_id):
        raise LookupError("novel not found")
    safe_limit = _bounded(limit, default=20, maximum=100)

    import web.database as db

    rows = db.fetch_all(
        """SELECT * FROM longform_runs
           WHERE novel_id = ?
           ORDER BY updated_at DESC, created_at DESC
           LIMIT ?""",
        (novel_id, safe_limit),
    )
    return [_run_row_to_record(row) for row in rows if row]


def reconcile_longform_run(run_id: str) -> dict[str, Any]:
    """安全巡检单个长跑 run。

    只观察 readiness 和最新批次终态，必要时更新 run 状态。
    不执行修复、不创建批次、不启动 LLM。
    """

    run = get_longform_run(run_id)
    if not run:
        raise LookupError("longform run not found")
    if run["status"] in RUN_TERMINAL_STATUSES:
        return _reconcile_result(
            run,
            status="skipped",
            reason="run_terminal",
            changed=False,
        )

    active_batch = _active_or_pending_latest_batch(run)
    if active_batch:
        before = dict(run)
        _sync_run_from_batch(run_id, active_batch)
        updated = get_longform_run(run_id) or run
        changed = _run_state_changed(before, updated)
        if changed:
            _record_event(
                run_id,
                run["novel_id"],
                updated["phase"],
                "active_batch_observed",
                message="巡检发现最新批次仍未结束，已同步 run 状态。",
                payload={
                    "batch_id": active_batch.get("batch_id") or "",
                    "batch_status": active_batch.get("status") or "",
                    "llm_calls": False,
                    "metadata_only": True,
                },
            )
        return _reconcile_result(
            updated,
            status="observed",
            reason="active_batch",
            changed=changed,
            latest_batch=active_batch,
        )

    readiness = build_generation_readiness(
        run["novel_id"],
        target_chapters=run["target_chapters"],
        chapter_length=run["chapter_length"],
        long_serial_mode=run["long_serial_mode"],
    )
    terminal_batch = _terminal_latest_batch(run)
    if terminal_batch:
        return _reconcile_terminal_batch(run, terminal_batch, readiness)

    if _readiness_allows_generation(readiness):
        return _reconcile_to_state(
            run,
            status="waiting_confirmation",
            phase="ready_to_start_batch",
            event_type="generation_confirmation_required",
            message="巡检确认本地 gate 可开跑，等待显式确认创建生成批次。",
            reason="ready_to_start_batch",
            latest_repair_required=False,
            payload={"readiness": _readiness_gate_summary(readiness)},
        )
    return _reconcile_to_state(
        run,
        status="blocked",
        phase="repair_required",
        event_type="repair_required",
        message="巡检发现本地 gate 未通过，需先处理长篇修复队列。",
        reason="repair_required",
        latest_repair_required=True,
        payload={"readiness": _readiness_gate_summary(readiness)},
    )


def sweep_longform_runs(*, limit: int = 20) -> dict[str, Any]:
    """批量巡检未结束的长跑 run，不调用 LLM，不创建批次。"""

    ensure_schema()
    safe_limit = _bounded(limit, default=20, maximum=100)
    placeholders = ",".join("?" for _ in sorted(SWEEP_CANDIDATE_STATUSES))

    import web.database as db

    rows = db.fetch_all(
        f"""SELECT * FROM longform_runs
            WHERE status IN ({placeholders})
            ORDER BY updated_at ASC, created_at ASC
            LIMIT ?""",
        (*tuple(sorted(SWEEP_CANDIDATE_STATUSES)), safe_limit),
    )
    results: list[dict[str, Any]] = []
    for row in rows:
        run_id = row.get("id") or ""
        if not run_id:
            continue
        try:
            results.append(reconcile_longform_run(run_id))
        except Exception as exc:
            results.append(
                {
                    "run_id": run_id,
                    "novel_id": row.get("novel_id") or "",
                    "status": "failed",
                    "reason": _safe_error_text(exc),
                    "changed": False,
                    "llm_calls": False,
                    "content_included": False,
                }
            )
    return {
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "scanned_count": len(results),
        "changed_count": sum(1 for item in results if item.get("changed")),
        "blocked_count": sum(1 for item in results if (item.get("run") or {}).get("status") == "blocked"),
        "completed_count": sum(1 for item in results if (item.get("run") or {}).get("status") == "completed"),
        "results": results,
    }


def build_longform_run_status(run_id: str, *, event_limit: int = 20) -> dict[str, Any]:
    """返回一个 run 的当前控制面快照，不返回正文。"""

    run = get_longform_run(run_id)
    if not run:
        raise LookupError("longform run not found")
    readiness = build_generation_readiness(
        run["novel_id"],
        target_chapters=run["target_chapters"],
        chapter_length=run["chapter_length"],
        long_serial_mode=run["long_serial_mode"],
    )
    latest_batch = _latest_batch_snapshot(run)
    return {
        "run": run,
        "readiness": readiness,
        "latest_batch": latest_batch,
        "events": list_longform_run_events(run_id, limit=event_limit),
        "next_action": _next_action(run, readiness, latest_batch),
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
    }


async def advance_longform_run(
    run_id: str,
    *,
    confirm_start_generation: bool = False,
    confirm_llm_repairs: bool = False,
    auto_start_batch: bool = False,
    max_llm_calls: int | None = None,
    start_batch_runner: Callable[[str], Awaitable[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """推进一个长跑 run 的下一步。

    本函数会先跑本地 gate；需要修复时只在显式确认后调用 LLM 修复动作；
    需要生成时只在显式确认后创建批次，启动批次还需要 auto_start_batch。
    """

    run = get_longform_run(run_id)
    if not run:
        raise LookupError("longform run not found")
    if run["status"] in RUN_TERMINAL_STATUSES:
        raise ValueError(f"长跑 run 已结束: {run['status']}")

    policy = dict(run.get("policy") or {})
    effective_confirm_generation = bool(confirm_start_generation or policy.get("confirm_start_generation"))
    effective_confirm_repairs = bool(confirm_llm_repairs or policy.get("confirm_llm_repairs"))
    effective_auto_start = bool(auto_start_batch or policy.get("auto_start_batch"))
    effective_max_llm_calls = _bounded(
        max_llm_calls if max_llm_calls is not None else policy.get("max_llm_calls"),
        default=10,
        maximum=100,
    )

    active_batch = _active_or_pending_latest_batch(run)
    if active_batch:
        _sync_run_from_batch(run_id, active_batch)
        _record_event(
            run_id,
            run["novel_id"],
            "batch_observed",
            "batch_already_exists",
            message="已有未结束批次，本轮不重复创建。",
            payload={
                "batch_id": active_batch.get("batch_id") or "",
                "batch_status": active_batch.get("status") or "",
                "llm_calls": False,
                "metadata_only": True,
            },
        )
        return {
            **build_longform_run_status(run_id),
            "advance_result": {
                "status": "batch_already_exists",
                "batch_id": active_batch.get("batch_id") or "",
                "llm_calls": False,
                "content_included": False,
            },
        }

    readiness = build_generation_readiness(
        run["novel_id"],
        target_chapters=run["target_chapters"],
        chapter_length=run["chapter_length"],
        long_serial_mode=run["long_serial_mode"],
    )
    terminal_batch = _terminal_latest_batch(run)
    if terminal_batch:
        terminal_result = _terminal_batch_decision(run, terminal_batch, readiness)
        if terminal_result.get("status") == "blocked":
            _update_run(
                run_id,
                status="blocked",
                phase=terminal_result["phase"],
                latest_repair_required=True,
                error_summary=terminal_result.get("reason") or "",
            )
            _record_event(
                run_id,
                run["novel_id"],
                terminal_result["phase"],
                "terminal_batch_blocked",
                severity="error",
                message=terminal_result.get("reason") or "最新批次终态不可续跑。",
                payload={
                    "batch_id": terminal_batch.get("batch_id") or "",
                    "batch_status": terminal_batch.get("status") or "",
                    "failed_items": terminal_batch.get("failed_items") or 0,
                    "error_summary": terminal_batch.get("error_summary") or "",
                    "llm_calls": False,
                    "metadata_only": True,
                },
            )
            return {
                **build_longform_run_status(run_id),
                "advance_result": {
                    "status": "blocked",
                    "reason": "terminal_batch_requires_recovery",
                    "batch_id": terminal_batch.get("batch_id") or "",
                    "batch_status": terminal_batch.get("status") or "",
                    "llm_calls": False,
                    "content_included": False,
                },
            }
        if terminal_result.get("status") == "completed":
            _update_run(
                run_id,
                status="completed",
                phase="completed",
                latest_repair_required=False,
            )
            _record_event(
                run_id,
                run["novel_id"],
                "completed",
                "run_completed",
                message="目标章节已完成，长跑 run 收口。",
                payload={
                    "batch_id": terminal_batch.get("batch_id") or "",
                    "readiness": _readiness_gate_summary(readiness),
                    "llm_calls": False,
                    "metadata_only": True,
                },
            )
            return {
                **build_longform_run_status(run_id),
                "advance_result": {
                    "status": "completed",
                    "reason": "target_completed",
                    "batch_id": terminal_batch.get("batch_id") or "",
                    "llm_calls": False,
                    "content_included": False,
                },
            }
        if terminal_result.get("status") == "ready_for_next":
            _record_event(
                run_id,
                run["novel_id"],
                "batch_completed",
                "terminal_batch_ready_for_next",
                message="最新批次已完成，进入下一批确认流程。",
                payload={
                    "batch_id": terminal_batch.get("batch_id") or "",
                    "previous_run_phase": _latest_batch_phase(run),
                    "readiness": _readiness_gate_summary(readiness),
                    "llm_calls": False,
                    "metadata_only": True,
                },
            )

    if not _readiness_allows_generation(readiness):
        repair_queue = build_longform_repair_execution_queue(
            run["novel_id"],
            target_chapters=run["target_chapters"],
            chapter_length=run["chapter_length"],
            long_serial_mode=run["long_serial_mode"],
            limit=20,
            revision_limit=3,
        )
        if not effective_confirm_repairs:
            _update_run(
                run_id,
                status="blocked",
                phase="repair_required",
                latest_repair_required=True,
            )
            _record_event(
                run_id,
                run["novel_id"],
                "repair_required",
                "repair_required",
                severity="warning",
                message="本地 gate 未通过，需先处理长篇修复队列。",
                payload={
                    "readiness": _readiness_gate_summary(readiness),
                    "repair_queue_summary": dict(repair_queue.get("summary") or {}),
                    "llm_calls": False,
                    "metadata_only": True,
                },
            )
            return {
                **build_longform_run_status(run_id),
                "repair_queue": repair_queue,
                "advance_result": {
                    "status": "blocked",
                    "reason": "repair_required",
                    "llm_calls": False,
                    "content_included": False,
                },
            }

        repair_result = await execute_longform_repair_queue(
            run["novel_id"],
            target_chapters=run["target_chapters"],
            chapter_length=run["chapter_length"],
            long_serial_mode=run["long_serial_mode"],
            limit=20,
            revision_limit=3,
            run_local_gates=True,
            execute_self_checks=True,
            start_revision_batch=True,
            confirm_llm=True,
            max_llm_calls=effective_max_llm_calls,
        )
        _update_run(run_id, status="pending", phase="repair_executed", latest_repair_required=True)
        _record_event(
            run_id,
            run["novel_id"],
            "repair_executed",
            "repair_execution_requested",
            message="已按显式确认执行可自动化修复动作，等待重新推进 gate。",
            payload={
                "summary": dict(repair_result.get("summary") or {}),
                "queue_summary": dict(repair_result.get("queue_summary") or {}),
                "llm_calls": bool(repair_result.get("llm_calls")),
                "metadata_only": True,
            },
        )
        return {
            **build_longform_run_status(run_id),
            "repair_queue": repair_queue,
            "repair_result": repair_result,
            "advance_result": {
                "status": "repair_executed",
                "llm_calls": bool(repair_result.get("llm_calls")),
                "content_included": False,
            },
        }

    if not effective_confirm_generation:
        _update_run(
            run_id,
            status="waiting_confirmation",
            phase="ready_to_start_batch",
            latest_repair_required=False,
        )
        _record_event(
            run_id,
            run["novel_id"],
            "ready_to_start_batch",
            "generation_confirmation_required",
            message="本地 gate 允许开跑，等待显式确认创建生成批次。",
            payload={
                "readiness": _readiness_gate_summary(readiness),
                "planned_batch": _planned_batch_config(run, readiness),
                "llm_calls": False,
                "metadata_only": True,
            },
        )
        return {
            **build_longform_run_status(run_id),
            "advance_result": {
                "status": "waiting_confirmation",
                "reason": "confirm_start_generation_required",
                "llm_calls": False,
                "content_included": False,
            },
        }

    batch = _create_generation_batch_for_run(run, readiness)
    _update_run(
        run_id,
        status="waiting_batch_start",
        phase=f"{batch['run_phase']}_batch_created",
        latest_batch_id=batch["batch_id"],
        latest_repair_required=False,
    )
    _record_event(
        run_id,
        run["novel_id"],
        f"{batch['run_phase']}_batch_created",
        "generation_batch_created",
        message="已创建长跑生成批次，尚未启动。",
        payload={
            "batch_id": batch["batch_id"],
            "run_phase": batch["run_phase"],
            "config": batch["config"],
            "llm_calls": False,
            "metadata_only": True,
        },
    )

    started_batch: dict[str, Any] | None = None
    if effective_auto_start:
        if start_batch_runner is None:
            raise ValueError("auto_start_batch requires start_batch_runner")
        started_batch = await start_batch_runner(batch["batch_id"])
        _update_run(
            run_id,
            status="running",
            phase=f"{batch['run_phase']}_batch_running",
            latest_batch_id=batch["batch_id"],
            latest_repair_required=False,
        )
        _record_event(
            run_id,
            run["novel_id"],
            f"{batch['run_phase']}_batch_running",
            "generation_batch_started",
            message="已按显式确认启动长跑生成批次。",
            payload={
                "batch_id": batch["batch_id"],
                "batch_status": started_batch.get("status") or "",
                "llm_calls": True,
                "metadata_only": True,
            },
        )

    return {
        **build_longform_run_status(run_id),
        "created_batch": batch,
        "started_batch": started_batch,
        "advance_result": {
            "status": "batch_started" if started_batch else "batch_created",
            "batch_id": batch["batch_id"],
            "llm_calls": bool(started_batch),
            "content_included": False,
        },
    }


def list_longform_run_events(run_id: str, *, limit: int = 20) -> list[dict[str, Any]]:
    ensure_schema()
    safe_limit = _bounded(limit, default=20, maximum=200)

    import web.database as db

    rows = db.fetch_all(
        """SELECT * FROM longform_run_events
           WHERE run_id = ?
           ORDER BY created_at DESC
           LIMIT ?""",
        (run_id, safe_limit),
    )
    return [_event_row_to_record(row) for row in rows]


def _get_novel(novel_id: str) -> dict[str, Any] | None:
    import web.database as db

    return db.fetch_one(
        "SELECT id, title, target_chapters, chapter_length FROM novels WHERE id = ?",
        (novel_id,),
    )


def _run_row_to_record(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if not row:
        return None
    policy = _json_loads(row.get("policy_json"), {})
    return {
        "run_id": row["id"],
        "novel_id": row.get("novel_id") or "",
        "status": row.get("status") or "pending",
        "phase": row.get("phase") or "created",
        "target_chapters": int(row.get("target_chapters") or 0),
        "chapter_length": int(row.get("chapter_length") or 0),
        "long_serial_mode": bool(row.get("long_serial_mode")),
        "policy": policy if isinstance(policy, dict) else {},
        "latest_batch_id": row.get("latest_batch_id") or "",
        "latest_repair_required": bool(row.get("latest_repair_required")),
        "created_at": row.get("created_at") or "",
        "updated_at": row.get("updated_at") or "",
        "completed_at": row.get("completed_at") or "",
        "error_summary": row.get("error_summary") or "",
        "llm_calls": False,
        "content_included": False,
    }


def _event_row_to_record(row: dict[str, Any] | None) -> dict[str, Any]:
    if not row:
        return {}
    payload = _json_loads(row.get("payload_json"), {})
    return {
        "id": row["id"],
        "run_id": row.get("run_id") or "",
        "novel_id": row.get("novel_id") or "",
        "phase": row.get("phase") or "",
        "event_type": row.get("event_type") or "",
        "severity": row.get("severity") or "info",
        "message": row.get("message") or "",
        "payload": payload if isinstance(payload, dict) else {},
        "created_at": row.get("created_at") or "",
        "content_included": False,
    }


def _record_event(
    run_id: str,
    novel_id: str,
    phase: str,
    event_type: str,
    *,
    severity: str = "info",
    message: str = "",
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ensure_schema()
    import web.database as db

    event_id = str(uuid4())
    created_at = _utc_now()
    clean_message = redact_sensitive_text(message or "")[:500]
    clean_payload = sanitize_runtime_metadata(payload or {})
    db.execute_query(
        """INSERT INTO longform_run_events
           (id, run_id, novel_id, phase, event_type, severity, message, payload_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            event_id,
            run_id,
            novel_id,
            phase,
            event_type,
            severity,
            clean_message,
            _json_dumps(clean_payload),
            created_at,
        ),
    )
    return {
        "id": event_id,
        "run_id": run_id,
        "novel_id": novel_id,
        "phase": phase,
        "event_type": event_type,
        "severity": severity,
        "message": clean_message,
        "payload": clean_payload,
        "created_at": created_at,
        "content_included": False,
    }


def _update_run(
    run_id: str,
    *,
    status: str | None = None,
    phase: str | None = None,
    latest_batch_id: str | None = None,
    latest_repair_required: bool | None = None,
    error_summary: str | None = None,
) -> dict[str, Any] | None:
    ensure_schema()
    imports = ["updated_at = ?"]
    params: list[Any] = [_utc_now()]
    if status is not None:
        if status not in RUN_STATUSES:
            raise ValueError(f"无效的长跑状态: {status}")
        imports.append("status = ?")
        params.append(status)
        if status in RUN_TERMINAL_STATUSES:
            imports.append("completed_at = ?")
            params.append(_utc_now())
    if phase is not None:
        imports.append("phase = ?")
        params.append(str(phase or ""))
    if latest_batch_id is not None:
        imports.append("latest_batch_id = ?")
        params.append(str(latest_batch_id or ""))
    if latest_repair_required is not None:
        imports.append("latest_repair_required = ?")
        params.append(1 if latest_repair_required else 0)
    if error_summary is not None:
        imports.append("error_summary = ?")
        params.append(redact_sensitive_text(str(error_summary or ""))[:500])
    params.append(run_id)

    import web.database as db

    db.execute_query(
        f"UPDATE longform_runs SET {', '.join(imports)} WHERE id = ?",
        tuple(params),
    )
    return get_longform_run(run_id)


def _readiness_allows_generation(readiness: dict[str, Any]) -> bool:
    summary = readiness.get("summary") or {}
    local_status = str(summary.get("local_status") or "")
    if local_status not in LOCAL_GO_STATUSES:
        return False
    longform = readiness.get("longform_production") or {}
    longform_status = str(longform.get("status") or "")
    if longform_status == "not_applicable":
        return True
    return bool(longform.get("local_go")) and longform_status in {"ready_to_smoke", "review"}


def _readiness_gate_summary(readiness: dict[str, Any]) -> dict[str, Any]:
    summary = readiness.get("summary") or {}
    longform = readiness.get("longform_production") or {}
    return {
        "local_status": summary.get("local_status") or "",
        "sections": dict(summary.get("sections") or {}),
        "longform_status": longform.get("status") or "",
        "longform_local_go": bool(longform.get("local_go")),
        "blocker_count": int(longform.get("blocker_count") or 0),
        "warning_count": int(longform.get("warning_count") or 0),
        "metadata_only": True,
    }


def _latest_batch_snapshot(run: dict[str, Any]) -> dict[str, Any] | None:
    batch_id = run.get("latest_batch_id") or ""
    if not batch_id:
        return None
    store = GenerationBatchStore()
    batch = store.get_batch(batch_id)
    if not batch:
        return None
    return {
        **batch,
        "items": store.list_items(batch_id),
        "events": store.list_events(batch_id, limit=10),
        "content_included": False,
    }


def _active_or_pending_latest_batch(run: dict[str, Any]) -> dict[str, Any] | None:
    snapshot = _latest_batch_snapshot(run)
    if not snapshot:
        return None
    if snapshot.get("status") in {"pending", "running", "paused", "cancelling"}:
        return snapshot
    return None


def _terminal_latest_batch(run: dict[str, Any]) -> dict[str, Any] | None:
    snapshot = _latest_batch_snapshot(run)
    if not snapshot:
        return None
    if snapshot.get("status") in BATCH_TERMINAL_STATUSES:
        return snapshot
    return None


def _terminal_batch_decision(
    run: dict[str, Any],
    batch: dict[str, Any],
    readiness: dict[str, Any],
) -> dict[str, Any]:
    batch_status = str(batch.get("status") or "")
    if batch_status in {"failed", "completed_with_issues", "cancelled"}:
        return {
            "status": "blocked",
            "phase": f"batch_{batch_status}",
            "reason": _terminal_batch_block_reason(batch_status),
        }
    if batch_status == "completed" and _target_completed(run, readiness):
        return {
            "status": "completed",
            "phase": "completed",
            "reason": "目标章节已完成。",
        }
    return {
        "status": "ready_for_next",
        "phase": "batch_completed",
        "reason": "最新批次完成，可继续下一批 gate。",
    }


def _reconcile_terminal_batch(
    run: dict[str, Any],
    terminal_batch: dict[str, Any],
    readiness: dict[str, Any],
) -> dict[str, Any]:
    decision = _terminal_batch_decision(run, terminal_batch, readiness)
    if decision.get("status") == "blocked":
        return _reconcile_to_state(
            run,
            status="blocked",
            phase=decision["phase"],
            event_type="terminal_batch_blocked",
            message=decision.get("reason") or "最新批次终态不可续跑。",
            reason="terminal_batch_requires_recovery",
            latest_repair_required=True,
            error_summary=decision.get("reason") or "",
            latest_batch=terminal_batch,
            payload={
                "batch_id": terminal_batch.get("batch_id") or "",
                "batch_status": terminal_batch.get("status") or "",
                "failed_items": terminal_batch.get("failed_items") or 0,
                "error_summary": terminal_batch.get("error_summary") or "",
            },
            severity="error",
        )
    if decision.get("status") == "completed":
        return _reconcile_to_state(
            run,
            status="completed",
            phase="completed",
            event_type="run_completed",
            message="巡检确认目标章节已完成，长跑 run 收口。",
            reason="target_completed",
            latest_repair_required=False,
            latest_batch=terminal_batch,
            payload={
                "batch_id": terminal_batch.get("batch_id") or "",
                "readiness": _readiness_gate_summary(readiness),
            },
        )
    if _readiness_allows_generation(readiness):
        return _reconcile_to_state(
            run,
            status="waiting_confirmation",
            phase="ready_to_start_batch",
            event_type="next_batch_confirmation_required",
            message="巡检确认最新批次已完成，等待显式确认创建下一批。",
            reason="ready_for_next_batch",
            latest_repair_required=False,
            latest_batch=terminal_batch,
            payload={
                "batch_id": terminal_batch.get("batch_id") or "",
                "previous_run_phase": _latest_batch_phase(run),
                "readiness": _readiness_gate_summary(readiness),
            },
        )
    return _reconcile_to_state(
        run,
        status="blocked",
        phase="repair_required",
        event_type="repair_required_after_batch",
        message="巡检确认最新批次已完成，但本地 gate 未通过。",
        reason="repair_required",
        latest_repair_required=True,
        latest_batch=terminal_batch,
        payload={
            "batch_id": terminal_batch.get("batch_id") or "",
            "readiness": _readiness_gate_summary(readiness),
        },
        severity="warning",
    )


def _reconcile_to_state(
    run: dict[str, Any],
    *,
    status: str,
    phase: str,
    event_type: str,
    message: str,
    reason: str,
    latest_repair_required: bool,
    payload: dict[str, Any] | None = None,
    latest_batch: dict[str, Any] | None = None,
    severity: str = "info",
    error_summary: str = "",
) -> dict[str, Any]:
    changed = run.get("status") != status or run.get("phase") != phase
    _update_run(
        run["run_id"],
        status=status,
        phase=phase,
        latest_repair_required=latest_repair_required,
        error_summary=error_summary if status == "blocked" else "",
    )
    updated = get_longform_run(run["run_id"]) or run
    if changed:
        event_payload = {
            **(payload or {}),
            "llm_calls": False,
            "metadata_only": True,
        }
        _record_event(
            run["run_id"],
            run["novel_id"],
            phase,
            event_type,
            severity=severity,
            message=message,
            payload=event_payload,
        )
    return _reconcile_result(
        updated,
        status=status,
        reason=reason,
        changed=changed,
        latest_batch=latest_batch,
    )


def _reconcile_result(
    run: dict[str, Any],
    *,
    status: str,
    reason: str,
    changed: bool,
    latest_batch: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result = {
        "run_id": run.get("run_id") or "",
        "novel_id": run.get("novel_id") or "",
        "status": status,
        "reason": reason,
        "changed": bool(changed),
        "run": run,
        "llm_calls": False,
        "content_included": False,
    }
    if latest_batch:
        result["latest_batch"] = {
            "batch_id": latest_batch.get("batch_id") or "",
            "status": latest_batch.get("status") or "",
            "is_done": bool(latest_batch.get("is_done")),
            "failed_items": int(latest_batch.get("failed_items") or 0),
            "completed_items": int(latest_batch.get("completed_items") or 0),
            "content_included": False,
        }
    return result


def _run_state_changed(before: dict[str, Any], after: dict[str, Any]) -> bool:
    return before.get("status") != after.get("status") or before.get("phase") != after.get("phase")


def _safe_error_text(exc: Exception) -> str:
    return redact_sensitive_text(f"{exc.__class__.__name__}: {str(exc)[:160]}")


def _terminal_batch_block_reason(batch_status: str) -> str:
    return (
        {
            "failed": "最新批次失败，需先执行修复/重试恢复。",
            "completed_with_issues": "最新批次带问题完成，需先复核失败章节和发布 gate。",
            "cancelled": "最新批次已取消，需人工确认后再续跑。",
        }.get(batch_status)
        or "最新批次终态不可续跑。"
    )


def _target_completed(run: dict[str, Any], readiness: dict[str, Any]) -> bool:
    strategy = readiness.get("run_strategy") or {}
    written = _positive_int(strategy.get("written_chapters"), 0)
    total = _positive_int(strategy.get("total_chapters"), run.get("target_chapters") or 1)
    remaining = max(total - written, 0)
    return written >= total and remaining == 0


def _sync_run_from_batch(run_id: str, batch: dict[str, Any]) -> None:
    batch_status = str(batch.get("status") or "")
    if batch_status == "running":
        _update_run(run_id, status="running", phase="batch_running")
    elif batch_status in {"pending", "paused"}:
        _update_run(run_id, status="waiting_batch_start", phase=f"batch_{batch_status}")
    elif batch_status in {"failed", "completed_with_issues", "cancelled"}:
        _update_run(run_id, status="blocked", phase=f"batch_{batch_status}")
    elif batch_status == "completed":
        _update_run(run_id, status="pending", phase="batch_completed")


def _planned_batch_config(run: dict[str, Any], readiness: dict[str, Any]) -> dict[str, Any]:
    run_strategy = readiness.get("run_strategy") or {}
    previous_phase = _latest_batch_phase(run)
    planned = _select_run_config(run, run_strategy, previous_phase=previous_phase)
    return {
        "run_phase": planned["run_phase"],
        "label": planned["label"],
        "start_chapter": planned["start_chapter"],
        "end_chapter": planned["end_chapter"],
        "chapter_count": planned["chapter_count"],
        "chapter_length": planned["chapter_length"],
        "checkpoint_interval": planned["checkpoint_interval"],
        "runtime_integrity_check_interval": planned["runtime_integrity_check_interval"],
        "llm_calls": False,
        "metadata_only": True,
    }


def _create_generation_batch_for_run(
    run: dict[str, Any],
    readiness: dict[str, Any],
) -> dict[str, Any]:
    planned = _planned_batch_config(run, readiness)
    store = GenerationBatchStore()
    batch = store.create_batch(
        f"长跑{planned['label']} - {run['run_id'][:8]}",
        concurrency=1,
        metadata={
            "source": "longform_run_orchestrator",
            "longform_run_id": run["run_id"],
            "novel_id": run["novel_id"],
            "run_phase": planned["run_phase"],
            "readiness": _readiness_gate_summary(readiness),
            "llm_calls": False,
            "metadata_only": True,
        },
    )
    config = {
        "total_chapters": planned["end_chapter"],
        "chapter_length": planned["chapter_length"],
        "checkpoint_interval": planned["checkpoint_interval"],
        "runtime_integrity_check_interval": planned["runtime_integrity_check_interval"],
        "chapter_timeout_seconds": 600,
        "sequential_generation": True,
        "long_serial_mode": bool(run.get("long_serial_mode")),
        "longform_run_id": run["run_id"],
        "longform_run_phase": planned["run_phase"],
        "start_chapter": planned["start_chapter"],
        "end_chapter": planned["end_chapter"],
        "metadata_only": True,
    }
    item = store.add_item(batch["batch_id"], run["novel_id"], order_index=0, config=config)
    store.record_event(
        batch["batch_id"],
        "longform_run_batch_created",
        novel_id=run["novel_id"],
        message="长跑总控器创建生成批次。",
        payload={
            "longform_run_id": run["run_id"],
            "run_phase": planned["run_phase"],
            "config": config,
            "llm_calls": False,
            "metadata_only": True,
        },
    )
    return {
        "batch_id": batch["batch_id"],
        "item_id": (item or {}).get("item_id") or "",
        "run_phase": planned["run_phase"],
        "status": batch.get("status") or "pending",
        "config": config,
        "llm_calls": False,
        "content_included": False,
    }


def _select_run_config(
    run: dict[str, Any],
    run_strategy: dict[str, Any],
    *,
    previous_phase: str,
) -> dict[str, Any]:
    executable_runs = list(run_strategy.get("executable_runs") or [])
    phase_order = {
        "": "smoke",
        "smoke": "trial",
        "trial": "stable_batch",
        "stable_batch": "stable_batch",
    }
    target_phase = phase_order.get(previous_phase, "smoke")
    for item in executable_runs:
        if item.get("type") == target_phase:
            return _normalize_strategy_config(item, run_phase=target_phase)
    if target_phase in {"smoke", "trial"} and executable_runs:
        first = executable_runs[0]
        return _normalize_strategy_config(first, run_phase=str(first.get("type") or "smoke"))
    return _stable_batch_config(run, run_strategy)


def _normalize_strategy_config(item: dict[str, Any], *, run_phase: str) -> dict[str, Any]:
    start = _positive_int(item.get("start_chapter"), 1)
    end = _positive_int(item.get("end_chapter"), start)
    chapter_count = max(1, end - start + 1)
    checkpoint = _bounded(item.get("checkpoint_interval"), default=1, maximum=5)
    return {
        "run_phase": run_phase,
        "label": item.get("label") or run_phase,
        "start_chapter": start,
        "end_chapter": end,
        "chapter_count": chapter_count,
        "chapter_length": _positive_int(item.get("chapter_length"), 3000),
        "checkpoint_interval": checkpoint,
        "runtime_integrity_check_interval": checkpoint,
    }


def _stable_batch_config(run: dict[str, Any], run_strategy: dict[str, Any]) -> dict[str, Any]:
    start = _positive_int(run_strategy.get("written_chapters"), 0) + 1
    remaining = max(_positive_int(run_strategy.get("remaining_chapters"), 1), 1)
    policy = run.get("policy") or {}
    chapter_count = min(
        _bounded(policy.get("stable_batch_chapters"), default=30, maximum=30),
        _bounded(run_strategy.get("batch_chapters"), default=30, maximum=30),
        remaining,
    )
    end = start + chapter_count - 1
    checkpoint = min(
        _bounded(run_strategy.get("checkpoint_interval_chapters"), default=5, maximum=5),
        chapter_count,
    )
    return {
        "run_phase": "stable_batch",
        "label": "稳定批次",
        "start_chapter": start,
        "end_chapter": end,
        "chapter_count": chapter_count,
        "chapter_length": _positive_int(run_strategy.get("chapter_length"), run.get("chapter_length") or 3000),
        "checkpoint_interval": max(1, checkpoint),
        "runtime_integrity_check_interval": max(1, checkpoint),
    }


def _latest_batch_phase(run: dict[str, Any]) -> str:
    snapshot = _latest_batch_snapshot(run)
    if not snapshot:
        return ""
    metadata = snapshot.get("metadata") or {}
    return str(metadata.get("run_phase") or "")


def _next_action(
    run: dict[str, Any],
    readiness: dict[str, Any],
    latest_batch: dict[str, Any] | None,
) -> dict[str, Any]:
    if run.get("status") == "completed":
        return {
            "type": "run_completed",
            "label": "长跑目标已完成",
            "requires_llm": False,
            "content_included": False,
        }
    if latest_batch and latest_batch.get("status") in {"pending", "running", "paused"}:
        return {
            "type": "monitor_or_start_batch",
            "label": "查看或启动当前生成批次",
            "batch_id": latest_batch.get("batch_id") or "",
            "requires_llm": latest_batch.get("status") == "pending",
            "content_included": False,
        }
    if latest_batch and latest_batch.get("status") in {"failed", "completed_with_issues", "cancelled"}:
        return {
            "type": "batch_recovery_required",
            "label": "恢复或重试失败批次",
            "batch_id": latest_batch.get("batch_id") or "",
            "batch_status": latest_batch.get("status") or "",
            "requires_llm": True,
            "content_included": False,
        }
    if latest_batch and latest_batch.get("status") == "completed":
        if _target_completed(run, readiness):
            return {
                "type": "run_completed",
                "label": "长跑目标已完成",
                "batch_id": latest_batch.get("batch_id") or "",
                "requires_llm": False,
                "content_included": False,
            }
        return {
            "type": "confirm_next_batch",
            "label": "确认创建下一批生成任务",
            "batch_id": latest_batch.get("batch_id") or "",
            "requires_llm": True,
            "content_included": False,
        }
    if not _readiness_allows_generation(readiness):
        return {
            "type": "repair_required",
            "label": "处理长篇修复队列",
            "requires_llm": False,
            "content_included": False,
            "readiness": _readiness_gate_summary(readiness),
        }
    if run.get("status") == "waiting_confirmation":
        return {
            "type": "confirm_start_generation",
            "label": "确认创建下一批生成任务",
            "requires_llm": True,
            "content_included": False,
        }
    return {
        "type": "advance_run",
        "label": "推进长跑总控器",
        "requires_llm": False,
        "content_included": False,
    }


def _positive_int(value: Any, default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return int(default)
    return number if number > 0 else int(default)


def _bounded(value: Any, *, default: int, maximum: int) -> int:
    try:
        number = int(value if value is not None else default)
    except (TypeError, ValueError):
        number = default
    return max(1, min(number, maximum))
