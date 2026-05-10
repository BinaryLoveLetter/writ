from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_quality_metrics import calc_coherence, calc_consistency


def test_calc_coherence_returns_low_score_for_single_paragraph():
    assert calc_coherence("只有一个段落，没有换行。", {}) == 50.0


def test_calc_coherence_rewards_transitions_summary_overlap_dialogue_and_outline():
    content = "\n".join(
        [
            "林轩在山门前发现旧信，密室线索重新浮现。",
            "然而他没有立刻声张，而是把旧信递给苏婉。",
            "苏婉说：“这封旧信指向青云山后的密室。”",
            "风声掠过山阶，远处守卫仍旧没有察觉。",
            "随后两人决定按照旧信进入密室，寻找下一处线索。",
        ]
    )
    context = {
        "previous_summary": "上一章林轩发现旧信，旧信指向青云山后的密室，苏婉也察觉线索异常。",
        "outline": {"outline": "林轩和苏婉根据旧信进入密室寻找线索"},
    }

    score = calc_coherence(content, context)

    assert score > 90
    assert score == ChapterGenerationEngine._calc_coherence(content, context)


def test_calc_consistency_uses_context_characters_when_truth_files_missing():
    content = "林轩说：“我会去！”他拿出青玉令，开始修炼新的功法。"
    context = {
        "characters": [
            {
                "name": "林轩",
                "speech_habits": "我会去",
                "personality": "热情开朗",
                "current_power": "筑基",
            }
        ],
        "novel": {"genre": "玄幻"},
    }

    score = calc_consistency(content, context)

    assert score > 80
    assert score == ChapterGenerationEngine._calc_consistency(content, context)


def test_calc_consistency_penalizes_consumed_resource_reuse():
    content = "林轩取出青玉令，准备重新开启阵门。"
    context = {
        "truth_files": {
            "character_matrix": {
                "characters": [{"name": "林轩", "current_power": "筑基"}],
            },
            "resource_ledger": {
                "items": [{"name": "青玉令", "status": "已消耗"}],
            },
        }
    }

    score = calc_consistency(content, context)

    assert score < 70


def test_calc_consistency_defaults_when_no_characters():
    assert calc_consistency("没有角色设定时返回中性分。", {}) == 75.0
