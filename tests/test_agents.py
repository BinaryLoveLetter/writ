"""
M131: 8 Agent 单元测试 — mock LLM，覆盖 fallback 路径和核心逻辑
"""
import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from web.api.services.agents import (
    PlannerAgent, ObserverAgent, ReaderAgent, VerifierAgent,
    CriticAgent, EditorAgent, NormalizerAgent, RadarAgent,
    multi_profile_review, READER_PROFILES,
)


# ── PlannerAgent ──────────────────────────────────────────────

class TestPlannerAgent:

    def test_fallback_plan_returns_valid_structure(self):
        agent = PlannerAgent(llm_client=None)
        result = agent._fallback_plan(5, "主角进入秘境", "climax")
        assert result["chapter_intent"] == "第5章：推进主线剧情"
        assert result["reader_experience"] == "从绝望到燃，翻盘后还觉得意犹未尽"
        assert isinstance(result["must_include"], list)
        assert isinstance(result["key_scenes"], list)

    def test_fallback_plan_rhythm_types(self):
        agent = PlannerAgent(llm_client=None)
        for rhythm in ["opening", "climax", "revelation", "cooldown", "transition"]:
            result = agent._fallback_plan(1, "", rhythm)
            assert "reader_experience" in result
            assert "key_scenes" in result

    def test_fallback_plan_unknown_rhythm_defaults_to_transition(self):
        agent = PlannerAgent(llm_client=None)
        result = agent._fallback_plan(1, "", "unknown_rhythm")
        assert result["reader_experience"] == "感觉剧情在推进，新悬念让人想继续看"

    @pytest.mark.asyncio
    async def test_plan_chapter_without_llm(self):
        agent = PlannerAgent(llm_client=None)
        context = {"chapter_outline": {"outline": "测试大纲"}, "rhythm_type": "opening"}
        result = await agent.plan_chapter(1, context)
        assert "chapter_intent" in result
        assert "key_scenes" in result

    @pytest.mark.asyncio
    async def test_plan_chapter_observation_mode_without_llm(self):
        agent = PlannerAgent(llm_client=None)
        context = {
            "chapter_outline": {"outline": "抢走橡皮的那个课间"},
            "genre_profile": {"name": "纪实"},
            "novel": {"genre": "纪实", "writing_style": "纪实白描", "target_chapters": 210},
            "rhythm_type": "transition",
        }
        result = await agent.plan_chapter(1, context)
        assert result["chapter_intent"] == "第1篇：围绕题目呈现一个具体人性观察"
        assert "说教总结" in result["must_exclude"]
        assert "观察录节奏" in result["pacing_note"]

    @pytest.mark.asyncio
    async def test_plan_chapter_with_llm_success(self):
        mock_llm = AsyncMock()
        mock_llm.async_generate_json.return_value = {
            "chapter_intent": "测试意图",
            "reader_experience": "测试体验",
            "must_include": ["元素1"],
            "must_exclude": [],
            "emotion_arc": "平静→紧张",
            "key_scenes": [{"scene": "场景1", "purpose": "目的1", "emotion": "紧张", "reader_reaction": "心跳加速", "technique": "短句加速"}],
            "hooks_to_advance": [],
            "character_focus": [],
            "pacing_note": "快节奏"
        }
        agent = PlannerAgent(llm_client=mock_llm)
        result = await agent.plan_chapter(1, {"chapter_outline": "大纲", "rhythm_type": "transition"})
        assert result["chapter_intent"] == "测试意图"

    @pytest.mark.asyncio
    async def test_plan_chapter_llm_failure_falls_back(self):
        mock_llm = AsyncMock()
        mock_llm.async_generate_json.side_effect = Exception("LLM error")
        agent = PlannerAgent(llm_client=mock_llm)
        result = await agent.plan_chapter(1, {"chapter_outline": "大纲"})
        assert "chapter_intent" in result


# ── ObserverAgent ─────────────────────────────────────────────

class TestObserverAgent:

    def test_fallback_observe_extracts_characters(self):
        agent = ObserverAgent(llm_client=None)
        content = "林凡说道：'我来了。'苏瑶冷声道：'你终于来了。'"
        result = agent._fallback_observe(content, 3)
        assert isinstance(result["new_characters"], list)
        assert isinstance(result["location_changes"], list)
        assert isinstance(result["foreshadowing"], list)

    @pytest.mark.asyncio
    async def test_observe_without_llm(self):
        agent = ObserverAgent(llm_client=None)
        result = await agent.observe("测试内容", 1, {})
        assert "new_characters" in result

    @pytest.mark.asyncio
    async def test_observe_with_llm_success(self):
        mock_llm = AsyncMock()
        mock_llm.async_generate_json.return_value = {
            "new_characters": [{"name": "测试角色", "identity": "路人", "first_appearance": 1}],
            "location_changes": [],
            "item_changes": [],
            "relationship_changes": [],
            "power_changes": [],
            "timeline_events": [],
            "foreshadowing": []
        }
        agent = ObserverAgent(llm_client=mock_llm)
        result = await agent.observe("章节内容", 1, {})
        assert result["new_characters"][0]["name"] == "测试角色"


