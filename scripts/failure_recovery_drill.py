"""Run an offline metadata-only task recovery drill.

The drill creates an isolated SQLite database, seeds recoverable generation and
low-score revision batch states, then verifies the existing task snapshot,
monitoring, event timeline, checkpoint, lease, and revision-batch recovery
paths. It never calls an LLM provider and never writes manuscript content to the
report.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_timestamp(delta_seconds: int = 0) -> str:
    return (_utc_now() + timedelta(seconds=delta_seconds)).isoformat().replace("+00:00", "Z")


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _reset_db_connection(db_module: Any) -> None:
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


@contextmanager
def _isolated_database(db_dir: Path):
    import web.database as db

    old_paths = (db.DB_DIR, db.DB_PATH, db.BACKUP_DIR, db.REF_TEXT_DIR)
    _reset_db_connection(db)
    db.DB_DIR = db_dir
    db.DB_PATH = db_dir / "novel_writer.db"
    db.BACKUP_DIR = db_dir / "backups"
    db.REF_TEXT_DIR = db_dir / "reference_texts"
    db.init_db()
    try:
        yield db
    finally:
        _reset_db_connection(db)
        db.DB_DIR, db.DB_PATH, db.BACKUP_DIR, db.REF_TEXT_DIR = old_paths
        _reset_db_connection(db)


def _insert_novel(db: Any) -> str:
    novel_id = f"recovery-novel-{uuid4().hex[:8]}"
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "故障恢复演练",
            "RecoveryDrill",
            "玄幻",
            "metadata-only recovery drill fixture",
            3,
            1000,
            "严格模式",
        ),
    )
    return novel_id


def _insert_low_score_chapter(db: Any, novel_id: str) -> None:
    chapter_id = f"recovery-chapter-{uuid4().hex[:8]}"
    content = "这段正文只存在于临时数据库，不能出现在恢复演练报告中。"
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (chapter_id, novel_id, 1, "第1章", content, len(content)),
    )
    db.execute_query(
        """INSERT INTO chapter_self_checks
           (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (
            f"recovery-check-{uuid4().hex[:8]}",
            novel_id,
            1,
            json.dumps({"overall_score": 42, "overall_rating": "FAIL"}, ensure_ascii=False),
            "bad",
        ),
    )


def _seed_generation_failure(db: Any, workspace: Path, novel_id: str):
    from web.api.services.generation_task_store import GenerationTaskStore
    from web.api.services.novel_generator import CheckpointManager, GenerationConfig, TaskProgress, TaskStatus
    from web.api.services.task_manager import BackgroundTaskManager, TASK_STALE_AFTER_SECONDS

    task_id = f"recovery-generation-{uuid4().hex[:8]}"
    old_time = _utc_now() - timedelta(seconds=TASK_STALE_AFTER_SECONDS + 120)
    config = GenerationConfig(
        novel_id=novel_id,
        total_chapters=3,
        chapter_length=1000,
        sequential_generation=True,
        checkpoint_interval=1,
    )
    progress = TaskProgress(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        current_chapter=2,
        total_chapters=3,
        completed_chapters=[1],
        failed_chapters=[],
        progress_percent=33.3,
        started_at=old_time - timedelta(minutes=5),
        last_update_at=old_time,
    )
    store = GenerationTaskStore()
    store.upsert_task_snapshot(task_id, config, progress)
    for index in range(5):
        store.record_event(
            task_id,
            "task_recovery_probe",
            novel_id=novel_id,
            severity="warning" if index == 0 else "info",
            chapter_number=1 if index == 0 else None,
            message="Recovery drill metadata event",
            payload={"probe": index, "secret_token": "should be redacted"},
        )

    checkpoint_manager = CheckpointManager(str(workspace / "checkpoints"))
    checkpoint_manager.save_checkpoint(
        task_id,
        progress,
        {"novel_id": novel_id, "config": config.model_dump(mode="json")},
    )

    manager = BackgroundTaskManager()
    manager._checkpoint_manager = checkpoint_manager
    return manager, task_id


