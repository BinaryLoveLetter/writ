import pytest

from web.api.services.chapter_task_registry import ChapterTaskRegistry
from web.api.services.novel_generator import ChapterQuality, GenerationConfig, QualityIssue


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


def _make_engine_for_phase_tests():
    from web.api.services import chapter_engine

    engine = chapter_engine.ChapterGenerationEngine.__new__(chapter_engine.ChapterGenerationEngine)
    engine.config = GenerationConfig(
        novel_id="novel-1",
        total_chapters=3,
        enable_quality_check=True,
        max_retries=1,
    )
    engine.quality_results = {}
    engine._quality_threshold = 60
    engine._quality_self_check_threshold = 80
    engine._task_registry = ChapterTaskRegistry()
    engine._lifecycles = {}
    return engine


def test_phase_rule_audit_respects_retry_configuration():
    engine = _make_engine_for_phase_tests()
    chapter_data = {"content": "raw chapter"}
    context = {"novel": {"id": "novel-1"}}
    engine._rule_based_audit = lambda content, context: [
        {
            "type": "meta_info_leak",
            "severity": "critical",
            "description": "critical rule issue",
        }
    ]

    engine.config.auto_retry = False
    assert engine._phase_rule_audit(chapter_data, context, "task-1", retry=0) is None

    engine.config.auto_retry = True
    engine.config.max_retries = 0
    assert engine._phase_rule_audit(chapter_data, context, "task-1", retry=0) is None

    engine.config.max_retries = 1
    feedback = engine._phase_rule_audit(chapter_data, context, "task-1", retry=0)
    assert "critical rule issue" in feedback


def test_phase_rule_audit_attaches_publish_compliance_summary():
    engine = _make_engine_for_phase_tests()
    chapter_data = {
        "chapter_number": 1,
        "title": "第一章 风起",
        "content": "林轩推开石门。",
    }
    context = {"novel": {"id": "novel-1"}}
    engine._update_task_phase = lambda task_id, phase: None

    feedback = engine._phase_rule_audit(chapter_data, context, "task-1", retry=0)

    assert feedback
    assert chapter_data["publish_compliance"]["platform"] == "qidian"
    assert chapter_data["publish_compliance"]["status"] == "BLOCKED"
    assert chapter_data["publish_compliance"]["critical_count"] >= 1


def test_phase_rule_audit_attaches_story_scale_quality_summary():
    engine = _make_engine_for_phase_tests()
    chapter_data = {
        "chapter_number": 11,
        "title": "尾声前夜",
        "content": "真正的秘密尚未揭开。无人知道更大的秘密，这只是开始。",
    }
    context = {
        "novel": {"id": "novel-1", "target_chapters": 12},
        "story_scale_context_pack_meta": {
            "mode": "short_form",
            "label": "短篇/短故事",
            "stage": "终局回收与完结兑现阶段",
            "total_chapters": 12,
        },
    }

    feedback = engine._phase_rule_audit(chapter_data, context, "task-1", retry=0)

    assert feedback is None
    assert chapter_data["story_scale_quality"]["mode"] == "short_form"
    assert chapter_data["story_scale_quality"]["warning_count"] == 1
    assert chapter_data["story_scale_quality"]["issues"][0]["type"] == "story_scale_short_closure_risk"


def test_phase_rule_audit_strict_publish_gate_blocks_after_retry_budget():
    from web.api.services.chapter_engine import PublishGateBlockedError

    engine = _make_engine_for_phase_tests()
    engine.config.strict_publish_gate = True
    engine.config.auto_retry = True
    engine.config.max_retries = 0
    chapter_data = {
        "chapter_number": 1,
        "title": "第一章 风起",
        "content": "林轩推开石门。",
    }
    context = {"novel": {"id": "novel-1"}}
    engine._update_task_phase = lambda task_id, phase: None

    with pytest.raises(PublishGateBlockedError, match="起点发布闸门"):
        engine._phase_rule_audit(chapter_data, context, "task-1", retry=0)

    assert chapter_data["publish_compliance"]["status"] == "BLOCKED"


