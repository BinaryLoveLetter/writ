import asyncio
import json
from datetime import datetime, timedelta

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


@pytest.fixture(autouse=True)
def isolated_generation_task_db(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    yield
    _reset_db_connection(db)


def test_normalize_chapter_numbers_supports_legacy_counts_and_lists():
    from web.api.routes.generator import _normalize_chapter_numbers

    assert _normalize_chapter_numbers(3) == [1, 2, 3]
    assert _normalize_chapter_numbers([3, "1", 3, 0, "bad", 2]) == [1, 2, 3]
    assert _normalize_chapter_numbers(None) == []


@pytest.mark.asyncio
async def test_resume_from_checkpoint_uses_first_missing_chapter(monkeypatch):
    from web.api.routes import generator
    from web.api.services import novel_generator

    captured = {}

    class FakeCheckpointManager:
        def load_checkpoint(self, task_id):
            assert task_id == "task-1"
            return {
                "task_id": task_id,
                "progress": {
                    "completed_chapters": [1, 3],
                    "failed_chapters": [2],
                    "total_chapters": 5,
                },
                "context": {
                    "novel_id": "novel-1",
                    "config": {
                        "novel_id": "novel-1",
                        "total_chapters": 5,
                        "chapter_length": 1500,
                        "max_concurrent": 2,
                        "sequential_generation": False,
                        "chapter_timeout_seconds": 1200,
                    },
                },
            }

    async def fake_start(config, **kwargs):
        captured["config"] = config
        captured["kwargs"] = kwargs
        return kwargs["task_id"]

    monkeypatch.setattr(novel_generator, "CheckpointManager", FakeCheckpointManager)
    monkeypatch.setattr(generator.task_manager, "start_full_novel_generation", fake_start)

    response = await generator.resume_from_checkpoint("task-1")

    assert response["success"] is True
    assert response["data"]["task_id"] == "task-1"
    assert response["data"]["resumed_from_chapter"] == 2
    assert captured["config"].novel_id == "novel-1"
    assert captured["config"].total_chapters == 5
    assert captured["config"].chapter_length == 1500
    assert captured["config"].max_concurrent == 2
    assert captured["config"].sequential_generation is False
    assert captured["config"].chapter_timeout_seconds == 1200
    assert captured["kwargs"] == {
        "task_id": "task-1",
        "start_chapter": 2,
        "initial_completed_chapters": [1, 3],
        "initial_failed_chapters": [2],
    }


@pytest.mark.asyncio
async def test_start_generation_accepts_chapter_timeout(monkeypatch):
    from web.api.routes import generator

    captured = {}

    async def fake_start(config):
        captured["config"] = config
        return "task-timeout"

    monkeypatch.setattr(generator.task_manager, "start_full_novel_generation", fake_start)

    response = await generator.start_full_novel_generation(
        generator.StartGenerationRequest(
            novel_id="novel-1",
            total_chapters=2,
            chapter_length=1200,
            strict_publish_gate=True,
            chapter_timeout_seconds=1200,
        )
    )

    assert response["success"] is True
    assert response["data"]["task_id"] == "task-timeout"
    assert captured["config"].chapter_timeout_seconds == 1200
    assert captured["config"].strict_publish_gate is True


@pytest.mark.asyncio
async def test_start_generation_long_serial_mode_allows_large_chapter_count(monkeypatch):
    from web.api.routes import generator

    captured = {}

    async def fake_start(config):
        captured["config"] = config
        return "task-long-serial"

    monkeypatch.setattr(generator.task_manager, "start_full_novel_generation", fake_start)

    response = await generator.start_full_novel_generation(
        generator.StartGenerationRequest(
            novel_id="novel-1",
            total_chapters=3334,
            chapter_length=3000,
            long_serial_mode=True,
            sequential_generation=False,
        )
    )

    assert response["success"] is True
    assert captured["config"].long_serial_mode is True
    assert captured["config"].total_chapters == 3334
    assert captured["config"].sequential_generation is True


@pytest.mark.asyncio
async def test_start_generation_rejects_large_chapter_count_without_long_serial_mode():
    from fastapi import HTTPException
    from web.api.routes import generator

    with pytest.raises(HTTPException) as exc:
        await generator.start_full_novel_generation(
            generator.StartGenerationRequest(
                novel_id="novel-1",
                total_chapters=1001,
                chapter_length=3000,
            )
        )

    assert exc.value.status_code == 400
    assert "1-1000" in exc.value.detail


@pytest.mark.asyncio
async def test_progress_moves_chapter_from_failed_to_completed():
    from web.api.services.novel_generator import TaskStatus, progress_tracker

    task_id = "progress-retry-test"
    await progress_tracker.create_progress(task_id, 3)
    await progress_tracker.update_progress(task_id, 1, status=TaskStatus.RUNNING)
    await progress_tracker.update_progress(task_id, 2, chapter_failed=2)
    await progress_tracker.update_progress(task_id, 2, chapter_completed=2)

    progress = await progress_tracker.get_progress(task_id)
    assert progress.completed_chapters == [2]
    assert progress.failed_chapters == []


@pytest.mark.asyncio
async def test_cancelled_generation_saves_checkpoint(monkeypatch):
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    manager = BackgroundTaskManager()
    saved = {}
    task_id = "cancel-checkpoint-test"
    config = GenerationConfig(
        novel_id="novel-1",
        total_chapters=2,
        chapter_length=1000,
        sequential_generation=True,
        checkpoint_interval=1,
    )

    class FakeEngine:
        def __init__(self, config):
            self.config = config
            self.quality_results = {}

        async def generate_single_chapter(self, chapter_number, novel_id):
            await progress_tracker.update_progress(
                task_id,
                current_chapter=chapter_number,
                chapter_completed=chapter_number,
            )
            await asyncio.sleep(30)

        def get_statistics(self):
            return {"fake": True}

    def fake_save_checkpoint(saved_task_id, progress, context):
        saved["task_id"] = saved_task_id
        saved["progress"] = progress
        saved["context"] = context

    monkeypatch.setattr("web.api.services.task_manager.ChapterGenerationEngine", FakeEngine)
    monkeypatch.setattr(manager._checkpoint_manager, "save_checkpoint", fake_save_checkpoint)

    await manager.start_full_novel_generation(config, task_id=task_id)

    for _ in range(50):
        progress = await progress_tracker.get_progress(task_id)
        if progress and progress.completed_chapters:
            break
        await asyncio.sleep(0.01)

    assert await manager.cancel_task(task_id) is True

    running_status = await manager.get_task_status(task_id)
    assert running_status["lease"]["leased"] is True
    assert running_status["lease"]["expires_at"]

    task = manager._tasks[task_id]
    try:
        await task
    except asyncio.CancelledError:
        pass

    released_status = await manager.get_task_status(task_id)
    assert released_status["lease"]["leased"] is False

    progress = await progress_tracker.get_progress(task_id)
    assert progress.status == TaskStatus.CANCELLED
    assert saved["task_id"] == task_id
    assert saved["progress"].completed_chapters == [1]
    assert saved["context"]["novel_id"] == "novel-1"
    assert saved["context"]["config"]["checkpoint_interval"] == 1


def test_checkpoint_interval_config_defaults_and_accepts_one():
    from web.api.services.novel_generator import GenerationConfig
    from web.api.services.task_manager import BackgroundTaskManager

    default_config = GenerationConfig(novel_id="novel-1", total_chapters=2)
    assert default_config.checkpoint_interval == 5
    assert default_config.chapter_timeout_seconds == 600

    fast_config = GenerationConfig(novel_id="novel-1", total_chapters=2, checkpoint_interval=1)
    assert BackgroundTaskManager._should_save_checkpoint(1, fast_config) is True
    assert BackgroundTaskManager._should_save_checkpoint(2, fast_config) is True

    slow_provider_config = GenerationConfig(
        novel_id="novel-1",
        total_chapters=2,
        chapter_timeout_seconds=1200,
    )
    assert slow_provider_config.chapter_timeout_seconds == 1200


@pytest.mark.asyncio
async def test_configured_chapter_timeout_marks_failed_chapter(monkeypatch):
    import web.database as db
    from web.api.services.novel_generator import GenerationConfig, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    manager = BackgroundTaskManager()
    task_id = "configured-timeout-test"
    saved_checkpoints = []
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        ("novel-timeout", "Timeout Test Novel", 1, 1000),
    )
    config = GenerationConfig(
        novel_id="novel-timeout",
        total_chapters=1,
        chapter_length=1000,
        sequential_generation=True,
        checkpoint_interval=1,
        chapter_timeout_seconds=600,
    )

    class SlowEngine:
        def __init__(self, config):
            self.config = config
            self.quality_results = {}

        async def generate_single_chapter(self, chapter_number, novel_id):
            await asyncio.sleep(30)

        def get_statistics(self):
            return {"fake": True}

    def fake_save_checkpoint(saved_task_id, progress, context):
        saved_checkpoints.append({
            "task_id": saved_task_id,
            "saved_at": datetime.now().isoformat(),
            "progress": progress.model_dump(mode="json"),
            "context": context,
        })

    monkeypatch.setattr("web.api.services.task_manager.ChapterGenerationEngine", SlowEngine)
    monkeypatch.setattr(manager._checkpoint_manager, "save_checkpoint", fake_save_checkpoint)
    monkeypatch.setattr(
        manager._checkpoint_manager,
        "load_checkpoint",
        lambda _task_id: saved_checkpoints[-1] if saved_checkpoints else None,
    )
    monkeypatch.setattr(
        BackgroundTaskManager,
        "_chapter_timeout_seconds",
        staticmethod(lambda _config: 0.01),
    )

    await manager.start_full_novel_generation(config, task_id=task_id)
    await manager._tasks[task_id]

    status = await manager.get_task_status(task_id)
    assert status["status"] == "completed_with_issues"
    assert status["failed_chapter_numbers"] == [1]
    assert status["is_done"] is True
    assert status["is_resumable"] is True

    events = await manager.get_task_events(task_id, limit=10)
    failed_events = [event for event in events["events"] if event["event_type"] == "chapter_failed"]
    completed_with_issues_events = [
        event for event in events["events"]
        if event["event_type"] == "task_completed_with_issues"
    ]
    assert failed_events
    assert failed_events[0]["payload"]["error_category"] == "timeout_or_empty_result"
    assert failed_events[0]["payload"]["chapter_timeout_seconds"] == 0.01
    assert completed_with_issues_events
    assert completed_with_issues_events[0]["severity"] == "warning"

    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)
        progress_tracker._callbacks.pop(task_id, None)