async def _run_failed_chapter_retry_drill(db: Any, workspace: Path, novel_id: str) -> dict[str, Any]:
    from web.api.routes.generator import _normalize_chapter_numbers
    from web.api.services import task_manager as task_manager_module
    from web.api.services.novel_generator import CheckpointManager, GenerationConfig, TaskProgress, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    task_id = f"retry-generation-{uuid4().hex[:8]}"
    config = GenerationConfig(
        novel_id=novel_id,
        total_chapters=3,
        chapter_length=1000,
        sequential_generation=True,
        checkpoint_interval=1,
        auto_retry=False,
    )
    checkpoint_progress = TaskProgress(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        current_chapter=2,
        total_chapters=3,
        completed_chapters=[1],
        failed_chapters=[2],
        progress_percent=33.3,
        started_at=_utc_now() - timedelta(minutes=10),
        last_update_at=_utc_now() - timedelta(minutes=5),
    )
    checkpoint_manager = CheckpointManager(str(workspace / "retry_checkpoints"))
    checkpoint_manager.save_checkpoint(
        task_id,
        checkpoint_progress,
        {"novel_id": novel_id, "config": config.model_dump(mode="json")},
    )
    checkpoint = checkpoint_manager.load_checkpoint(task_id)
    _assert(checkpoint is not None, "failed-chapter retry checkpoint was not saved")

    progress_data = checkpoint.get("progress", {})
    completed = _normalize_chapter_numbers(progress_data.get("completed_chapters"))
    failed = _normalize_chapter_numbers(progress_data.get("failed_chapters"))
    completed_set = set(completed)
    resume_from = next(
        chapter_number for chapter_number in range(1, config.total_chapters + 1)
        if chapter_number not in completed_set
    )

    attempted_chapters: list[int] = []

    class FakeRetryEngine:
        def __init__(self, generation_config: GenerationConfig):
            self.config = generation_config
            self.quality_results = {}

        async def generate_single_chapter(self, chapter_number: int, novel_id: str):
            _assert(novel_id == self.config.novel_id, "retry drill used the wrong novel")
            attempted_chapters.append(chapter_number)
            return {"chapter_number": chapter_number, "metadata_only": True}

        def get_statistics(self):
            return {
                "attempted_chapters": list(attempted_chapters),
                "metadata_only": True,
            }

    original_engine = task_manager_module.ChapterGenerationEngine
    task_manager_module.ChapterGenerationEngine = FakeRetryEngine
    manager = BackgroundTaskManager()
    manager._checkpoint_manager = checkpoint_manager
    saved_reports: list[dict[str, Any]] = []

    async def fake_save_generation_report(report_task_id: str, report: dict[str, Any]):
        saved_reports.append(
            {
                "task_id": report_task_id,
                "success": bool(report.get("success")),
                "chapters_generated": int(report.get("chapters_generated") or 0),
                "chapters_failed": int(report.get("chapters_failed") or 0),
            }
        )

    manager._save_generation_report = fake_save_generation_report
    manager._save_checkpoint_sync = lambda *_args, **_kwargs: None

    try:
        await manager.start_full_novel_generation(
            config,
            task_id=task_id,
            start_chapter=resume_from,
            initial_completed_chapters=completed,
            initial_failed_chapters=failed,
        )
        await manager._tasks[task_id]
        status = await manager.get_task_status(task_id)
        events = await manager.get_task_events(task_id, limit=50)
    finally:
        task_manager_module.ChapterGenerationEngine = original_engine

    completed_after = status["completed_chapter_numbers"]
    failed_after = status["failed_chapter_numbers"]
    chapter_completed_events = sorted(
        event["chapter_number"]
        for event in events["events"]
        if event.get("event_type") == "chapter_completed"
    )
    _assert(resume_from == 2, "retry drill did not resume from the failed chapter")
    _assert(attempted_chapters == [2, 3], "retry drill did not regenerate the failed chapter and remaining chapter")
    _assert(completed_after == [1, 2, 3], "retry drill did not complete all chapters")
    _assert(failed_after == [], "retry drill did not clear failed chapters")
    _assert(status["status"] == TaskStatus.COMPLETED.value, "retry drill task did not complete")
    _assert(chapter_completed_events == [2, 3], "retry drill did not record completed retry events")

    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)
        progress_tracker._callbacks.pop(task_id, None)

    return {
        "task_id": task_id,
        "resumed_from_chapter": resume_from,
        "initial_completed_chapters": completed,
        "initial_failed_chapters": failed,
        "attempted_chapters": attempted_chapters,
        "completed_chapter_numbers": completed_after,
        "failed_chapter_numbers": failed_after,
        "failure_cleared": failed_after == [] and 2 in completed_after,
        "status_after": status["status"],
        "chapter_completed_events": chapter_completed_events,
        "checkpoint_removed_after_success": checkpoint_manager.load_checkpoint(task_id) is None,
        "generation_report": saved_reports[0] if saved_reports else {},
        "content_included": False,
    }