# ── ReaderAgent ───────────────────────────────────────────────

class TestReaderAgent:

    def test_binge_reader_rule_based_short_hooks(self):
        agent = ReaderAgent(llm_client=None, profile="binge_reader")
        content = "这是一段普通文本，没有悬念结尾。"
        result = agent._rule_based_simulate(content, {})
        assert 1 <= result["score"] <= 10
        assert result["profile"] == "binge_reader"

    def test_binge_reader_rule_based_long_content(self):
        agent = ReaderAgent(llm_client=None, profile="binge_reader")
        content = "x" * 6000
        result = agent._rule_based_simulate(content, {})
        assert any("注水" in c for c in result["concerns"])

    def test_lore_hound_many_pending_hooks(self):
        agent = ReaderAgent(llm_client=None, profile="lore_hound")
        hooks = [{"status": "planted", "description": f"伏笔{i}"} for i in range(7)]
        result = agent._rule_based_simulate("内容", {"truth_files": {"pending_hooks": {"hooks": hooks}}})
        assert any("伏笔" in c for c in result["concerns"])

    def test_character_fan_sparse_dialogue(self):
        agent = ReaderAgent(llm_client=None, profile="character_fan")
        result = agent._rule_based_simulate("没有对话的纯叙述文本。", {})
        assert any("对话" in c for c in result["concerns"])

    def test_casual_reader_ai_words(self):
        agent = ReaderAgent(llm_client=None, profile="casual_reader")
        content = "他不禁感叹，竟然如此，赫然发现，陡然转身。"
        result = agent._rule_based_simulate(content, {})
        assert any("AI" in c for c in result["concerns"])

    def test_normalize_response_clamps_score(self):
        agent = ReaderAgent(llm_client=None, profile="binge_reader")
        result = agent._normalize_response({"score": 99, "will_continue": "是"})
        assert result["score"] == 10

    def test_normalize_response_empty_dict(self):
        agent = ReaderAgent(llm_client=None, profile="binge_reader")
        result = agent._normalize_response({})
        assert result["score"] == 5

    @pytest.mark.asyncio
    async def test_multi_profile_review(self):
        result = await multi_profile_review("测试章节内容", {})
        assert "average_score" in result
        assert "continue_rate" in result
        assert len(result["profiles"]) == len(READER_PROFILES)


# ── VerifierAgent ─────────────────────────────────────────────

class TestVerifierAgent:

    def test_rule_based_verify_normal(self):
        agent = VerifierAgent(llm_client=None)
        result = agent._rule_based_verify("原始文本" * 100, "修改后文本" * 100, [], [])
        assert result["verified"] is True

    def test_rule_based_verify_too_short(self):
        agent = VerifierAgent(llm_client=None)
        result = agent._rule_based_verify("原始文本" * 100, "短", [], [])
        assert result["verified"] is False
        assert any("过短" in i for i in result["new_issues"])

    def test_rule_based_verify_too_long(self):
        agent = VerifierAgent(llm_client=None)
        original = "原始文本" * 100
        patched = "修改后文本" * 200
        result = agent._rule_based_verify(original, patched, [], [])
        assert result["verified"] is False
        assert any("过长" in i for i in result["new_issues"])

    @pytest.mark.asyncio
    async def test_verify_without_llm(self):
        agent = VerifierAgent(llm_client=None)
        result = await agent.verify("原始" * 50, "修改" * 50, [], [])
        assert "verified" in result


# ── CriticAgent ───────────────────────────────────────────────

class TestCriticAgent:

    def test_rule_based_evaluate_knowledge_conflict(self):
        agent = CriticAgent(llm_client=None)
        truth_files = {
            "character_matrix": {
                "characters": [{"name": "林凡", "knowledge_boundary": ["秘境入口"]}]
            }
        }
        content = "林凡知道秘境入口的位置。"
        result = agent._rule_based_evaluate(content, truth_files, 1)
        assert len(result) >= 1
        assert any("知识" in str(i.description) or "knowledge" in i.subcategory for i in result)

    def test_rule_based_evaluate_consumed_item(self):
        agent = CriticAgent(llm_client=None)
        truth_files = {
            "resource_ledger": {
                "items": [{"name": "九转丹", "status": "已消耗"}]
            }
        }
        content = "林凡拿出九转丹吞了下去。"
        result = agent._rule_based_evaluate(content, truth_files, 1)
        assert any("消耗" in i.description or "resource" in i.subcategory for i in result)

    def test_rule_based_evaluate_no_issues(self):
        agent = CriticAgent(llm_client=None)
        result = agent._rule_based_evaluate("普通内容", {}, 1)
        assert result == []

    @pytest.mark.asyncio
    async def test_evaluate_without_llm(self):
        agent = CriticAgent(llm_client=None)
        result = await agent.evaluate("测试内容", {"truth_files": {}})
        assert isinstance(result, list)


