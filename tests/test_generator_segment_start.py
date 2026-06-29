import pytest


@pytest.mark.asyncio
async def test_generator_start_route_passes_segment_start_chapter(monkeypatch):
    from web.api.routes import generator

    captured = {}

    async def fake_start(config, **kwargs):
        captured["config"] = config
        captured["kwargs"] = kwargs
        return "segment-task-1"

    monkeypatch.setattr(generator.task_manager, "start_full_novel_generation", fake_start)

    response = await generator.start_full_novel_generation(
        generator.StartGenerationRequest(
            novel_id="novel-segment",
            start_chapter=6,
            total_chapters=10,
            chapter_length=1200,
            sequential_generation=True,
            checkpoint_interval=1,
        )
    )

    assert response["success"] is True
    assert response["data"]["task_id"] == "segment-task-1"
    assert response["data"]["start_chapter"] == 6
    assert response["data"]["end_chapter"] == 10
    assert captured["kwargs"]["start_chapter"] == 6
    assert captured["config"].total_chapters == 10
    assert captured["config"].checkpoint_interval == 1
