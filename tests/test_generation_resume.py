import pytest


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
    assert captured["kwargs"] == {
        "task_id": "task-1",
        "start_chapter": 2,
        "initial_completed_chapters": [1, 3],
        "initial_failed_chapters": [2],
    }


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