@pytest.mark.asyncio
async def test_generation_with_failed_middle_chapter_keeps_checkpoint_and_retry_status(monkeypatch):
    import web.database as db
    from web.api.services.novel_generator import GenerationConfig, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    manager = BackgroundTaskManager()
    task_id = "failed-middle-chapter-test"
    saved_checkpoints = []
    saved_reports = []
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        ("novel-middle-failure", "Middle Failure Test Novel", 5, 1000),
    )
    config = GenerationConfig(
        novel_id="novel-middle-failure",
        total_chapters=5,
        chapter_length=1000,
        sequential_generation=True,
        checkpoint_interval=1,
    )

    class MostlySuccessfulEngine:
        def __init__(self, config):
            self.config = config
            self.quality_results = {}

        async def generate_single_chapter(self, chapter_number, novel_id):
            if chapter_number == 3:
                return None
            return {"chapter_number": chapter_number, "metadata_only": True}

        def get_statistics(self):
            return {"fake": True}

    def fake_save_checkpoint(saved_task_id, progress, context):
        saved_checkpoints.append({
            "task_id": saved_task_id,
            "saved_at": datetime.now().isoformat(),
            "status": progress.status.value,
            "completed": list(progress.completed_chapters),
            "failed": list(progress.failed_chapters),
            "progress": progress.model_dump(mode="json"),
            "context": context,
        })

    async def fake_save_generation_report(saved_task_id, report):
        saved_reports.append({"task_id": saved_task_id, **report})

    monkeypatch.setattr("web.api.services.task_manager.ChapterGenerationEngine", MostlySuccessfulEngine)
    monkeypatch.setattr(manager._checkpoint_manager, "save_checkpoint", fake_save_checkpoint)
    monkeypatch.setattr(
        manager._checkpoint_manager,
        "load_checkpoint",
        lambda _task_id: saved_checkpoints[-1] if saved_checkpoints else None,
    )
    monkeypatch.setattr(manager._checkpoint_manager, "delete_checkpoint", lambda _task_id: pytest.fail("checkpoint should be retained"))
    manager._save_generation_report = fake_save_generation_report

    await manager.start_full_novel_generation(config, task_id=task_id)
    await manager._tasks[task_id]

    status = await manager.get_task_status(task_id)
    assert status["status"] == "completed_with_issues"
    assert status["completed_chapter_numbers"] == [1, 2, 4, 5]
    assert status["failed_chapter_numbers"] == [3]
    assert status["is_done"] is True
    assert status["is_resumable"] is True
    assert saved_checkpoints[-1]["status"] == "completed_with_issues"
    assert saved_checkpoints[-1]["completed"] == [1, 2, 4, 5]
    assert saved_checkpoints[-1]["failed"] == [3]
    assert saved_reports[-1]["success"] is False
    assert saved_reports[-1]["status"] == "completed_with_issues"
    assert saved_reports[-1]["chapters_generated"] == 4
    assert saved_reports[-1]["chapters_failed"] == 1

    events = await manager.get_task_events(task_id, limit=20)
    issue_events = [event for event in events["events"] if event["event_type"] == "task_completed_with_issues"]
    assert issue_events
    assert issue_events[0]["payload"]["failed_chapter_numbers"] == [3]

    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)
        progress_tracker._callbacks.pop(task_id, None)


