import pytest

from web.api.services import ai_generation


class _DummyLLMClient:
    async def async_generate_text(self, **kwargs):
        return "林轩推开石门。"


@pytest.mark.asyncio
async def test_generate_chapter_returns_publish_compliance(monkeypatch):
    from web.api.services import reference_search

    async def fake_search_references_for_generation(**kwargs):
        return []

    monkeypatch.setattr(ai_generation, "LLMClient", lambda: _DummyLLMClient())
    monkeypatch.setattr(
        reference_search,
        "search_references_for_generation",
        fake_search_references_for_generation,
    )
    monkeypatch.setattr(reference_search, "format_reference_styles", lambda *args, **kwargs: "")

    request = ai_generation.ChapterGenerateRequest(
        novel_id="novel-1",
        chapter_title="第一章 风起",
        chapter_number=1,
        outline="林轩进入石门。",
        previous_chapter="这是第一章，无需前文。",
        characters_info="林轩：主角。",
        auto_save=False,
    )

    result = await ai_generation.generate_chapter(request)

    compliance = result["data"]["publish_compliance"]
    assert compliance["platform"] == "qidian"
    assert compliance["status"] == "BLOCKED"
    assert compliance["critical_count"] >= 1


@pytest.mark.asyncio
async def test_generate_chapter_strict_publish_gate_skips_auto_save(monkeypatch):
    from web.api.services import reference_search

    async def fake_search_references_for_generation(**kwargs):
        return []

    async def fail_if_saved(*args, **kwargs):
        raise AssertionError("strict_publish_gate blocked chapters must not be saved")

    monkeypatch.setattr(ai_generation, "LLMClient", lambda: _DummyLLMClient())
    monkeypatch.setattr(
        reference_search,
        "search_references_for_generation",
        fake_search_references_for_generation,
    )
    monkeypatch.setattr(reference_search, "format_reference_styles", lambda *args, **kwargs: "")
    monkeypatch.setattr(ai_generation, "async_execute_query", fail_if_saved, raising=False)

    request = ai_generation.ChapterGenerateRequest(
        novel_id="novel-1",
        chapter_title="第一章 风起",
        chapter_number=1,
        outline="林轩进入石门。",
        previous_chapter="这是第一章，无需前文。",
        characters_info="林轩：主角。",
        auto_save=True,
        strict_publish_gate=True,
    )

    result = await ai_generation.generate_chapter(request)

    assert result["data"]["publish_compliance"]["status"] == "BLOCKED"
    assert result["data"]["message"] == "章节生成成功；因起点发布闸门阻断未自动保存"
