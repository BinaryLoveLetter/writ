import json
import uuid

import pytest


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def _setup_tmp_db(tmp_path, monkeypatch):
    import web.database as db

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()
    return db


def test_generation_task_event_summary_reports_phase_review_completion(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        (novel_id, "Phase Review Summary", 100, 1200),
    )
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, total_chapters, completed_chapters, failed_chapters, progress_percent)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        ("phase-review-summary", novel_id, "completed", 50, "[]", "[]", 100),
    )
    store = GenerationTaskStore()
    store.record_event(
        "phase-review-summary",
        "phase_review_completed",
        novel_id=novel_id,
        severity="info",
        payload={
            "start_chapter": 1,
            "end_chapter": 50,
            "completed_item_ids": ["character_state", "publish_compliance"],
            "content_included": False,
            "llm_calls": False,
        },
    )

    summary = store.event_summary("phase-review-summary")

    assert summary["phase_review"]["completed"] is True
    assert summary["phase_review"]["completed_count"] == 1
    assert summary["phase_review"]["latest_event"]["event_type"] == "phase_review_completed"
    assert summary["phase_review"]["content_included"] is False

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_snapshot_route_aggregates_generation_and_revision_batches_metadata_only(
    tmp_path,
    monkeypatch,
):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator

    novel_id = str(uuid.uuid4())
    manuscript_text = "snapshot route must not leak this manuscript content"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Task Snapshot Test", 3, 1000),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "Chapter 1", manuscript_text, len(manuscript_text)),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, completed_count, failed_count,
            skipped_count, llm_calls_performed, max_llm_calls, auto_apply,
            rerun_self_check, content_included, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-batch-snapshot",
            novel_id,
            "completed_with_issues",
            2,
            1,
            1,
            0,
            2,
            4,
            1,
            1,
            0,
            "2026-05-11T00:00:00Z",
            "2026-05-11T00:10:00Z",
        ),
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            sample_error_message = " ".join(["Bearer", "route-token"])
            return [
                {
                    "task_id": "generation-snapshot",
                    "novel_id": novel_id,
                    "status": "running",
                    "is_done": False,
                    "can_control": True,
                    "progress_percent": 33.3,
                    "current_chapter": 1,
                    "total_chapters": 3,
                    "completed_chapters": 1,
                    "failed_chapters": 0,
                    "completed_chapter_numbers": [1],
                    "failed_chapter_numbers": [],
                    "is_stale": False,
                    "has_checkpoint": True,
                    "is_resumable": True,
                    "checkpoint_completed_chapters": 1,
                    "checkpoint_total_chapters": 3,
                    "event_count": 2,
                    "error_count": 0,
                    "warning_count": 1,
                    "started_at": "2026-05-11T00:05:00Z",
                    "last_update_at": "2026-05-11T00:15:00Z",
                    "updated_at": "2026-05-11T00:15:00Z",
                    "lease": {
                        "leased": True,
                        "expires_at": "2026-05-11T00:20:00Z",
                    },
                    "lease_seconds": 120,
                    "error_message": sample_error_message,
                    "recovery_hint": "checkpoint available",
                    "config": {"api_key": "should not be returned"},
                    "recent_events": [{"message": "should not be returned"}],
                }
            ]

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    response = await generator.list_task_snapshots(novel_id=novel_id, limit=10)
    payload = json.dumps(response, ensure_ascii=False)
    items = response["data"]["items"]
    by_type = {item["task_type"]: item for item in items}

    assert response["success"] is True
    assert response["data"]["content_included"] is False
    assert response["data"]["summary"]["generation_count"] == 1
    assert response["data"]["summary"]["revision_batch_count"] == 1
    assert response["data"]["summary"]["actionable_count"] == 2
    assert set(by_type) == {"generation", "low_score_revision_batch"}

    generation = by_type["generation"]
    assert generation["controls"]["can_cancel"] is True
    assert generation["controls"]["can_pause"] is True
    assert generation["controls"]["can_retry"] is True
    assert generation["persisted"] is False
    assert generation["lease"]["leased"] is True
    assert generation["lease"]["lease_seconds"] == 120
    assert generation["summary"]["completed_chapter_numbers"] == [1]
    assert generation["summary"]["checkpoint_completed_chapters"] == 1
    assert generation["error_message"] == "[redacted-secret]"
    assert generation["next_action_summary"]["action"] == "wait_for_completion"
    assert generation["next_action_summary"]["content_included"] is False
    assert "config" not in generation
    assert "recent_events" not in generation

    revision_batch = by_type["low_score_revision_batch"]
    assert revision_batch["task_id"] == "rev-batch-snapshot"
    assert revision_batch["controls"]["can_retry"] is True
    assert revision_batch["summary"]["pending_count"] == 0
    assert revision_batch["next_action_summary"]["action"] == "retry_failed_revision_items"
    assert revision_batch["content_included"] is False

    assert manuscript_text not in payload
    assert "route-token" not in payload
    assert "should not be returned" not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_snapshot_next_action_summary_tracks_phase_review_gate(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Phase Gate Next Action", 1000, 3000),
    )
    completed_chapters = list(range(1, 51))
    for task_id in ("phase-gate-pending", "phase-gate-completed"):
        db.execute_query(
            """INSERT INTO generation_tasks
               (id, novel_id, status, total_chapters, completed_chapters,
                failed_chapters, progress_percent)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                task_id,
                novel_id,
                "completed",
                50,
                json.dumps(completed_chapters),
                "[]",
                100,
            ),
        )

    store = GenerationTaskStore()
    for task_id in ("phase-gate-pending", "phase-gate-completed"):
        store.record_event(
            task_id,
            "task_started",
            novel_id=novel_id,
            severity="info",
            payload={
                "start_chapter": 1,
                "total_chapters": 50,
                "chapter_length": 3000,
                "long_serial_mode": True,
                "content_included": False,
            },
        )
    store.record_event(
        "phase-gate-completed",
        "phase_review_completed",
        novel_id=novel_id,
        severity="info",
        payload={
            "start_chapter": 1,
            "end_chapter": 50,
            "completed_item_ids": [
                "character_state",
                "foreshadowing_debt",
                "mainline_drift",
                "failure_recovery",
                "publish_compliance",
            ],
            "content_included": False,
            "llm_calls": False,
        },
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            return [
                {
                    "task_id": "phase-gate-pending",
                    "novel_id": novel_id,
                    "status": "completed",
                    "is_done": True,
                    "can_control": False,
                    "progress_percent": 100,
                    "current_chapter": 50,
                    "total_chapters": 50,
                    "completed_chapters": 50,
                    "failed_chapters": 0,
                    "completed_chapter_numbers": completed_chapters,
                    "failed_chapter_numbers": [],
                    "updated_at": "2026-05-11T00:15:00Z",
                },
                {
                    "task_id": "phase-gate-completed",
                    "novel_id": novel_id,
                    "status": "completed",
                    "is_done": True,
                    "can_control": False,
                    "progress_percent": 100,
                    "current_chapter": 50,
                    "total_chapters": 50,
                    "completed_chapters": 50,
                    "failed_chapters": 0,
                    "completed_chapter_numbers": completed_chapters,
                    "failed_chapter_numbers": [],
                    "updated_at": "2026-05-11T00:16:00Z",
                },
            ]

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    response = await generator.list_task_snapshots(novel_id=novel_id, limit=10)
    items = response["data"]["items"]
    actions = {
        item["task_id"]: item["next_action_summary"]
        for item in items
        if item["task_type"] == "generation"
    }

    assert actions["phase-gate-pending"]["action"] == "phase_review"
    assert actions["phase-gate-pending"]["requires_operator_action"] is True
    assert actions["phase-gate-completed"]["action"] == "continue_expand"
    assert actions["phase-gate-completed"]["start_next_batch_allowed"] is True
    assert response["data"]["summary"]["phase_review_count"] == 1
    assert response["data"]["summary"]["next_batch_ready_count"] == 1

    monitor = await generator.get_task_monitoring_summary(novel_id=novel_id, limit=10, event_limit=10)
    monitor_data = monitor["data"]
    attention_by_task = {
        item["task_id"]: item for item in monitor_data["attention_items"]
    }

    assert monitor_data["summary"]["phase_review_tasks"] == 1
    assert monitor_data["summary"]["next_batch_ready_tasks"] == 1
    assert attention_by_task["phase-gate-pending"]["next_action_summary"]["action"] == "phase_review"
    assert attention_by_task["phase-gate-completed"]["next_action_summary"]["action"] == "continue_expand"

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_unified_task_events_aggregates_generation_and_revision_metadata_only(
    tmp_path,
    monkeypatch,
):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    manuscript_text = "unified task events must not leak manuscript content"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Task Events Test", 3, 1000),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("chapter-event", novel_id, 1, "Event Chapter", manuscript_text, len(manuscript_text)),
    )
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, current_chapter, total_chapters,
            completed_chapters, failed_chapters, progress_percent,
            error_message, started_at, last_update_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "generation-events",
            novel_id,
            "running",
            1,
            3,
            "[]",
            "[]",
            10,
            "",
            "2026-05-11T00:01:00Z",
            "2026-05-11T00:02:00Z",
            "2026-05-11T00:02:00Z",
        ),
    )
    store = GenerationTaskStore()
    store.record_event(
        "generation-events",
        "chapter_failed",
        novel_id=novel_id,
        severity="error",
        chapter_number=1,
        message=" ".join(["Bearer", "generation-event-token"]),
        payload={"api_key": "should not be returned"},
    )
    old_info_event = store.record_event(
        "generation-events",
        "task_started",
        novel_id=novel_id,
        severity="info",
        chapter_number=1,
        message="old generation task started",
    )
    db.execute_query(
        "UPDATE generation_task_events SET created_at = datetime('now', '-2 hours') WHERE id = ?",
        (old_info_event["id"],),
    )
    store.record_event(
        "generation-events",
        "task_completed",
        novel_id=novel_id,
        severity="info",
        chapter_number=1,
        message="generation task completed",
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, completed_count, failed_count,
            skipped_count, llm_calls_performed, max_llm_calls, auto_apply,
            rerun_self_check, content_included, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-batch-events",
            novel_id,
            "completed_with_issues",
            1,
            0,
            1,
            0,
            1,
            2,
            1,
            1,
            0,
            "2026-05-11T00:00:00Z",
            "2026-05-11T00:10:00Z",
        ),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batch_items
           (id, batch_id, novel_id, chapter_id, chapter_number, title,
            status_before, execution_status, error, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-item-events",
            "rev-batch-events",
            novel_id,
            "chapter-event",
            1,
            "Event Chapter",
            "low_score",
            "failed",
            " ".join(["Bearer", "revision-event-token"]),
            "2026-05-11T00:05:00Z",
            "2026-05-11T00:11:00Z",
        ),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batch_events
           (id, batch_id, novel_id, event_type, severity, chapter_number,
            message, payload_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-event-persisted",
            "rev-batch-events",
            novel_id,
            "revision_item_failed",
            "error",
            1,
            " ".join(["Bearer", "persisted-revision-event-token"]),
            json.dumps({"api_key": "should not be returned"}, ensure_ascii=False),
            "2026-05-11T00:12:00Z",
        ),
    )

    response = await generator.list_unified_task_events(
        novel_id=novel_id,
        limit=10,
        severity="error",
    )
    payload = json.dumps(response, ensure_ascii=False)
    data = response["data"]
    by_source = {event["source"]: event for event in data["events"]}

    assert response["success"] is True
    assert data["content_included"] is False
    assert data["filters"]["severity"] == "error"
    assert data["filters"]["offset"] == 0
    assert data["filters"]["time_range"] == "all"
    assert data["pagination"]["total_count"] == 2
    assert data["pagination"]["has_more"] is False
    assert data["summary"]["event_count"] == 2
    assert data["summary"]["total_event_count"] == 2
    assert data["summary"]["generation_event_count"] == 1
    assert data["summary"]["revision_batch_event_count"] == 1
    assert data["summary"]["error_count"] == 2
    assert data["safeguards"]["event_payload_returned"] is False

    generation_event = by_source["generation_task_event"]
    assert generation_event["task_type"] == "generation"
    assert generation_event["message"] == "[redacted-secret]"
    assert generation_event["routes"]["detail"].endswith("/generation/generation-events")

    revision_item_event = by_source["chapter_revision_batch_event"]
    assert revision_item_event["task_type"] == "low_score_revision_batch"
    assert revision_item_event["event_type"] == "revision_item_failed"
    assert revision_item_event["message"] == "[redacted-secret]"
    assert revision_item_event["content_included"] is False

    assert manuscript_text not in payload
    assert "generation-event-token" not in payload
    assert "revision-event-token" not in payload
    assert "persisted-revision-event-token" not in payload
    assert "should not be returned" not in payload

    revision_only = await generator.list_unified_task_events(
        novel_id=novel_id,
        limit=10,
        task_type="revision-batch",
        event_type="revision_item_failed",
    )
    revision_data = revision_only["data"]
    assert revision_data["filters"]["task_type"] == "low_score_revision_batch"
    assert revision_data["filters"]["event_type"] == "revision_item_failed"
    assert revision_data["summary"]["event_count"] == 1
    assert revision_data["events"][0]["source"] == "chapter_revision_batch_event"

    generation_info = await generator.list_unified_task_events(
        novel_id=novel_id,
        limit=10,
        task_type="generation",
        severity="info",
        event_type="task-completed",
    )
    assert generation_info["data"]["summary"]["event_count"] == 1
    assert generation_info["data"]["events"][0]["event_type"] == "task_completed"

    paged_errors = await generator.list_unified_task_events(
        novel_id=novel_id,
        limit=1,
        offset=1,
        severity="error",
    )
    assert paged_errors["data"]["pagination"]["offset"] == 1
    assert paged_errors["data"]["pagination"]["returned_count"] == 1
    assert paged_errors["data"]["pagination"]["total_count"] == 2
    assert paged_errors["data"]["pagination"]["has_more"] is False

    recent_info = await generator.list_unified_task_events(
        novel_id=novel_id,
        limit=10,
        task_type="generation",
        severity="info",
        time_range="1h",
    )
    recent_event_types = {event["event_type"] for event in recent_info["data"]["events"]}
    assert recent_info["data"]["filters"]["time_range"] == "1h"
    assert "task_completed" in recent_event_types
    assert "task_started" not in recent_event_types

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_unified_task_events_rejects_invalid_filters():
    from fastapi import HTTPException
    from web.api.routes import generator

    with pytest.raises(HTTPException) as exc_info:
        await generator.list_unified_task_events(task_type="unknown", limit=10)
    assert exc_info.value.status_code == 400

    with pytest.raises(HTTPException) as severity_exc:
        await generator.list_unified_task_events(severity="critical", limit=10)
    assert severity_exc.value.status_code == 400

    with pytest.raises(HTTPException) as time_range_exc:
        await generator.list_unified_task_events(time_range="forever", limit=10)
    assert time_range_exc.value.status_code == 400


@pytest.mark.asyncio
async def test_task_center_surfaces_generation_batch_integrity_fuse_metadata_only(
    tmp_path,
    monkeypatch,
):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = str(uuid.uuid4())
    manuscript_text = "batch task center must not leak manuscript content"
    secret_evidence = "batch fuse evidence must not leak"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Batch Fuse Task Center", 8, 1200),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "Batch Chapter", manuscript_text, len(manuscript_text)),
    )

    store = GenerationBatchStore()
    batch = store.create_batch("熔断批次")
    first = store.add_item(
        batch["batch_id"],
        novel_id,
        order_index=0,
        config={
            "total_chapters": 8,
            "chapter_length": 1200,
            "runtime_integrity_check_interval": 2,
        },
    )
    second = store.add_item(
        batch["batch_id"],
        novel_id,
        order_index=1,
        config={
            "total_chapters": 8,
            "chapter_length": 1200,
            "runtime_integrity_check_interval": 2,
        },
    )
    reason = "稿件结构熔断：发现 1 个结构性 blocker，已停止当前批次。"
    store.update_item_status(
        first["item_id"],
        "failed",
        completed_chapters=[1, 2],
        export_status="blocked",
        error_summary=reason,
    )
    store.update_item_status(second["item_id"], "cancelled", error_summary=reason)
    store.update_batch_status(batch["batch_id"], "completed_with_issues", error_summary=reason)
    store.record_event(
        batch["batch_id"],
        "batch_integrity_fuse_tripped",
        novel_id=novel_id,
        severity="error",
        message=f"{reason} 已取消剩余 1 个待生成条目。",
        payload={
            "reason": reason,
            "trigger_chapter_number": 2,
            "completed_chapter_count": 2,
            "runtime_integrity_check_interval": 2,
            "cancelled_pending_items": 1,
            "blocker_count": 1,
            "repair_plan_target": f"/api/novels/{novel_id}/longform-repair-plan?long_serial_mode=true",
            "issues": [
                {
                    "code": "manuscript.near_duplicate_chapter",
                    "evidence": secret_evidence,
                }
            ],
            "content_included": False,
        },
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            return []

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    snapshots = await generator.list_task_snapshots(novel_id=novel_id, limit=10)
    snapshot_payload = json.dumps(snapshots, ensure_ascii=False)
    batch_snapshot = snapshots["data"]["items"][0]

    assert snapshots["success"] is True
    assert snapshots["data"]["summary"]["batch_generation_count"] == 1
    assert batch_snapshot["task_type"] == "batch_generation"
    assert batch_snapshot["summary"]["fuse_tripped"] is True
    assert batch_snapshot["summary"]["cancelled_items"] == 1
    assert batch_snapshot["fuse_summary"]["trigger_chapter_number"] == 2
    assert batch_snapshot["fuse_summary"]["cancelled_pending_items"] == 1
    assert batch_snapshot["fuse_summary"]["issue_codes"] == ["manuscript.near_duplicate_chapter"]
    assert batch_snapshot["fuse_summary"]["repair_plan_target"].endswith(
        "/longform-repair-plan?long_serial_mode=true"
    )
    assert batch_snapshot["next_action_summary"]["action"] == "inspect_integrity_fuse"
    assert batch_snapshot["controls"]["can_retry"] is True
    assert manuscript_text not in snapshot_payload
    assert secret_evidence not in snapshot_payload

    events = await generator.list_unified_task_events(
        novel_id=novel_id,
        task_type="generation-batch",
        severity="error",
        limit=10,
    )
    event_payload = json.dumps(events, ensure_ascii=False)
    event = events["data"]["events"][0]

    assert events["data"]["filters"]["task_type"] == "batch_generation"
    assert events["data"]["summary"]["batch_generation_event_count"] == 1
    assert event["task_type"] == "batch_generation"
    assert event["chapter_number"] == 2
    assert event["fuse_summary"]["completed_chapter_count"] == 2
    assert event["fuse_summary"]["cancelled_pending_items"] == 1
    assert event["repair_summary"]["repair_plan_target"].endswith(
        "/longform-repair-plan?long_serial_mode=true"
    )
    assert event["content_included"] is False
    assert manuscript_text not in event_payload
    assert secret_evidence not in event_payload

    detail = await generator.get_task_snapshot_detail("generation_batch", batch["batch_id"])
    detail_payload = json.dumps(detail, ensure_ascii=False)

    assert detail["data"]["task_type"] == "batch_generation"
    assert detail["data"]["detail"]["fuse_summary"]["trigger_chapter_number"] == 2
    assert detail["data"]["detail"]["events"][0]["repair_summary"]["blocker_count"] == 1
    assert detail["data"]["detail"]["items"][0]["runtime_integrity_check_interval"] == 2
    assert detail["data"]["safeguards"]["event_payload_returned"] is False
    assert manuscript_text not in detail_payload
    assert secret_evidence not in detail_payload

    monitor = await generator.get_task_monitoring_summary(novel_id=novel_id, limit=10, event_limit=10)
    assert monitor["data"]["summary"]["batch_generation_tasks"] == 1
    assert monitor["data"]["recent_problem_events"][0]["fuse_summary"]["cancelled_pending_items"] == 1
    assert monitor["data"]["recent_problem_events"][0]["repair_summary"]["repair_plan_target"].startswith("/api/")

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_center_surfaces_batch_retry_repair_plan_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services.generation_batch_store import GenerationBatchStore

    novel_id = str(uuid.uuid4())
    secret_evidence = "retry blocked evidence must not leak"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Retry Repair Plan Task Center", 8, 1200),
    )

    store = GenerationBatchStore()
    batch = store.create_batch("重试阻断批次")
    item = store.add_item(batch["batch_id"], novel_id, order_index=0, config={"total_chapters": 8})
    store.update_item_status(item["item_id"], "failed", export_status="blocked", error_summary="稿件结构熔断")
    store.update_batch_status(batch["batch_id"], "completed_with_issues", error_summary="稿件结构熔断")
    store.record_event(
        batch["batch_id"],
        "batch_retry_blocked",
        novel_id=novel_id,
        severity="error",
        message="重试前完整性预检阻断：1 部失败作品仍有结构性 blocker。",
        payload={
            "reason": "重试前完整性预检阻断：1 部失败作品仍有结构性 blocker。",
            "blocked_novels": [
                {
                    "novel_id": novel_id,
                    "blocker_count": 1,
                    "repair_plan_target": f"/api/novels/{novel_id}/longform-repair-plan?long_serial_mode=true",
                    "issues": [
                        {
                            "code": "manuscript.low_progress_signal",
                            "evidence": secret_evidence,
                        }
                    ],
                }
            ],
            "content_included": False,
        },
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            return []

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    events = await generator.list_unified_task_events(
        novel_id=novel_id,
        task_type="generation-batch",
        event_type="batch_retry_blocked",
        limit=10,
    )
    event_payload = json.dumps(events, ensure_ascii=False)
    event = events["data"]["events"][0]

    assert event["event_type"] == "batch_retry_blocked"
    assert event["repair_summary"]["novel_id"] == novel_id
    assert event["repair_summary"]["blocker_count"] == 1
    assert event["repair_summary"]["issue_codes"] == ["manuscript.low_progress_signal"]
    assert event["repair_summary"]["repair_plan_target"].endswith(
        "/longform-repair-plan?long_serial_mode=true"
    )
    assert secret_evidence not in event_payload

    detail = await generator.get_task_snapshot_detail("batch_generation", batch["batch_id"])
    detail_payload = json.dumps(detail, ensure_ascii=False)
    retry_event = next(
        item
        for item in detail["data"]["detail"]["events"]
        if item["event_type"] == "batch_retry_blocked"
    )

    assert retry_event["repair_summary"]["repair_plan_target"].startswith("/api/")
    assert detail["data"]["safeguards"]["event_payload_returned"] is False
    assert secret_evidence not in detail_payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_monitoring_summary_flags_failures_and_recovery_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services.generation_task_store import GenerationTaskStore

    novel_id = str(uuid.uuid4())
    manuscript_text = "task monitor must not leak manuscript content"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Task Monitor Test", 3, 1000),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("chapter-monitor", novel_id, 1, "Monitor Chapter", manuscript_text, len(manuscript_text)),
    )
    db.execute_query(
        """INSERT INTO generation_tasks
           (id, novel_id, status, current_chapter, total_chapters,
            completed_chapters, failed_chapters, progress_percent,
            error_message, started_at, last_update_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "generation-monitor",
            novel_id,
            "running",
            1,
            3,
            "[]",
            "[1]",
            10,
            " ".join(["Bearer", "monitor-token"]),
            "2026-05-11T00:01:00Z",
            "2026-05-11T00:02:00Z",
            "2026-05-11T00:02:00Z",
        ),
    )
    store = GenerationTaskStore()
    store.record_event(
        "generation-monitor",
        "chapter_failed",
        novel_id=novel_id,
        severity="error",
        chapter_number=1,
        message=" ".join(["Bearer", "monitor-event-token"]),
        payload={"api_key": "should not be returned"},
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, completed_count, failed_count,
            skipped_count, llm_calls_performed, max_llm_calls, auto_apply,
            rerun_self_check, content_included, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', '-10 minutes'))""",
        (
            "rev-batch-monitor",
            novel_id,
            "running",
            2,
            1,
            0,
            0,
            2,
            4,
            1,
            1,
            0,
            "2026-05-11T00:00:00Z",
        ),
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            return [
                {
                    "task_id": "generation-monitor",
                    "novel_id": novel_id,
                    "status": "running",
                    "is_done": False,
                    "can_control": True,
                    "progress_percent": 20,
                    "current_chapter": 1,
                    "total_chapters": 3,
                    "completed_chapters": 0,
                    "failed_chapters": 1,
                    "failed_chapter_numbers": [1],
                    "is_stale": True,
                    "has_checkpoint": True,
                    "is_resumable": True,
                    "error_message": " ".join(["Bearer", "monitor-manager-token"]),
                    "last_update_at": "2026-05-11T00:02:00Z",
                    "lease": {
                        "leased": True,
                        "expires_at": "2026-05-11T00:20:00Z",
                    },
                    "lease_seconds": 120,
                    "config": {"api_key": "should not be returned"},
                }
            ]

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    response = await generator.get_task_monitoring_summary(novel_id=novel_id, limit=10, event_limit=10)
    payload = json.dumps(response, ensure_ascii=False)
    data = response["data"]

    assert response["success"] is True
    assert data["content_included"] is False
    assert data["health"]["level"] == "error"
    assert data["summary"]["total_tasks"] == 2
    assert data["summary"]["failed_tasks"] >= 1
    assert data["summary"]["stale_tasks"] >= 2
    assert data["summary"]["recoverable_tasks"] >= 2
    assert data["summary"]["leased_tasks"] >= 1
    assert data["summary"]["operator_action_tasks"] >= 1
    assert data["summary"]["error_events"] == 1
    assert data["attention_items"]
    assert data["attention_items"][0]["next_action_summary"]["action"] == "pause_for_repair"
    assert "暂停修复" in data["attention_items"][0]["reasons"]
    assert data["recent_problem_events"][0]["message"] == "[redacted-secret]"
    assert data["safeguards"]["event_payload_returned"] is False
    assert manuscript_text not in payload
    assert "monitor-token" not in payload
    assert "monitor-event-token" not in payload
    assert "monitor-manager-token" not in payload
    assert "should not be returned" not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_snapshot_detail_reports_generation_events_metadata_only(monkeypatch):
    from web.api.routes import generator

    class FakeTaskManager:
        async def get_task_status(self, task_id):
            assert task_id == "generation-detail"
            return {
                "task_id": task_id,
                "novel_id": "novel-detail",
                "status": "failed",
                "is_done": True,
                "can_control": False,
                "progress_percent": 60,
                "current_chapter": 3,
                "total_chapters": 5,
                "completed_chapters": 2,
                "failed_chapters": 1,
                "completed_chapter_numbers": [1, 2],
                "failed_chapter_numbers": [3],
                "error_message": " ".join(["Bearer", "detail-token"]),
                "config": {"api_key": "should not be returned"},
            }

        async def get_task_events(self, task_id, limit=20):
            assert task_id == "generation-detail"
            return {
                "task_id": task_id,
                "events": [
                    {
                        "id": "event-detail",
                        "event_type": "task_failed",
                        "severity": "error",
                        "chapter_number": 3,
                        "message": " ".join(["Bearer", "event-token"]),
                        "payload": {"api_key": "should not be returned"},
                        "created_at": "2026-05-11T00:00:00Z",
                    }
                ],
                "summary": {
                    "event_count": 1,
                    "error_count": 1,
                    "warning_count": 0,
                    "recent_events": [{"message": "should not be returned"}],
                },
                "content_included": False,
            }

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())

    response = await generator.get_task_snapshot_detail("generation", "generation-detail")
    payload = json.dumps(response, ensure_ascii=False)
    data = response["data"]

    assert response["success"] is True
    assert data["content_included"] is False
    assert data["task_type"] == "generation"
    assert data["snapshot"]["error_message"] == "[redacted-secret]"
    assert data["detail"]["events"][0]["message"] == "[redacted-secret]"
    assert data["detail"]["events"][0]["event_type"] == "task_failed"
    assert data["detail"]["event_summary"]["event_count"] == 1
    assert data["detail"]["failed_chapter_numbers"] == [3]
    assert data["safeguards"]["event_payload_returned"] is False
    assert "detail-token" not in payload
    assert "event-token" not in payload
    assert "should not be returned" not in payload


