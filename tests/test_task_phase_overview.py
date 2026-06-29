from datetime import datetime

import pytest

import web.api.services.task_manager as task_manager_module
from web.api.services.chapter_task_registry import ChapterTaskRegistry
from web.api.services.novel_generator import GenerationConfig, TaskProgress, TaskStatus
from web.api.services.task_manager import BackgroundTaskManager


def _progress(task_id: str, chapter: int = 2, total_chapters: int = 3) -> TaskProgress:
    return TaskProgress(
        task_id=task_id,
        status=TaskStatus.RUNNING,
        current_chapter=chapter,
        total_chapters=total_chapters,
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


@pytest.mark.asyncio
async def test_phase_overview_includes_story_scale_quality_events(monkeypatch):
    manager = BackgroundTaskManager()
    task_id = "task-phase-scale-risk"
    novel_id = "novel-scale"
    manager._task_configs[task_id] = GenerationConfig(novel_id=novel_id, total_chapters=12)

    async def fake_get_progress(requested_task_id):
        assert requested_task_id == task_id
        return _progress(task_id, chapter=11)

    class FakeTaskStore:
        def list_events(self, requested_task_id, limit=20):
            assert requested_task_id == task_id
            assert limit == 20
            return [
                {
                    "chapter_number": 11,
                    "payload": {
                        "story_scale_quality": {
                            "mode": "short_form",
                            "label": "短篇/短故事",
                            "stage": "终局回收与完结兑现阶段",
                            "warning_count": 1,
                            "issues": [
                                {
                                    "type": "story_scale_short_closure_risk",
                                    "severity": "warning",
                                    "description": "短篇后段仍在制造新悬念。",
                                    "suggestion": "优先回收核心冲突。",
                                }
                            ],
                        }
                    },
                },
                {
                    "chapter_number": 10,
                    "payload": {
                        "story_scale_quality": {
                            "mode": "short_form",
                            "warning_count": 0,
                            "issues": [],
                        }
                    },
                },
            ]

    monkeypatch.setattr(task_manager_module.progress_tracker, "get_progress", fake_get_progress)
    manager._task_store = FakeTaskStore()

    overview = await manager.get_phase_overview(task_id)

    assert len(overview["story_scale_quality_events"]) == 1
    event = overview["story_scale_quality_events"][0]
    assert event["chapter_number"] == 11
    assert event["label"] == "短篇/短故事"
    assert event["warning_count"] == 1
    assert event["issues"][0]["type"] == "story_scale_short_closure_risk"


@pytest.mark.asyncio
async def test_phase_overview_includes_story_scale_health_check(monkeypatch):
    manager = BackgroundTaskManager()
    task_id = "task-phase-health"
    novel_id = "novel-health"
    manager._task_configs[task_id] = GenerationConfig(
        novel_id=novel_id,
        total_chapters=120,
    )

    async def fake_get_progress(requested_task_id):
        assert requested_task_id == task_id
        return _progress(task_id, chapter=40, total_chapters=120)

    monkeypatch.setattr(task_manager_module.progress_tracker, "get_progress", fake_get_progress)

    overview = await manager.get_phase_overview(task_id)

    health = overview["story_scale_health_check"]
    assert health["mode"] == "medium_form"
    assert health["due_now"] is True
    assert health["current_chapter"] == 40


@pytest.mark.asyncio
async def test_phase_overview_includes_phase_review_gate_status(monkeypatch):
    manager = BackgroundTaskManager()
    task_id = "task-phase-gate"
    novel_id = "novel-phase-gate"
    manager._task_configs[task_id] = GenerationConfig(
        novel_id=novel_id,
        total_chapters=100,
        chapter_length=1200,
        long_serial_mode=True,
    )

    progress = _progress(task_id, chapter=50, total_chapters=100)
    progress.status = TaskStatus.COMPLETED

    async def fake_get_progress(requested_task_id):
        assert requested_task_id == task_id
        return progress

    class FakeTaskStore:
        def __init__(self):
            self.completed = False

        def list_events(self, requested_task_id, limit=20):
            assert requested_task_id == task_id
            if self.completed:
                return [
                    {
                        "event_type": "phase_review_completed",
                        "created_at": "2026-06-24T10:00:00Z",
                        "payload": {
                            "start_chapter": 1,
                            "end_chapter": 50,
                            "required_count": 5,
                            "completed_item_ids": [
                                "character_state",
                                "foreshadowing_debt",
                                "mainline_drift",
                                "failure_recovery",
                                "publish_compliance",
                            ],
                        },
                    }
                ]
            return [
                {
                    "event_type": "task_started",
                    "payload": {
                        "start_chapter": 1,
                        "total_chapters": 50,
                        "chapter_length": 1200,
                        "long_serial_mode": True,
                    },
                }
            ]

    fake_store = FakeTaskStore()
    monkeypatch.setattr(task_manager_module.progress_tracker, "get_progress", fake_get_progress)
    manager._task_store = fake_store

    overview = await manager.get_phase_overview(task_id)
    gate = overview["phase_review_gate"]

    assert gate["status"] == "pending"
    assert gate["required"] is True
    assert gate["released"] is False
    assert gate["start_chapter"] == 1
    assert gate["end_chapter"] == 50

    fake_store.completed = True
    released = await manager.get_phase_overview(task_id)
    released_gate = released["phase_review_gate"]

    assert released_gate["status"] == "released"
    assert released_gate["completed"] is True
    assert released_gate["released"] is True
    assert released_gate["completed_count"] == 5
