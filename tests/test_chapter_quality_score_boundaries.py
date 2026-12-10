"""自然度规则分采用百分制，低于阈值才润色；所有外部调用均隔离。"""

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


CHAPTER_CONTENT = "本书正文标记：雨停后，林川收好旧钥匙，门外再次响起了敲门声。"
POLISHED_CONTENT = "本书润色结果：雨已经停了。林川把旧钥匙放回口袋，听见门外又响起三声敲门声。"
REFERENCE_MARKER = "不应进入提示词的陈旧外部参考标记"


@pytest.fixture
def isolated_quality_engine(monkeypatch):
    """不构造真实路由器，不允许测试读写数据库或调用外部模型。"""
    import llm_client
    from web import database
    from web.api.services import agents, anti_slop, chapter_character_audit, chapter_engine
    from web.api.services import temporal_knowledge_graph

    def forbid_external_io(*args, **kwargs):
        pytest.fail("评分边界测试不允许真实数据库或模型调用")

    async def forbid_async_external_io(*args, **kwargs):
        pytest.fail("评分边界测试不允许真实数据库或模型调用")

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
    monkeypatch.setattr(anti_slop.AntiSlopChecker, "check", Mock(return_value=[]))
    monkeypatch.setattr(anti_slop.AntiSlopChecker, "get_slop_score", Mock(return_value=0))

    normalizer = SimpleNamespace(normalize=AsyncMock(return_value={"was_fixed": False, "issues": []}))
    monkeypatch.setattr(agents, "NormalizerAgent", Mock(return_value=normalizer))

    engine = chapter_engine.ChapterGenerationEngine.__new__(chapter_engine.ChapterGenerationEngine)
    engine.config = SimpleNamespace(
        novel_id="novel-quality-boundaries",
        chapter_length=1000,
        enable_quality_check=True,
        enable_ai_detection=False,
        max_retries=1,
    )
    engine._quality_threshold = 60
    engine._quality_self_check_threshold = 80
    engine.quality_results = {}
    engine._update_task_phase = Mock()
    engine._calc_coherence = Mock(return_value=80)
    engine._calc_consistency = Mock(return_value=80)
    engine.llm_router = SimpleNamespace(async_generate_text=AsyncMock(return_value=POLISHED_CONTENT))
    return engine


def _quality(ai_score, overall_score=80):
    from web.api.services.novel_generator import ChapterQuality

    return ChapterQuality(
        ai_score=ai_score,
        coherence_score=45,
        consistency_score=50,
        overall_score=overall_score,
    )


def _context():
    return {
        "novel": {
            "id": "novel-quality-boundaries",
            "genre": "悬疑",
            "reference_mode": "off",
            "reference_ids": "ref-retained",
        },
        "truth_files": {},
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ai_score, should_polish",
    [(None, False), (0, True), (59, True), (60, False), (100, False)],
)
async def test_polish_uses_naturalness_score_boundaries(
    isolated_quality_engine, caplog, ai_score, should_polish
):
    engine = isolated_quality_engine
    quality = None if ai_score is None else _quality(ai_score)

    with caplog.at_level(logging.INFO, logger="web.api.services.chapter_engine"):
        result = await engine._phase_postprocess(
            {"content": CHAPTER_CONTENT, "word_count": len(CHAPTER_CONTENT)},
            _context(),
            "task-quality-boundaries",
            "transition",
            quality,
        )

    if should_polish:
        engine.llm_router.async_generate_text.assert_awaited_once()
        assert result["content"] == POLISHED_CONTENT
        assert result["word_count"] == len(POLISHED_CONTENT)
        assert f"自然度规则评分{ai_score:.1f}/100" in caplog.text
        assert "<60" in caplog.text
    else:
        engine.llm_router.async_generate_text.assert_not_awaited()
        assert result["content"] == CHAPTER_CONTENT
        assert result["word_count"] == len(CHAPTER_CONTENT)


@pytest.mark.asyncio
@pytest.mark.parametrize("ai_score", [0, 59])
@pytest.mark.parametrize("reference_field", ["reference_styles", "reference_style"])
async def test_low_score_polish_keeps_off_reference_guard(
    isolated_quality_engine, ai_score, reference_field
):
    engine = isolated_quality_engine
    context = _context()
    context[reference_field] = REFERENCE_MARKER

    await engine._phase_postprocess(
        {"content": CHAPTER_CONTENT},
        context,
        "task-quality-reference-guard",
        "transition",
        _quality(ai_score),
    )

    engine.llm_router.async_generate_text.assert_awaited_once()
    prompt = engine.llm_router.async_generate_text.await_args.kwargs["prompt"]
    assert REFERENCE_MARKER not in prompt
    assert "本书正文标记" in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize("ai_score", [0, 59, 100])
async def test_retry_feedback_uses_hundred_point_naturalness_scale(
    isolated_quality_engine, ai_score
):
    engine = isolated_quality_engine
    quality = _quality(ai_score, overall_score=40)
    engine._check_quality = AsyncMock(return_value=quality)
    chapter_data = {"content": CHAPTER_CONTENT}

    result = await engine._phase_quality_check(
        chapter_data, _context(), 1, "task-quality-feedback", retry=0
    )

    assert result[:4] == (chapter_data, quality, None, True)
    feedback = result[4]
    assert f"自然度规则评分（越高越自然）: {ai_score:.1f}/100" in feedback
    assert "连贯性: 45.0/100" in feedback
    assert "一致性: 50.0/100" in feedback


@pytest.mark.asyncio
@pytest.mark.parametrize("indicator_count, expected_score", [(0, 100), (4, 60), (10, 0)])
async def test_rule_naturalness_direction_and_existing_warning_threshold(
    isolated_quality_engine, indicator_count, expected_score
):
    indicators = [
        "首先", "其次", "最后", "总之", "综上所述", "总而言之",
        "值得注意的是", "显而易见", "毫无疑问", "值得一提的是",
    ]
    content = CHAPTER_CONTENT + "，".join(indicators[:indicator_count])

    quality = await isolated_quality_engine._check_quality(
        {"content": content, "word_count": len(content)}, _context(), chapter_number=1
    )

    assert quality.ai_score == expected_score
    assert ("AI感较强，建议人工润色" in quality.issues) is (expected_score < 60)
    assert quality.overall_score == pytest.approx(expected_score * 0.3 + 80 * 0.2 + 80 * 0.2 + 60 * 0.3)


def test_naturalness_schema_is_rule_score_not_detection_probability():
    from web.api.services.novel_generator import ChapterQuality

    score_schema = ChapterQuality.model_json_schema()["properties"]["ai_score"]

    assert score_schema["minimum"] == 0
    assert score_schema["maximum"] == 100
    assert "越高越自然" in score_schema["description"]
    assert "非检测概率" in score_schema["description"]