async def _seed_and_recover_revision_batch(db: Any, novel_id: str) -> dict[str, Any]:
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    prepared = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    batch_id = prepared["batch_id"]
    item = db.fetch_one(
        "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ?",
        (batch_id,),
    )
    stale_time = _utc_timestamp(-chapter_self_check_plan.REVISION_BATCH_STALE_AFTER_SECONDS - 120)
    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'running', updated_at = ?, lease_owner = '', lease_expires_at = ''
           WHERE id = ?""",
        (stale_time, batch_id),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = ?
           WHERE id = ?""",
        (stale_time, item["id"]),
    )

    before = chapter_self_check_plan.get_low_score_revision_batch(batch_id)
    run_calls: list[str] = []
    original_run = chapter_self_check_plan.run_prepared_low_score_revision_batch

    async def fake_run_prepared(batch_id_arg: str, *, lease_owner: str | None = None):
        run_calls.append(batch_id_arg)
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id_arg)

    chapter_self_check_plan.run_prepared_low_score_revision_batch = fake_run_prepared
    try:
        worker = RevisionBatchWorker()
        recovered = await worker.recover_pending_batches(limit=5)
        await worker.wait_for_idle()
    finally:
        chapter_self_check_plan.run_prepared_low_score_revision_batch = original_run

    after = chapter_self_check_plan.get_low_score_revision_batch(batch_id)
    item_statuses = [item["execution_status"] for item in after["results"]]
    return {
        "batch_id": batch_id,
        "recoverable_before": bool(before["recoverable"]),
        "recovered": batch_id in recovered,
        "worker_run_calls": len(run_calls),
        "status_after": after["status"],
        "recoverable_after": bool(after["recoverable"]),
        "item_statuses_after": item_statuses,
        "lease_after": after["lease"],
    }