@pytest.mark.asyncio
async def test_operations_summary_aggregates_task_readiness_and_semantic_metadata_only(
    tmp_path,
    monkeypatch,
):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator
    from web.api.services import vector_search
    from web.api.services.narrative import go_no_go
    from web.api.services.narrative import prompt_preview
    from web.api.services.narrative import shadow_prompt_audit

    novel_id = str(uuid.uuid4())
    manuscript_text = "operations summary must not leak manuscript content"
    narrative_secret_text = "narrative context must not leak prompt text"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Operations Summary Test", 3, 1000),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("chapter-operations", novel_id, 1, "Ops Chapter", manuscript_text, len(manuscript_text)),
    )

    class FakeTaskManager:
        async def get_all_tasks(self):
            return [
                {
                    "task_id": "operations-generation",
                    "novel_id": novel_id,
                    "status": "failed",
                    "is_done": True,
                    "can_control": False,
                    "progress_percent": 33.3,
                    "current_chapter": 2,
                    "total_chapters": 3,
                    "completed_chapters": 1,
                    "failed_chapters": 1,
                    "completed_chapter_numbers": [1],
                    "failed_chapter_numbers": [2],
                    "error_message": " ".join(["Bearer", "operations-token"]),
                    "updated_at": "2026-05-11T00:15:00Z",
                    "config": {"api_key": "should not be returned"},
                }
            ]

    monkeypatch.setattr(generator, "task_manager", FakeTaskManager())
    monkeypatch.setattr(
        vector_search,
        "get_vector_diagnostics",
        lambda check_model=False: {
            "total_vectors": 38120,
            "semantic_search_ready": False,
            "degraded_to_keyword": True,
            "degrade_reason": "embedding model has not been runtime-checked",
            "runtime": {
                "model_status": "not_checked",
                "operator_action": "Install compatible optional dependencies.",
            },
        },
    )

    class FakeReadiness:
        ready = False
        decision = "blocked"
        summary = {
            "audit_count": 0,
            "chapter_count": 0,
            "avg_evidence_coverage": 0,
            "narrative_to_legacy_token_ratio": 0,
            "total_warnings": 0,
        }
        blockers = [{"code": "audit_count.low", "message": narrative_secret_text}]
        warnings = []

    class FakePromptPreview:
        readiness = FakeReadiness()
        enabled_for_generation = False
        summary = {
            "status": "blocked",
            "section_count": 0,
            "estimated_total_tokens": 0,
        }

    monkeypatch.setattr(
        prompt_preview,
        "build_prompt_assembly_preview",
        lambda novel_id: FakePromptPreview(),
    )

    class FakeSnapshot:
        id = "ngng-test"
        decision = "no_go"
        ready = False
        created_at = "2026-05-22T00:00:00Z"

    monkeypatch.setattr(
        go_no_go,
        "list_go_no_go_snapshots",
        lambda novel_id, limit=20: [FakeSnapshot()],
    )

    class FakeShadowAudit:
        id = "nspa-test"
        decision = "no_go"
        ready = False
        created_at = "2026-05-22T00:05:00Z"

    class FakeShadowTrend:
        audit_count = 2
        chapter_count = 2
        summary = {
            "avg_token_ratio": 0.72,
            "max_warning_count": 1,
            "latest_decision": "no_go",
            "latest_ready": False,
        }

    monkeypatch.setattr(
        shadow_prompt_audit,
        "get_latest_shadow_prompt_audit",
        lambda novel_id: FakeShadowAudit(),
    )
    monkeypatch.setattr(
        shadow_prompt_audit,
        "build_shadow_prompt_audit_trend",
        lambda novel_id, limit=50: FakeShadowTrend(),
    )

    response = await generator.get_operations_summary(novel_id=novel_id, limit=10, event_limit=10)
    payload = json.dumps(response, ensure_ascii=False)
    data = response["data"]
    action_codes = {action["code"] for action in data["manual_actions"]}

    assert response["success"] is True
    assert data["content_included"] is False
    assert data["health"]["level"] == "error"
    assert data["task_monitor"]["summary"]["failed_tasks"] == 1
    assert data["publish_readiness"]["status"] == "blocked"
    assert data["publish_readiness"]["content_included"] is False
    assert data["semantic_dependency_health"]["status"] == "degraded"
    assert data["semantic_dependency_health"]["total_vectors"] == 38120
    assert data["narrative_context"]["status"] == "blocked"
    assert data["narrative_context"]["content_included"] is False
    assert data["narrative_context"]["go_no_go"]["snapshot_saved"] is True
    assert data["narrative_context"]["go_no_go"]["export_ready"] is True
    assert data["narrative_context"]["go_no_go"]["latest_snapshot_id"] == "ngng-test"
    assert data["narrative_context"]["shadow_prompt_audit"]["audit_saved"] is True
    assert data["narrative_context"]["shadow_prompt_audit"]["export_ready"] is True
    assert data["narrative_context"]["shadow_prompt_audit"]["latest_audit_id"] == "nspa-test"
    assert data["narrative_context"]["shadow_prompt_audit"]["audit_count"] == 2
    assert data["narrative_context"]["shadow_prompt_audit"]["chapter_count"] == 2
    assert data["narrative_context"]["shadow_prompt_audit"]["content_included"] is False
    assert data["summary"]["narrative_context_status"] == "blocked"
    assert data["summary"]["narrative_go_no_go_saved"] is True
    assert data["summary"]["narrative_shadow_prompt_audit_saved"] is True
    assert data["summary"]["manual_action_count"] >= 4
    assert "inspect_background_tasks" in action_codes
    assert "review_publish_readiness" in action_codes
    assert "repair_semantic_retrieval_dependencies" in action_codes
    assert "review_narrative_context_readiness" in action_codes
    assert data["safeguards"]["metadata_only"] is True
    assert manuscript_text not in payload
    assert narrative_secret_text not in payload
    assert "operations-token" not in payload
    assert "should not be returned" not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_snapshot_detail_reports_revision_batch_items_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import generator

    novel_id = str(uuid.uuid4())
    manuscript_text = "revision detail must not leak chapter content"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "Revision Detail Test", 2, 1000),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("chapter-detail", novel_id, 1, "Chapter Detail", manuscript_text, len(manuscript_text)),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, completed_count, failed_count,
            skipped_count, llm_calls_performed, max_llm_calls, auto_apply,
            rerun_self_check, content_included, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-batch-detail",
            novel_id,
            "completed_with_issues",
            2,
            1,
            1,
            0,
            2,
            4,
            1,
            1,
            0,
            "2026-05-11T00:00:00Z",
            "2026-05-11T00:10:00Z",
        ),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_batch_items
           (id, batch_id, novel_id, chapter_id, chapter_number, title,
            status_before, execution_status, revision_id, overall_score_before,
            overall_score_after, overall_rating_after, error)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "rev-batch-item-detail",
            "rev-batch-detail",
            novel_id,
            "chapter-detail",
            1,
            "Chapter Detail",
            "low_score",
            "failed",
            "",
            62,
            None,
            "",
            " ".join(["Bearer", "revision-token"]),
        ),
    )

    response = await generator.get_task_snapshot_detail(
        "low_score_revision_batch",
        "rev-batch-detail",
    )
    payload = json.dumps(response, ensure_ascii=False)
    data = response["data"]

    assert response["success"] is True
    assert data["task_type"] == "low_score_revision_batch"
    assert data["content_included"] is False
    assert data["detail"]["summary"]["failed_count"] == 1
    assert data["detail"]["items"][0]["chapter_number"] == 1
    assert data["detail"]["items"][0]["execution_status"] == "failed"
    assert data["detail"]["items"][0]["error"] == "[redacted-secret]"
    assert data["detail"]["items"][0]["content_included"] is False
    assert data["safeguards"]["draft_content_returned"] is False
    assert manuscript_text not in payload
    assert "revision-token" not in payload

    _reset_db_connection(db)
