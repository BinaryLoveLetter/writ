"""单章生成必须继承持久化模式，不能由旧客户端无意重新开启参考。"""

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from web import database
from web.api.services import ai_generation, reference_search


@pytest.fixture
def generation_dependencies(monkeypatch):
    dependencies = {
        "novel": AsyncMock(return_value={"reference_mode": "auto", "reference_ids": ""}),
        "search": AsyncMock(return_value=[{"id": "selected"}]),
        "format": Mock(return_value="外部参考风格"),
        "llm": AsyncMock(return_value="门前的铜铃响了。她将旧信收进衣袋，沿石阶走向亮着灯的值房。" * 80),
        "assemble": Mock(return_value={"full_prompt": "测试提示词", "system_prompt": "测试"}),
    }
    monkeypatch.setattr(database, "async_fetch_one", dependencies["novel"])
    monkeypatch.setattr(database, "async_fetch_all", AsyncMock(return_value=[]))
    monkeypatch.setattr(reference_search, "search_references_for_generation", dependencies["search"])
    monkeypatch.setattr(reference_search, "format_reference_styles", dependencies["format"])
    monkeypatch.setattr(ai_generation, "LLMClient", Mock())
    monkeypatch.setattr(ai_generation, "_llm_generate", dependencies["llm"])
    monkeypatch.setattr(ai_generation.PromptAssembler, "assemble_chapter_prompt", dependencies["assemble"])
    return dependencies


def _request(**overrides):
    fields = {
        "novel_id": "novel-reference-policy-test",
        "chapter_title": "旧信",
        "chapter_number": 2,
        "outline": "她带着旧信进入值房。",
        "previous_chapter": "本书上一章的情节。",
        "characters_info": "本书人物设定。",
        "world_setting": "本书世界设定。",
        "auto_save": False,
    }
    fields.update(overrides)
    return ai_generation.ChapterGenerateRequest(**fields)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("saved_mode", "saved_ids", "overrides", "expected_mode", "expected_ids"),
    [
        ("auto", "", {"reference_mode": "off", "reference_ids": ["selected"]}, "off", []),
        ("off", "stored", {"reference_ids": ["old-client-selection"]}, "off", []),
        ("off", "stored", {"reference_mode": "auto"}, "auto", []),
        ("manual", "stored-a, stored-b", {}, "manual", ["stored-a", "stored-b"]),
        ("manual", "stored-a", {"reference_ids": []}, "manual", []),
        ("auto", "stored-a", {"reference_ids": ["old-client-selection"]}, "auto", []),
        (None, "", {"reference_ids": [" legacy ", "legacy"]}, "manual", ["legacy"]),
        (None, "stored-a", {}, "manual", ["stored-a"]),
        (None, "", {}, "auto", []),
        ("off", "stored-a", {"reference_mode": "manual", "reference_ids": []}, "manual", []),
    ],
)
async def test_single_chapter_uses_effective_saved_or_requested_policy(
    saved_mode, saved_ids, overrides, expected_mode, expected_ids, generation_dependencies
):
    dependencies = generation_dependencies
    dependencies["novel"].return_value = {
        "reference_mode": saved_mode,
        "reference_ids": saved_ids,
    }

    result = await ai_generation.generate_chapter(_request(**overrides))

    assert result["data"]["content"]
    dependencies["novel"].assert_awaited_once()
    assert "FROM novels" in dependencies["novel"].call_args.args[0]
    prompt_inputs = dependencies["assemble"].call_args.kwargs
    assert prompt_inputs["previous_summary"] == "本书上一章的情节。"
    assert prompt_inputs["characters_info"] == "本书人物设定。"
    assert prompt_inputs["world_setting"] == "本书世界设定。"
    if expected_mode == "off":
        dependencies["search"].assert_not_called()
        dependencies["format"].assert_not_called()
        assert prompt_inputs["reference_style"] == ""
    else:
        dependencies["search"].assert_awaited_once_with(
            genre="玄幻", reference_ids=expected_ids, limit=3, reference_mode=expected_mode
        )


def test_invalid_request_mode_is_rejected():
    with pytest.raises(ValidationError):
        _request(reference_mode="unexpected")


def test_request_rejects_more_than_three_reference_ids():
    with pytest.raises(ValidationError):
        _request(reference_mode="manual", reference_ids=["one", "two", "three", "four"])


@pytest.mark.asyncio
async def test_policy_read_failure_does_not_silently_enable_references(generation_dependencies):
    generation_dependencies["novel"].side_effect = RuntimeError("测试读取失败")
    with pytest.raises(HTTPException):
        await ai_generation.generate_chapter(_request())
    generation_dependencies["search"].assert_not_called()
    generation_dependencies["llm"].assert_not_called()

