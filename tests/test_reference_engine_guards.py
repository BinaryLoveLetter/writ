"""验证外部参考关闭后，旧上下文和保留的选书不会绕过策略。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


REFERENCE_MARKER = "外部参考风格标记"
CHAPTER_CONTENT = "本书正文标记：雨停后，林川收好旧钥匙，然而门外又响起了敲门声。"


@pytest.fixture
def engine_without_external_io(monkeypatch):
    """所有数据库和模型调用均隔离，避免测试接触真实小说。"""
    import llm_client
    from web import database
    from web.api.services import agents, anti_slop, chapter_character_audit, chapter_engine
    from web.api.services import temporal_knowledge_graph

    def forbid_external_io(*args, **kwargs):
        pytest.fail("该测试不允许真实数据库或模型调用")

    async def forbid_async_external_io(*args, **kwargs):
        pytest.fail("该测试不允许真实数据库或模型调用")

    for module in (database, chapter_engine, anti_slop, temporal_knowledge_graph):
        for name in ("get_connection", "fetch_one", "fetch_all", "execute_query"):
            if hasattr(module, name):
                monkeypatch.setattr(module, name, forbid_external_io)
        for name in ("async_fetch_one", "async_fetch_all", "async_execute_query"):
            if hasattr(module, name):
                monkeypatch.setattr(module, name, forbid_async_external_io)

    monkeypatch.setattr(llm_client, "get_router", forbid_external_io)
    monkeypatch.setattr(llm_client.LLMClient, "async_generate_text", forbid_async_external_io)
    monkeypatch.setattr(llm_client.LLMClient, "async_generate_json", forbid_async_external_io)
    monkeypatch.setattr(chapter_character_audit, "audit_character_consistency", Mock(return_value=[]))
    monkeypatch.setattr(temporal_knowledge_graph, "ensure_tkg_table", Mock())
    monkeypatch.setattr(temporal_knowledge_graph.TemporalConflictAnalyzer, "analyze", Mock(return_value=[]))
    monkeypatch.setattr(anti_slop.AntiSlopChecker, "_ref_alternatives_cache", {})

    normalizer = SimpleNamespace(normalize=AsyncMock(return_value={"was_fixed": False, "issues": []}))
    monkeypatch.setattr(agents, "NormalizerAgent", Mock(return_value=normalizer))

    engine = chapter_engine.ChapterGenerationEngine.__new__(chapter_engine.ChapterGenerationEngine)
    engine.config = SimpleNamespace(
        novel_id="novel-reference-guard",
        chapter_length=1000,
        creativity=0.6,
        enable_ai_detection=False,
    )
    engine._calc_coherence = Mock(return_value=80)
    engine._calc_consistency = Mock(return_value=80)
    engine.llm_router = SimpleNamespace(
        get_client=Mock(return_value=SimpleNamespace(async_generate_text=AsyncMock(return_value=CHAPTER_CONTENT))),
        async_generate_text=AsyncMock(return_value=CHAPTER_CONTENT),
    )
    return engine


def _context(reference_mode, reference_ids="ref-a,ref-b"):
    return {
        "novel": {
            "id": "novel-reference-guard",
            "genre": "悬疑",
            "reference_mode": reference_mode,
            "reference_ids": reference_ids,
            "target_chapters": 20,
        },
        "outline": {"title": "旧钥匙", "outline": "主角查明旧钥匙的来源。"},
        "previous_summary": "本书前情标记：林川找到了旧钥匙。",
        "compact_memory": "本书主线标记：追查门后的秘密。",
        "prev_chapter_excerpt": "本书前文标记：钥匙还留着门锁的温度。",
        "reference_styles": REFERENCE_MARKER,
        "reference_style": "旧别名" + REFERENCE_MARKER,
        "truth_files": {},
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("reference_mode", ["off", "auto", "manual", None, ""])
async def test_generation_prompt_applies_mode_and_preserves_own_memory(
    monkeypatch, engine_without_external_io, reference_mode
):
    from web.api.services import chapter_engine

    captured = {}

    def assemble_prompt(**kwargs):
        captured.update(kwargs)
        return {
            "full_prompt": "\n".join(value for value in kwargs.values() if isinstance(value, str)),
            "system_prompt": "测试写作系统提示词",
            "static_prefix": "",
            "dynamic_zone": "",
            "sections": {"estimated_tokens": 1},
        }

    monkeypatch.setattr(chapter_engine.PromptAssembler, "assemble_chapter_prompt", assemble_prompt)
    engine = engine_without_external_io
    result = await engine._call_ai_api("novel-reference-guard", 2, _context(reference_mode))

    assert result is not None
    client = engine.llm_router.get_client.return_value
    prompt = client.async_generate_text.await_args.kwargs["prompt"]
    assert (REFERENCE_MARKER in prompt) is (reference_mode != "off")
    assert (REFERENCE_MARKER in captured["reference_style"]) is (reference_mode != "off")
    assert "本书前情标记" in prompt
    assert "本书主线标记" in prompt
    assert "本书前文标记" in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reference_mode, reference_field",
    [
        ("off", "reference_styles"),
        ("off", "reference_style"),
        ("auto", "reference_styles"),
        ("manual", "reference_style"),
        (None, "reference_style"),
    ],
)
async def test_polish_prompt_applies_mode_to_both_reference_fields(
    engine_without_external_io, reference_mode, reference_field
):
    engine = engine_without_external_io
    context = _context(reference_mode)
    context["reference_styles"] = ""
    context["reference_style"] = ""
    context[reference_field] = "## 参考风格（请模仿以下风格特征创作）\n" + REFERENCE_MARKER

    result = await engine._phase_postprocess(
        {"content": CHAPTER_CONTENT}, context, "task-reference-guard", "transition", SimpleNamespace(ai_score=7)
    )

    prompt = engine.llm_router.async_generate_text.await_args.kwargs["prompt"]
    assert (REFERENCE_MARKER in prompt) is (reference_mode != "off")
    assert "本书正文标记" in prompt
    assert result["content"] == CHAPTER_CONTENT


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reference_mode, reference_ids, expected_ids",
    [
        ("off", "ref-a,ref-b", []),
        ("auto", "ref-a,ref-b", []),
        ("manual", "ref-a,ref-b", ["ref-a", "ref-b"]),
        (None, "ref-a,ref-b", ["ref-a", "ref-b"]),
        ("", "ref-a,ref-b", ["ref-a", "ref-b"]),
        ("manual", " ref-a,ref-a, ,ref-b ", ["ref-a", "ref-b"]),
        ("manual", ["ref-a", "ref-b"], ["ref-a", "ref-b"]),
        ("manual", "", []),
        (None, "", []),
    ],
)
async def test_quality_checker_only_reads_manual_reference_passages(
    monkeypatch, engine_without_external_io, reference_mode, reference_ids, expected_ids
):
    from web.api.services import anti_slop

    captured_ids = []
    original_checker = anti_slop.AntiSlopChecker

    class RecordingChecker(original_checker):
        def __init__(self, **kwargs):
            captured_ids.extend(kwargs.get("reference_ids") or [])
            super().__init__(**kwargs)

    passage_query = Mock(return_value=[])
    monkeypatch.setattr(anti_slop, "fetch_all", passage_query)
    monkeypatch.setattr(anti_slop, "AntiSlopChecker", RecordingChecker)

    quality = await engine_without_external_io._check_quality(
        {"content": CHAPTER_CONTENT, "word_count": len(CHAPTER_CONTENT)},
        _context(reference_mode, reference_ids),
        chapter_number=2,
    )

    assert quality is not None
    assert captured_ids == expected_ids
    assert [call.args[1][0] for call in passage_query.call_args_list] == expected_ids