# ── EditorAgent ───────────────────────────────────────────────

class TestEditorAgent:

    def test_fallback_patches_with_matching_evidence(self):
        agent = EditorAgent(llm_client=None)
        issue = MagicMock()
        issue.evidence = "原文片段需要修改"
        issue.suggestion = "修改后的文本"
        issue.description = "测试问题"
        issue.severity = "critical"
        content = "这是原文片段需要修改的部分。"
        result = agent._fallback_patches(content, [issue])
        assert len(result) >= 1
        assert result[0].search_text == "原文片段需要修改"

    def test_fallback_patches_no_match(self):
        agent = EditorAgent(llm_client=None)
        issue = MagicMock()
        issue.evidence = "不存在的片段"
        issue.suggestion = "替换文本"
        issue.description = "测试"
        result = agent._fallback_patches("完全不同的内容", [issue])
        assert result == []

    @pytest.mark.asyncio
    async def test_generate_patches_empty_issues(self):
        agent = EditorAgent(llm_client=None)
        result = await agent.generate_patches("内容", [])
        assert result == []


# ── NormalizerAgent ───────────────────────────────────────────

class TestNormalizerAgent:

    @pytest.mark.asyncio
    async def test_normalize_short_content(self):
        agent = NormalizerAgent(llm_client=None)
        result = await agent.normalize("短文本", target_length=3000)
        assert any(i["type"] == "word_count_short" for i in result["issues"])

    @pytest.mark.asyncio
    async def test_normalize_long_content(self):
        agent = NormalizerAgent(llm_client=None)
        content = "这是一段很长的文本。" * 500
        result = await agent.normalize(content, target_length=1000)
        assert any(i["type"] == "word_count_long" for i in result["issues"])

    @pytest.mark.asyncio
    async def test_normalize_uniform_paragraphs(self):
        agent = NormalizerAgent(llm_client=None)
        paras = ["这是一段均匀长度的段落内容。" * 3] * 6
        content = "\n\n".join(paras)
        result = await agent.normalize(content, target_length=len(content))
        uniformity_issues = [i for i in result["issues"] if i["type"] == "paragraph_uniformity"]
        assert len(uniformity_issues) >= 1

    @pytest.mark.asyncio
    async def test_normalize_splits_long_paragraphs(self):
        agent = NormalizerAgent(llm_client=None)
        long_para = "这是一句话。" * 100
        result = await agent.normalize(long_para, target_length=len(long_para))
        long_issues = [i for i in result["issues"] if i["type"] == "paragraph_too_long"]
        assert len(long_issues) >= 1

    @pytest.mark.asyncio
    async def test_normalize_dialogue_sparse(self):
        agent = NormalizerAgent(llm_client=None)
        content = "这是一段纯叙述文本，没有任何对话。" * 20
        result = await agent.normalize(content, target_length=len(content))
        assert any(i["type"] == "dialogue_sparse" for i in result["issues"])


# ── RadarAgent ────────────────────────────────────────────────

class TestRadarAgent:

    def test_fallback_analysis_returns_structure(self):
        agent = RadarAgent(llm_client=None)
        result = agent._fallback_analysis("玄幻")
        assert "hot_genres" in result
        assert "reader_preferences" in result
        assert "cool_point_ranking" in result
        assert "outdated_tropes" in result
        assert "innovation_suggestions" in result

    def test_fallback_analysis_includes_genre(self):
        agent = RadarAgent(llm_client=None)
        result = agent._fallback_analysis("赛博朋克")
        genres = [g["genre"] for g in result["hot_genres"]]
        assert "赛博朋克" in genres

    def test_fallback_analysis_default_genres(self):
        agent = RadarAgent(llm_client=None)
        result = agent._fallback_analysis("")
        assert len(result["hot_genres"]) >= 5

    @pytest.mark.asyncio
    async def test_analyze_market_without_llm(self):
        agent = RadarAgent(llm_client=None)
        result = await agent.analyze_market("都市")
        assert "hot_genres" in result

    @pytest.mark.asyncio
    async def test_analyze_market_with_llm_failure(self):
        mock_llm = AsyncMock()
        mock_llm.async_generate_json.side_effect = Exception("LLM error")
        agent = RadarAgent(llm_client=mock_llm)
        result = await agent.analyze_market("玄幻")
        assert "hot_genres" in result