async def _run_drill(workspace: Path, output: Path | None = None, keep_data: bool = False) -> dict[str, Any]:
    workspace = workspace.resolve()
    db_dir = workspace / "data"
    with _isolated_database(db_dir) as db:
        from web.api.services.task_snapshot import (
            build_task_monitoring_summary,
            build_task_snapshot_index,
            build_unified_task_events,
        )

        novel_id = _insert_novel(db)
        _insert_low_score_chapter(db, novel_id)
        manager, task_id = _seed_generation_failure(db, workspace, novel_id)
        revision = await _seed_and_recover_revision_batch(db, novel_id)
        failed_chapter_retry = await _run_failed_chapter_retry_drill(db, workspace, novel_id)

        snapshots = await build_task_snapshot_index(manager, novel_id=novel_id, limit=10)
        monitor = await build_task_monitoring_summary(manager, novel_id=novel_id, limit=10, event_limit=10)
        events = await build_unified_task_events(
            manager,
            novel_id=novel_id,
            limit=3,
            offset=0,
            time_range="24h",
        )

        generation_snapshot = next(
            item for item in snapshots["items"]
            if item["task_type"] == "generation" and item["task_id"] == task_id
        )
        _assert(generation_snapshot["summary"]["is_stale"] is True, "generation task was not marked stale")
        _assert(generation_snapshot["summary"]["has_checkpoint"] is True, "generation checkpoint was not detected")
        _assert(generation_snapshot["summary"]["is_resumable"] is True, "generation task was not resumable")
        _assert(revision["recoverable_before"] is True, "revision batch was not recoverable before worker recovery")
        _assert(revision["recovered"] is True, "revision batch worker did not schedule recovery")
        _assert(revision["status_after"] == "pending", "revision batch was not reset to pending")
        _assert(revision["item_statuses_after"] == ["pending"], "revision batch item was not reset")
        _assert(revision["lease_after"]["leased"] is False, "revision batch lease was not released")
        _assert(failed_chapter_retry["failure_cleared"] is True, "failed chapter retry did not clear failed state")
        _assert(monitor["summary"]["stale_tasks"] >= 1, "monitor summary did not flag stale tasks")
        _assert(monitor["summary"]["recoverable_tasks"] >= 1, "monitor summary did not flag recoverable tasks")
        _assert(events["pagination"]["total_count"] > events["pagination"]["returned_count"], "event pagination was not exercised")
        _assert(events["content_included"] is False, "event payload included content")

        result = {
            "generated_at": _utc_timestamp(),
            "drill": "failure_recovery",
            "llm_calls": False,
            "content_included": False,
            "novel_id": novel_id,
            "generation": {
                "task_id": task_id,
                "status": generation_snapshot["status"],
                "is_stale": generation_snapshot["summary"]["is_stale"],
                "has_checkpoint": generation_snapshot["summary"]["has_checkpoint"],
                "is_resumable": generation_snapshot["summary"]["is_resumable"],
                "checkpoint_completed_chapters": generation_snapshot["summary"]["checkpoint_completed_chapters"],
                "checkpoint_total_chapters": generation_snapshot["summary"]["checkpoint_total_chapters"],
            },
            "revision_batch": revision,
            "failed_chapter_retry": failed_chapter_retry,
            "monitor": {
                "health_level": monitor["health"]["level"],
                "stale_tasks": monitor["summary"]["stale_tasks"],
                "recoverable_tasks": monitor["summary"]["recoverable_tasks"],
                "attention_items": len(monitor["attention_items"]),
            },
            "events": {
                "returned_count": events["pagination"]["returned_count"],
                "total_count": events["pagination"]["total_count"],
                "has_more": events["pagination"]["has_more"],
                "time_range": events["filters"]["time_range"],
            },
            "safeguards": {
                "metadata_only": True,
                "uses_isolated_database": True,
                "manuscript_content_returned": False,
                "raw_self_check_returned": False,
                "event_payload_returned": False,
                "secrets_recorded": False,
            },
        }

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not keep_data:
        shutil.rmtree(workspace, ignore_errors=True)
    return result


def run_recovery_drill(
    *,
    workspace: Path | str | None = None,
    output: Path | str | None = None,
    keep_data: bool = False,
) -> dict[str, Any]:
    workspace_path = Path(workspace) if workspace else ROOT / ".tmp" / f"failure_recovery_drill_{uuid4().hex[:8]}"
    output_path = Path(output) if output else None
    return asyncio.run(_run_drill(workspace_path, output=output_path, keep_data=keep_data))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run an offline metadata-only failure recovery drill.")
    parser.add_argument("--workspace", help="Temporary drill workspace. Defaults to a unique .tmp directory.")
    parser.add_argument("--output", default=".tmp/failure_recovery_drill_report.json", help="Stats-only JSON report path.")
    parser.add_argument("--keep-data", action="store_true", help="Keep the isolated drill database for inspection.")
    args = parser.parse_args(argv)

    result = run_recovery_drill(
        workspace=args.workspace,
        output=args.output,
        keep_data=args.keep_data,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
