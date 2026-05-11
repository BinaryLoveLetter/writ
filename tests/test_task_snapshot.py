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
    assert generation["summary"]["completed_chapter_numbers"] == [1]
    assert generation["summary"]["checkpoint_completed_chapters"] == 1
    assert generation["error_message"] == "[redacted-secret]"
    assert "config" not in generation
    assert "recent_events" not in generation

    revision_batch = by_type["low_score_revision_batch"]
    assert revision_batch["task_id"] == "rev-batch-snapshot"
    assert revision_batch["controls"]["can_retry"] is True
    assert revision_batch["summary"]["pending_count"] == 0
    assert revision_batch["content_included"] is False

    assert manuscript_text not in payload
    assert "route-token" not in payload
    assert "should not be returned" not in payload

    _reset_db_connection(db)
