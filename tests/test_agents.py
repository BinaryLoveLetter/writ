import json
from types import SimpleNamespace

import pytest


class FakeLLM:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    async def async_generate_json(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


@pytest.mark.asyncio
async def test_planner_agent_uses_llm_json_response():
    from web.api.services.agents.planner_agent import PlannerAgent

    response = {
        "chapter_intent": "Advance the main conflict",
        "reader_experience": "Tense and curious",
        "must_include": ["signal"],
        "must_exclude": [],
        "emotion_arc": "calm -> tense",
        "key_scenes": [],
        "hooks_to_advance": [],
        "character_focus": ["Lin"],
        "pacing_note": "fast",
    }
    llm = FakeLLM(response=response)

    result = await PlannerAgent(llm_client=llm).plan_chapter(
        3,
        {
            "chapter_outline": {"title": "Ambush"},
            "truth_files": {"pending_hooks": {"hooks": []}},
            "genre_profile": {"name": "fantasy"},
            "characters": [{"name": "Lin"}],
        },
    )

    assert result == response
    assert llm.calls[0]["temperature"] == 0.4
    assert llm.calls[0]["max_tokens"] == 800


@pytest.mark.asyncio
async def test_planner_agent_falls_back_when_llm_fails():
    from web.api.services.agents.planner_agent import PlannerAgent

    result = await PlannerAgent(llm_client=FakeLLM(error=RuntimeError("boom"))).plan_chapter(
        1,
        {"chapter_outline": "Open with a chase", "rhythm_type": "opening"},
    )

    assert "chapter_intent" in result
    assert result["must_include"]
    assert result["key_scenes"]


@pytest.mark.asyncio
async def test_observer_agent_parses_json_string_response():
    from web.api.services.agents.observer_agent import ObserverAgent

    payload = {
        "new_characters": [{"name": "Mira", "identity": "scout", "first_appearance": 2}],
        "location_changes": [],
        "item_changes": [],
        "relationship_changes": [],
        "power_changes": [],
        "timeline_events": [{"event": "alarm raised", "order": 1}],
        "foreshadowing": [],
    }
    llm = FakeLLM(response=json.dumps(payload))

    result = await ObserverAgent(llm_client=llm).observe(
        "Mira raises the alarm.",
        2,
        {"truth_files": {"character_matrix": {"characters": {"Lin": {}}}}},
    )

    assert result == payload
    assert llm.calls[0]["temperature"] == 0.2


@pytest.mark.asyncio
async def test_reader_agent_normalizes_llm_review():
    from web.api.services.agents.reader_agent import ReaderAgent

    llm = FakeLLM(
        response={
            "score": 99,
            "favorite_part": "x" * 250,
            "least_favorite": "slow middle",
            "will_continue": "yes",
            "concerns": ["c1", "c2", "c3", "c4", "c5", "c6"],
            "suggestions": ["s1", "s2", "s3", "s4", "s5", "s6"],
            "one_liner": "y" * 150,
        }
    )

    result = await ReaderAgent(llm_client=llm, profile="binge_reader").simulate_reading(
        "A fast chapter with a hard ending.",
        {"chapter_number": 4, "genre_profile": {"name": "fantasy"}},
    )

    assert result["profile"] == "binge_reader"
    assert result["score"] == 10
    assert len(result["favorite_part"]) == 200
    assert result["concerns"] == ["c1", "c2", "c3", "c4", "c5"]
    assert result["suggestions"] == ["s1", "s2", "s3", "s4", "s5"]
    assert len(result["one_liner"]) == 100


@pytest.mark.asyncio
async def test_verifier_agent_maps_llm_fields_to_public_result():
    from web.api.services.agents.verifier_agent import VerifierAgent

    llm = FakeLLM(
        response={
            "verified": False,
            "original_issues_resolved": 1,
            "new_issues": ["new contradiction"],
            "overall_assessment": "Needs another pass",
        }
    )

    result = await VerifierAgent(llm_client=llm).verify(
        "original text",
        "patched text",
        [SimpleNamespace(search_text="old", replace_text="new", reason="fix")],
        [SimpleNamespace(description="issue")],
    )

    assert result == {
        "verified": False,
        "resolved_count": 1,
        "new_issues": ["new contradiction"],
        "assessment": "Needs another pass",
    }
    assert llm.calls[0]["max_tokens"] == 300


@pytest.mark.asyncio
async def test_critic_agent_converts_llm_issues_to_quality_issue_models():
    from web.api.services.agents.critic_agent import CriticAgent
    from web.api.services.novel_generator import QualityIssue

    llm = FakeLLM(
        response={
            "issues": [
                {
                    "category": "factual",
                    "subcategory": "resource_contradiction",
                    "severity": "critical",
                    "description": "Used an item that was consumed",
                    "evidence": "silver key",
                    "suggestion": "Remove the key usage",
                }
            ]
        }
    )

    result = await CriticAgent(llm_client=llm).evaluate(
        "Lin uses the silver key.",
        {"chapter_number": 5, "genre_profile": {"name": "fantasy"}},
    )

    assert len(result) == 1
    assert isinstance(result[0], QualityIssue)
    assert result[0].severity == "critical"
    assert result[0].evidence == "silver key"


@pytest.mark.asyncio
async def test_editor_agent_prioritizes_critical_issues_and_converts_patches():
    from web.api.services.agents.editor_agent import EditorAgent
    from web.api.services.novel_generator import QualityIssue, TextPatch

    issues = [
        QualityIssue(
            category="plot",
            subcategory="minor",
            severity="warning",
            description="low priority",
            evidence="old warning",
            suggestion="new warning",
        ),
        QualityIssue(
            category="factual",
            subcategory="resource_contradiction",
            severity="critical",
            description="critical issue",
            evidence="old critical",
            suggestion="new critical",
        ),
    ]
    llm = FakeLLM(
        response={
            "patches": [
                {
                    "search_text": "old critical",
                    "replace_text": "new critical",
                    "reason": "fix critical",
                }
            ]
        }
    )

    result = await EditorAgent(llm_client=llm).generate_patches(
        "old warning\nold critical",
        issues,
    )

    assert len(result) == 1
    assert isinstance(result[0], TextPatch)
    assert result[0].search_text == "old critical"
    assert "low priority" not in llm.calls[0]["prompt"]
    assert "critical issue" in llm.calls[0]["prompt"]


@pytest.mark.asyncio
async def test_editor_agent_fallback_creates_patch_from_matching_evidence():
    from web.api.services.agents.editor_agent import EditorAgent
    from web.api.services.novel_generator import QualityIssue

    issue = QualityIssue(
        category="plot",
        subcategory="continuity",
        severity="warning",
        description="continuity fix",
        evidence="the door stayed open",
        suggestion="the door clicked shut",
    )

    result = await EditorAgent().generate_patches(
        "Before, the door stayed open, after.",
        [issue],
    )

    assert len(result) == 1
    assert result[0].search_text == "the door stayed open"
    assert result[0].replace_text == "the door clicked shut"


@pytest.mark.asyncio
async def test_normalizer_agent_reports_length_and_dialogue_issues():
    from web.api.services.agents.normalizer_agent import NormalizerAgent

    result = await NormalizerAgent().normalize("short narration only", target_length=100)

    issue_types = {issue["type"] for issue in result["issues"]}
    assert "word_count_short" in issue_types
    assert "dialogue_sparse" in issue_types
    assert result["original_length"] == len("short narration only")
    assert result["fixed_content"] is None


@pytest.mark.asyncio
async def test_radar_agent_parses_json_string_response():
    from web.api.services.agents.radar_agent import RadarAgent

    payload = {
        "hot_genres": [{"genre": "fantasy", "heat": "high", "trend": "rising"}],
        "reader_preferences": ["fast pacing"],
        "cool_point_ranking": [{"type": "reversal", "popularity": 90}],
        "outdated_tropes": [],
        "innovation_suggestions": ["hybrid mystery"],
        "market_summary": "Fast hooks matter.",
    }
    llm = FakeLLM(response=json.dumps(payload))

    result = await RadarAgent(llm_client=llm).analyze_market("fantasy", "test-platform")

    assert result == payload
    assert llm.calls[0]["temperature"] == 0.5


@pytest.mark.asyncio
async def test_radar_agent_fallback_includes_requested_genre():
    from web.api.services.agents.radar_agent import RadarAgent

    result = await RadarAgent().analyze_market("cyberpunk")

    assert result["hot_genres"][0]["genre"] == "cyberpunk"
    assert result["market_summary"]
