"""外部参考开关不应删除或禁用本书自己的设定与情节记忆。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from web.api.services import chapter_engine, memory_system, narrative_memory, vector_search


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "ids", "expected_mode"),
    [
        ("auto", "saved", "auto"),
        ("manual", "selected", "manual"),
        ("manual", "", "manual"),
        ("off", "saved", "off"),
        (None, "legacy", "manual"),
        (None, "", "auto"),
    ],
)
async def test_engine_context_gates_global_recall_but_keeps_own_memory(
    mode, ids, expected_mode, monkeypatch
):
    novel = {"id": "novel-test", "genre": "玄幻", "reference_mode": mode, "reference_ids": ids}

    async def fetch_context_row(sql, params):
        if "FROM novels" in sql:
            return novel
        return None

    own_truth = {"world_state": {"description": "本书城邦设定"}}
    memory = SimpleNamespace(
        get_all_truth_files=Mock(return_value=own_truth),
        build_context=AsyncMock(return_value={
            "compact": "本书主线记忆",
            "truth_files": own_truth,
            "episodic": {"recent": "本书上一章摘要"},
            "vector_recall": "缓存中的外部召回",
        }),
        format_truth_files_for_prompt=Mock(return_value={"characters_info": "本书人物状态"}),
    )
    search = AsyncMock(return_value=[])
    formatter = Mock(return_value="")
    monkeypatch.setattr(chapter_engine, "async_fetch_one", fetch_context_row)
    monkeypatch.setattr(chapter_engine, "async_fetch_all", AsyncMock(return_value=[]))
    monkeypatch.setattr(chapter_engine, "search_references_for_generation", search)
    monkeypatch.setattr(chapter_engine, "format_reference_styles", formatter)
    monkeypatch.setattr(narrative_memory, "create_longform_memory", Mock(return_value=memory))
    engine = object.__new__(chapter_engine.ChapterGenerationEngine)

    context = await engine._get_generation_context("novel-test", 1)

    assert context is not None
    assert context["novel"]["reference_mode"] == expected_mode
    assert context["compact_memory"] == "本书主线记忆"
    assert context["truth_files"] == own_truth
    assert "本书上一章摘要" in context["previous_summary"]
    assert context["character_states_text"] == "本书人物状态"
    memory.build_context.assert_awaited_once_with(1, include_vector_recall=expected_mode == "auto")
    assert context["vector_recall"] == ("缓存中的外部召回" if expected_mode == "auto" else "")
    if expected_mode == "off":
        search.assert_not_called()
        formatter.assert_not_called()
    else:
        search.assert_awaited_once_with(
            genre="玄幻",
            reference_ids=[ids] if ids and expected_mode == "manual" else [],
            limit=3,
            reference_mode=expected_mode,
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "ids", "should_search"),
    [("auto", "saved", True), ("manual", "selected", False), ("off", "saved", False),
     (None, "legacy", False), (None, "", True)],
)
async def test_standalone_memory_recall_respects_persisted_mode(mode, ids, should_search, monkeypatch):
    memory = memory_system.NovelMemorySystem("novel-test")
    own_truth = {"world_state": {"description": "本书世界"}}
    monkeypatch.setattr(memory, "get_compact_memory", Mock(return_value="本书主线"))
    monkeypatch.setattr(memory, "get_all_truth_files", Mock(return_value=own_truth))
    monkeypatch.setattr(memory, "get_episodic_memory", Mock(return_value={"recent": "本书前情"}))

    async def fetch_row(sql, params):
        if "FROM novels" in sql:
            return {"genre": "玄幻", "reference_mode": mode, "reference_ids": ids}
        return {"outline": "本章寻找钥匙"}

    semantic = Mock(return_value=[{"content": "参考库检索结果"}])
    monkeypatch.setattr(memory_system, "async_fetch_one", fetch_row)
    monkeypatch.setattr(vector_search, "semantic_search", semantic)

    context = await memory.build_context(2)

    assert context["compact"] == "本书主线"
    assert context["truth_files"] == own_truth
    assert context["episodic"] == {"recent": "本书前情"}
    if should_search:
        semantic.assert_called_once_with("本章寻找钥匙", n_results=3)
        assert context["vector_recall"] == "参考库检索结果"
    else:
        semantic.assert_not_called()
        assert context["vector_recall"] == ""