@pytest.mark.asyncio
async def test_call_ai_api_injects_long_serial_context_pack(monkeypatch):
    from web.api.services import chapter_engine

    engine = _make_engine_for_phase_tests()
    engine.config.chapter_length = 1000
    captured = {}

    class FakeLLMClient:
        async def async_generate_text(self, **kwargs):
            return "林轩抬头看见旧碑裂开，灵脉低鸣。"

    class FakeRouter:
        def get_client(self, task_name):
            return FakeLLMClient()

    def fake_assemble_chapter_prompt(**kwargs):
        captured.update(kwargs)
        return {
            "full_prompt": "prompt",
            "system_prompt": "system",
            "static_prefix": "",
            "dynamic_zone": "",
            "sections": {"estimated_tokens": 1},
        }

    monkeypatch.setattr(
        chapter_engine.PromptAssembler,
        "assemble_chapter_prompt",
        fake_assemble_chapter_prompt,
    )
    engine.llm_router = FakeRouter()
    context = {
        "novel": {"genre": "玄幻", "target_chapters": 3334},
        "outline": {"title": "第一章", "outline": "推进旧碑裂纹。"},
        "previous_summary": "前情摘要",
        "long_serial_context_pack": "## 千万字长篇生产上下文包\n必须推进主线。",
    }

    result = await engine._call_ai_api("novel-1", 1, context)

    assert result["chapter_number"] == 1
    assert "千万字长篇生产上下文包" in captured["main_promise_check"]


@pytest.mark.asyncio
async def test_call_ai_api_injects_story_scale_context_pack(monkeypatch):
    from web.api.services import chapter_engine

    engine = _make_engine_for_phase_tests()
    engine.config.chapter_length = 1000
    captured = {}

    class FakeLLMClient:
        async def async_generate_text(self, **kwargs):
            return "雨停以后，林轩把借来的时间还给了钟楼。"

    class FakeRouter:
        def get_client(self, task_name):
            return FakeLLMClient()

    def fake_assemble_chapter_prompt(**kwargs):
        captured.update(kwargs)
        return {
            "full_prompt": "prompt",
            "system_prompt": "system",
            "static_prefix": "",
            "dynamic_zone": "",
            "sections": {"estimated_tokens": 1},
        }

    monkeypatch.setattr(
        chapter_engine.PromptAssembler,
        "assemble_chapter_prompt",
        fake_assemble_chapter_prompt,
    )
    engine.llm_router = FakeRouter()
    context = {
        "novel": {"genre": "都市奇幻", "target_chapters": 12},
        "outline": {"title": "尾声", "outline": "主角归还借来的时间。"},
        "previous_summary": "前情摘要",
        "story_scale_context_pack": "## 短篇闭环生产上下文包\n结尾优先情绪余味。",
    }

    result = await engine._call_ai_api("novel-1", 12, context)

    assert result["chapter_number"] == 12
    assert "短篇闭环生产上下文包" in captured["main_promise_check"]


async def test_phase_quality_check_returns_agent_revised_chapter_data():
    engine = _make_engine_for_phase_tests()
    critical_issue = QualityIssue(
        category="plot",
        subcategory="continuity",
        severity="critical",
        description="critical continuity issue",
        evidence="old content",
        suggestion="revised content",
    )
    revised = {"title": "Chapter", "content": "revised content", "word_count": 15}
    calls = {"quality": 0}

    async def fake_check_quality(chapter_data, context, chapter_number):
        calls["quality"] += 1
        if calls["quality"] == 1:
            return ChapterQuality(
                ai_score=80,
                coherence_score=80,
                consistency_score=80,
                overall_score=85,
                detailed_issues=[critical_issue],
            )
        return ChapterQuality(
            ai_score=90,
            coherence_score=90,
            consistency_score=90,
            overall_score=92,
            detailed_issues=[],
        )

    async def fake_revise(chapter_data, context, issues):
        return revised

    engine._check_quality = fake_check_quality
    engine._agent_collaborative_revise = fake_revise
    engine._update_task_phase = lambda task_id, phase: None

    chapter_data, quality, self_check, should_retry, feedback = await engine._phase_quality_check(
        {"title": "Chapter", "content": "old content", "word_count": 11},
        {"novel": {"id": "novel-1"}},
        1,
        "task-1",
        retry=0,
    )

    assert chapter_data is revised
    assert quality.overall_score == 92
    assert self_check is None
    assert should_retry is False
    assert feedback == ""


