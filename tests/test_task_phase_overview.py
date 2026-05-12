from datetime import datetime

import pytest

import web.api.services.task_manager as task_manager_module
from web.api.services.chapter_task_registry import ChapterTaskRegistry
from web.api.services.novel_generator import GenerationConfig, TaskProgress, TaskStatus
from web.api.services.task_manager import BackgroundTaskManager


def _progress(task_id: str, chapter: int = 2) -> TaskProgress:
    return TaskProgress(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        current_chapter=chapter,
        total_chapters=3,
        started_at=datetime.now(),
        last_update_at=datetime.now(),
    )


@pytest.mark.asyncio
async def test_phase_overview_includes_lifecycle_scores_and_durations(monkeypatch):
    manager = BackgroundTaskManager()
    task_id = "task-phase-detail"
    novel_id = "novel-phase"
    manager._task_configs[task_id] = GenerationConfig(novel_id=novel_id, total_chapters=3)
    lifecycle_key = ChapterTaskRegistry.make_task_id(novel_id, 2)
    manager._completed_lifecycles[lifecycle_key] = {
        "chapter_number": 2,
        "novel_id": novel_id,
        "retry_count": 1,
        "timeline": [
            {"phase": "prepare_context", "status": "completed", "duration_ms": 12},
            {"phase": "generate", "status": "completed", "duration_ms": 34},
            {
                "phase": "quality_check",
                "status": "completed",
                "duration_ms": 56,
                "overall_score": 76.5,
                "ai_score": 4.0,
                "coherence_score": 80.0,
                "consistency_score": 78.0,
            },
        ],
    }

    async def fake_get_progress(requested_task_id):
        assert requested_task_id == task_id
        return _progress(task_id)

    monkeypatch.setattr(task_manager_module.progress_tracker, "get_progress", fake_get_progress)

    overview = await manager.get_phase_overview(task_id)

    assert overview["retry_count"] == 1
    assert overview["quality_score"] == 76.5
    phases = {phase["phase"]: phase for phase in overview["phases"]}
    assert phases["prepare_context"]["duration_ms"] == 12
    assert phases["generate"]["duration_ms"] == 34
    assert phases["quality_check"]["overall_score"] == 76.5
    assert phases["quality_check"]["coherence_score"] == 80.0


@pytest.mark.asyncio
async def test_phase_overview_treats_started_lifecycle_phase_as_active(monkeypatch):
    manager = BackgroundTaskManager()
    task_id = "task-phase-active"
    novel_id = "novel-active"
    manager._task_configs[task_id] = GenerationConfig(novel_id=novel_id, total_chapters=3)
    lifecycle_key = ChapterTaskRegistry.make_task_id(novel_id, 2)
    manager._completed_lifecycles[lifecycle_key] = {
        "chapter_number": 2,
        "novel_id": novel_id,
        "retry_count": 0,
        "timeline": [
            {"phase": "prepare_context", "status": "completed", "duration_ms": 10},
            {"phase": "generate", "status": "started", "duration_ms": 0},
        ],
    }

    async def fake_get_progress(requested_task_id):
        assert requested_task_id == task_id
        return _progress(task_id)

    monkeypatch.setattr(task_manager_module.progress_tracker, "get_progress", fake_get_progress)

    overview = await manager.get_phase_overview(task_id)

    phases = {phase["phase"]: phase for phase in overview["phases"]}
    assert phases["prepare_context"]["status"] == "completed"
    assert phases["generate"]["status"] == "active"
    assert phases["rule_audit"]["status"] == "pending"