@pytest.mark.asyncio
async def test_list_checkpoints_includes_checkpoint_novel_id(tmp_path, monkeypatch):
    from web.api.routes import generator

    checkpoint_dir = tmp_path / "data" / "checkpoints"
    checkpoint_dir.mkdir(parents=True)
    checkpoint_file = checkpoint_dir / "task-1.json"
    checkpoint_file.write_text(
        json.dumps({
            "task_id": "task-1",
            "saved_at": "2026-05-10T10:00:00",
            "progress": {
                "completed_chapters": [1, 2],
                "total_chapters": 5,
                "status": "cancelled",
            },
            "context": {
                "novel_id": "novel-1",
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    response = await generator.list_checkpoints()

    assert response["data"][0]["task_id"] == "task-1"
    assert response["data"][0]["novel_id"] == "novel-1"
    assert response["data"][0]["completed_chapters"] == 2


@pytest.mark.asyncio
async def test_list_checkpoints_skips_partial_json_files(tmp_path, monkeypatch):
    from web.api.routes import generator

    checkpoint_dir = tmp_path / "data" / "checkpoints"
    checkpoint_dir.mkdir(parents=True)
    (checkpoint_dir / "partial.json").write_text('{"task_id": ', encoding="utf-8")
    (checkpoint_dir / "task-valid.json").write_text(
        json.dumps({
            "task_id": "task-valid",
            "saved_at": "2026-05-10T10:00:00",
            "progress": {
                "completed_chapters": [1],
                "total_chapters": 3,
                "status": "cancelled",
            },
            "context": {
                "novel_id": "novel-valid",
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    response = await generator.list_checkpoints()

    assert [checkpoint["task_id"] for checkpoint in response["data"]] == ["task-valid"]


def test_checkpoint_manager_writes_checkpoint_atomically(tmp_path):
    from web.api.services.novel_generator import CheckpointManager, TaskProgress, TaskStatus

    checkpoint_dir = tmp_path / "checkpoints"
    progress = TaskProgress(task_id="task-atomic", status=TaskStatus.CANCELLED, total_chapters=2)
    progress.completed_chapters = [1]

    manager = CheckpointManager(str(checkpoint_dir))
    manager.save_checkpoint("task-atomic", progress, {"novel_id": "novel-atomic"})

    checkpoint_path = checkpoint_dir / "task-atomic.json"
    payload = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    assert payload["task_id"] == "task-atomic"
    assert payload["context"]["novel_id"] == "novel-atomic"
    assert list(checkpoint_dir.glob("*.tmp")) == []


@pytest.mark.asyncio
async def test_pause_and_resume_update_reported_task_status():
    from web.api.services.novel_generator import TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    manager = BackgroundTaskManager()
    task_id = "pause-status-test"
    await progress_tracker.create_progress(task_id, 2)
    await progress_tracker.update_progress(task_id, 0, status=TaskStatus.RUNNING)
    manager._pause_events[task_id] = asyncio.Event()
    manager._pause_events[task_id].set()
    manager._tasks[task_id] = asyncio.create_task(asyncio.sleep(30))

    try:
        assert await manager.pause_task(task_id) is True
        paused_status = await manager.get_task_status(task_id)
        assert paused_status["status"] == "paused"
        assert paused_status["completed_chapter_numbers"] == []
        assert paused_status["failed_chapter_numbers"] == []
        assert manager._pause_events[task_id].is_set() is False

        assert await manager.resume_task(task_id) is True
        resumed_status = await manager.get_task_status(task_id)
        assert resumed_status["status"] == "running"
        assert manager._pause_events[task_id].is_set() is True
    finally:
        manager._tasks[task_id].cancel()
        try:
            await manager._tasks[task_id]
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_task_list_reports_progress_status_snapshot():
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    manager = BackgroundTaskManager()
    task_id = "task-list-status-test"
    await progress_tracker.create_progress(task_id, 4)
    await progress_tracker.update_progress(task_id, 2, status=TaskStatus.PAUSED, chapter_completed=1)
    await progress_tracker.update_progress(task_id, 2, chapter_failed=2)
    manager._tasks[task_id] = asyncio.create_task(asyncio.sleep(30))
    manager._task_configs[task_id] = GenerationConfig(novel_id="novel-1", total_chapters=4)

    try:
        tasks = await manager.get_all_tasks()
        task = next(item for item in tasks if item["task_id"] == task_id)

        assert task["status"] == "paused"
        assert task["novel_id"] == "novel-1"
        assert task["is_done"] is False
        assert task["progress_percent"] == 25.0
        assert task["current_chapter"] == 2
        assert task["total_chapters"] == 4
        assert task["completed_chapters"] == 1
        assert task["failed_chapters"] == 1
        assert task["completed_chapter_numbers"] == [1]
        assert task["failed_chapter_numbers"] == [2]
        assert task["started_at"]
    finally:
        manager._tasks[task_id].cancel()
        try:
            await manager._tasks[task_id]
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_task_list_reports_stale_checkpoint_recovery_metadata(monkeypatch):
    from datetime import datetime, timedelta

    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager, TASK_STALE_AFTER_SECONDS

    manager = BackgroundTaskManager()
    task_id = "task-stale-recovery-test"
    await progress_tracker.create_progress(task_id, 6)
    await progress_tracker.update_progress(task_id, 3, status=TaskStatus.RUNNING, chapter_completed=1)
    progress = await progress_tracker.get_progress(task_id)
    progress.last_update_at = datetime.now() - timedelta(seconds=TASK_STALE_AFTER_SECONDS + 10)

    manager._tasks[task_id] = asyncio.create_task(asyncio.sleep(30))
    manager._task_configs[task_id] = GenerationConfig(novel_id="novel-1", total_chapters=6)

    def fake_load_checkpoint(checkpoint_task_id):
        assert checkpoint_task_id == task_id
        return {
            "saved_at": "2026-05-10T23:40:00",
            "progress": {
                "completed_chapters": [1, 2, 3],
                "total_chapters": 6,
            },
        }

    monkeypatch.setattr(manager._checkpoint_manager, "load_checkpoint", fake_load_checkpoint)

    try:
        tasks = await manager.get_all_tasks()
        task = next(item for item in tasks if item["task_id"] == task_id)

        assert task["is_stale"] is True
        assert task["seconds_since_update"] >= TASK_STALE_AFTER_SECONDS
        assert task["has_checkpoint"] is True
        assert task["is_resumable"] is True
        assert task["checkpoint_saved_at"] == "2026-05-10T23:40:00"
        assert task["checkpoint_completed_chapters"] == 3
        assert task["checkpoint_total_chapters"] == 6
        assert "断点恢复" in task["recovery_hint"]
    finally:
        manager._tasks[task_id].cancel()
        try:
            await manager._tasks[task_id]
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
async def test_pause_and_continue_routes_delegate_to_task_manager(monkeypatch):
    from fastapi import HTTPException
    from web.api.routes import generator

    calls = []

    async def fake_pause(task_id):
        calls.append(("pause", task_id))
        return task_id == "task-1"

    async def fake_resume(task_id):
        calls.append(("continue", task_id))
        return task_id == "task-1"

    monkeypatch.setattr(generator.task_manager, "pause_task", fake_pause)
    monkeypatch.setattr(generator.task_manager, "resume_task", fake_resume)

    pause_response = await generator.pause_task("task-1")
    continue_response = await generator.continue_task("task-1")

    assert pause_response["data"]["message"] == "任务已暂停"
    assert continue_response["data"]["message"] == "任务已继续"
    assert calls == [("pause", "task-1"), ("continue", "task-1")]

    with pytest.raises(HTTPException) as pause_error:
        await generator.pause_task("missing")
    assert pause_error.value.status_code == 404

    with pytest.raises(HTTPException) as continue_error:
        await generator.continue_task("missing")
    assert continue_error.value.status_code == 404


@pytest.mark.asyncio
async def test_persisted_task_snapshot_survives_manager_restart(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_task_store import GenerationTaskStore
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager, TASK_STALE_AFTER_SECONDS

    novel_id = "novel-persisted-task"
    task_id = "task-persisted-restart"
    db.execute_query(
        """INSERT INTO novels (id, title, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?)""",
        (novel_id, "持久化任务测试", 5, 1000),
    )
    config = GenerationConfig(
        novel_id=novel_id,
        total_chapters=5,
        chapter_length=1000,
        sequential_generation=True,
    )
    await progress_tracker.create_progress(task_id, 5)
    await progress_tracker.update_progress(
        task_id,
        2,
        status=TaskStatus.RUNNING,
        chapter_completed=1,
    )
    progress = await progress_tracker.get_progress(task_id)
    progress.last_update_at = datetime.now() - timedelta(seconds=TASK_STALE_AFTER_SECONDS + 30)
    progress.error_message = "Bearer " + "fake-token"

    store = GenerationTaskStore()
    store.upsert_task_snapshot(task_id, config, progress)
    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)

    restarted_manager = BackgroundTaskManager()
    tasks = await restarted_manager.get_all_tasks()
    task = next(item for item in tasks if item["task_id"] == task_id)

    assert task["persisted"] is True
    assert task["recovered_from_db"] is True
    assert task["can_control"] is False
    assert task["novel_id"] == novel_id
    assert task["status"] == "running"
    assert task["completed_chapter_numbers"] == [1]
    assert task["is_stale"] is True
    assert task["is_resumable"] is False
    assert task["seconds_since_update"] >= TASK_STALE_AFTER_SECONDS
    assert "[redacted-secret]" in (task["error_message"] or "")
    assert "fake-token" not in (task["error_message"] or "")

    status = await restarted_manager.get_task_status(task_id)
    assert status["recovered_from_db"] is True
    assert status["persisted"] is True

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_generation_task_store_lease_blocks_other_owner(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_task_store import GenerationTaskStore
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker

    task_id = "task-lease-store"
    config = GenerationConfig(novel_id="novel-lease", total_chapters=2, chapter_length=1000)
    await progress_tracker.create_progress(task_id, 2)
    await progress_tracker.update_progress(task_id, 1, status=TaskStatus.RUNNING)
    progress = await progress_tracker.get_progress(task_id)

    store = GenerationTaskStore()
    store.upsert_task_snapshot(task_id, config, progress)

    assert store.acquire_task_lease(task_id, lease_owner="owner-a", ttl_seconds=60) is True
    assert store.acquire_task_lease(task_id, lease_owner="owner-b", ttl_seconds=60) is False
    leased = store.get_task(task_id)
    assert leased["lease"]["leased"] is True
    assert leased["lease"]["expires_at"]

    assert store.refresh_task_lease(task_id, lease_owner="owner-a", ttl_seconds=60) is True
    assert store.release_task_lease(task_id, lease_owner="owner-b") is False
    assert store.release_task_lease(task_id, lease_owner="owner-a") is True
    released = store.get_task(task_id)
    assert released["lease"]["leased"] is False

    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)
    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_generation_manager_refuses_active_persisted_lease(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_task_store import GenerationTaskStore
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    task_id = "task-active-lease"
    config = GenerationConfig(novel_id="novel-active-lease", total_chapters=2, chapter_length=1000)
    await progress_tracker.create_progress(task_id, 2)
    await progress_tracker.update_progress(task_id, 1, status=TaskStatus.RUNNING)
    progress = await progress_tracker.get_progress(task_id)

    store = GenerationTaskStore()
    store.upsert_task_snapshot(task_id, config, progress)
    assert store.acquire_task_lease(task_id, lease_owner="owner-a", ttl_seconds=60) is True

    manager = BackgroundTaskManager()
    with pytest.raises(RuntimeError) as exc_info:
        await manager.start_full_novel_generation(config, task_id=task_id)

    assert "already leased" in str(exc_info.value)
    leased = store.get_task(task_id)
    assert leased["lease"]["leased"] is True
    assert leased["status"] == "running"

    store.release_task_lease(task_id, lease_owner="owner-a")
    async with progress_tracker._lock:
        progress_tracker._progresses.pop(task_id, None)
    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_event_store_redacts_sensitive_metadata(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_task_store import GenerationTaskStore
    from web.api.services.novel_generator import GenerationConfig, TaskStatus, progress_tracker
    from web.api.services.task_manager import BackgroundTaskManager

    novel_id = "novel-task-events"
    task_id = "task-events"
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        (novel_id, "任务事件测试", 2, 1000),
    )
    config = GenerationConfig(novel_id=novel_id, total_chapters=2, chapter_length=1000)
    await progress_tracker.create_progress(task_id, 2)
    await progress_tracker.update_progress(task_id, 1, status=TaskStatus.RUNNING, chapter_failed=1)
    progress = await progress_tracker.get_progress(task_id)

    store = GenerationTaskStore()
    store.upsert_task_snapshot(task_id, config, progress)
    store.record_event(
        task_id,
        "chapter_failed",
        novel_id=novel_id,
        severity="warning",
        chapter_number=1,
        message="Provider returned Bearer " + "fake-token",
        payload={"api_key": "fake-value", "reason": "timeout"},
    )

    manager = BackgroundTaskManager()
    event_payload = await manager.get_task_events(task_id, limit=5)
    event = event_payload["events"][0]

    assert event_payload["content_included"] is False
    assert event_payload["summary"]["event_count"] == 1
    assert event["event_type"] == "chapter_failed"
    assert event["chapter_number"] == 1
    assert "[redacted-secret]" in event["message"]
    assert event["payload"]["api_key"] == "[redacted-secret]"
    assert "fake-token" not in json.dumps(event_payload, ensure_ascii=False)

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_task_events_route_returns_diagnostic_stream(monkeypatch):
    from fastapi import HTTPException
    from web.api.routes import generator

    async def fake_events(task_id, limit=50):
        if task_id != "task-1":
            return None
        return {
            "task_id": task_id,
            "events": [{"event_type": "task_started", "message": "started"}],
            "summary": {"event_count": 1},
            "content_included": False,
        }

    monkeypatch.setattr(generator.task_manager, "get_task_events", fake_events)

    response = await generator.get_task_events("task-1", limit=1)

    assert response["success"] is True
    assert response["data"]["content_included"] is False
    assert response["data"]["events"][0]["event_type"] == "task_started"

    with pytest.raises(HTTPException) as missing:
        await generator.get_task_events("missing")
    assert missing.value.status_code == 404