async def test_generate_single_chapter_preserves_initial_retry_feedback(monkeypatch):
    engine = _make_engine_for_phase_tests()
    from web.api.services import chapter_engine

    monkeypatch.setattr(
        chapter_engine,
        "create_artifact",
        lambda **kwargs: {"id": f"artifact-{kwargs['artifact_type']}", **kwargs},
    )
    seen = {}

    engine._make_task_id = lambda novel_id, chapter_number: "task-1"
    engine._register_task = lambda task_id, chapter_number, novel_id: None
    engine._cleanup_task = lambda task_id: None

    async def fake_prepare(novel_id, chapter_number, task_id):
        return {"novel": {"id": novel_id}}, "normal"

    async def fake_generate(context, chapter_number, novel_id, task_id, feedback):
        seen["feedback"] = feedback
        return {"title": "Chapter", "content": "content", "word_count": 7}

    engine._phase_prepare_context = fake_prepare
    engine._phase_generate = fake_generate
    engine._phase_rule_audit = lambda chapter_data, context, task_id, retry: None

    async def fake_quality(chapter_data, context, chapter_number, task_id, retry):
        seen["retry"] = retry
        return chapter_data, None, None, False, ""

    async def fake_postprocess(chapter_data, context, task_id, rhythm_type, quality):
        return chapter_data

    async def fake_save(chapter_data, novel_id, chapter_number, task_id, self_check_result, quality):
        return {"chapter_number": chapter_number, "word_count": chapter_data["word_count"]}

    engine._phase_quality_check = fake_quality
    engine._phase_postprocess = fake_postprocess
    engine._phase_save_and_finalize = fake_save

    result = await engine.generate_single_chapter(
        1,
        "novel-1",
        retry_count=1,
        quality_feedback="carry this feedback",
    )

    assert result["chapter_number"] == 1
    assert result["word_count"] == 7
    assert "lifecycle" in result
    assert result["lifecycle"]["success"] is True
    assert seen == {"feedback": "carry this feedback", "retry": 1}


async def test_generate_single_chapter_quality_retry_does_not_break_lifecycle(monkeypatch):
    engine = _make_engine_for_phase_tests()
    from web.api.services import chapter_engine

    monkeypatch.setattr(
        chapter_engine,
        "create_artifact",
        lambda **kwargs: {"id": f"artifact-{kwargs['artifact_type']}", **kwargs},
    )
    seen_feedback = []

    engine._make_task_id = lambda novel_id, chapter_number: "task-1"
    engine._register_task = lambda task_id, chapter_number, novel_id: None
    engine._cleanup_task = lambda task_id: None

    async def fake_prepare(novel_id, chapter_number, task_id):
        return {"novel": {"id": novel_id}}, "normal"

    async def fake_generate(context, chapter_number, novel_id, task_id, feedback):
        seen_feedback.append(feedback)
        return {"title": "Chapter", "content": "content", "word_count": 7}

    engine._phase_prepare_context = fake_prepare
    engine._phase_generate = fake_generate
    engine._phase_rule_audit = lambda chapter_data, context, task_id, retry: None

    low_quality = ChapterQuality(
        ai_score=70,
        coherence_score=45,
        consistency_score=40,
        overall_score=42,
        detailed_issues=[],
    )

    async def fake_quality(chapter_data, context, chapter_number, task_id, retry):
        if retry == 0:
            return chapter_data, low_quality, None, True, "quality feedback"
        return chapter_data, None, None, False, ""

    async def fake_postprocess(chapter_data, context, task_id, rhythm_type, quality):
        return chapter_data

    async def fake_save(chapter_data, novel_id, chapter_number, task_id, self_check_result, quality):
        return {"chapter_number": chapter_number, "word_count": chapter_data["word_count"]}

    engine._phase_quality_check = fake_quality
    engine._phase_postprocess = fake_postprocess
    engine._phase_save_and_finalize = fake_save

    result = await engine.generate_single_chapter(1, "novel-1")

    assert result["chapter_number"] == 1
    assert seen_feedback == ["", "quality feedback"]
    assert result["lifecycle"]["retry_count"] == 1
    assert result["lifecycle"]["retry_reason"] == "quality feedback"
