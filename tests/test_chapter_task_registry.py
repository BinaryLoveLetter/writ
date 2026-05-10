from web.api.services.chapter_task_registry import ChapterTaskRegistry


def test_chapter_task_registry_lifecycle():
    registry = ChapterTaskRegistry()
    task_id = registry.make_task_id("novel-1", 3)

    registry.register(task_id, chapter_number=3, novel_id="novel-1")
    registry.update_phase(task_id, "generating")
    snapshot = registry.snapshot()

    assert task_id == "novel-1_ch3"
    assert snapshot[task_id]["chapter_number"] == 3
    assert snapshot[task_id]["novel_id"] == "novel-1"
    assert snapshot[task_id]["status"] == "running"
    assert snapshot[task_id]["phase"] == "generating"
    assert "started_at" in snapshot[task_id]

    registry.cleanup(task_id)

    assert registry.snapshot() == {}


def test_chapter_task_registry_ignores_unknown_phase_and_cleanup():
    registry = ChapterTaskRegistry()

    registry.update_phase("missing", "generating")
    registry.cleanup("missing")

    assert registry.snapshot() == {}


def test_chapter_engine_task_methods_delegate_to_registry():
    from web.api.services import chapter_engine

    engine = chapter_engine.ChapterGenerationEngine.__new__(chapter_engine.ChapterGenerationEngine)
    engine._task_registry = ChapterTaskRegistry()

    task_id = engine._make_task_id("novel-1", 1)
    engine._register_task(task_id, 1, "novel-1")
    engine._update_task_phase(task_id, "quality_check")
    active = engine.get_active_tasks()

    assert active[task_id]["phase"] == "quality_check"
    assert active[task_id]["status"] == "running"

    engine._cleanup_task(task_id)

    assert engine.get_active_tasks() == {}
