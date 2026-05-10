from web.api.services.chapter_character_format import format_character_info
from web.api.services.chapter_engine import ChapterGenerationEngine


def test_format_character_info_defaults_to_unknown_name():
    assert format_character_info({}) == "- 未知"


def test_format_character_info_includes_prompt_sections():
    character = {
        "name": "林轩",
        "personality": "沉稳坚韧",
        "description": "青云山弟子",
        "surface_goal": "找到旧信来源",
        "stage_goal": "进入密室",
        "deep_obsession": "查明家族真相",
        "arc_type": "从犹疑到担当",
        "speech_habits": "我会去",
        "speech_examples": "这件事交给我",
        "power_level": "筑基",
        "power_ceiling": "元婴",
        "power_cost": "消耗灵识",
    }

    formatted = format_character_info(character)

    assert formatted.splitlines() == [
        "- 林轩",
        "  性格：沉稳坚韧",
        "  描述：青云山弟子",
        "  【目标层】表层目标：找到旧信来源 | 阶段目标：进入密室 | 深层执念：查明家族真相",
        "  成长弧线：从犹疑到担当",
        "  【语言标记】口头禅/语癖：我会去 | 示例台词：这件事交给我",
        "  【战力体系】当前实力：筑基 | 天花板：元婴 | 代价：消耗灵识",
    ]


def test_legacy_engine_character_format_entrypoint_still_matches():
    character = {
        "name": "苏婉",
        "speech_habits": "先看证据",
        "power_level": "练气",
    }

    assert ChapterGenerationEngine._format_character_info(character) == format_character_info(character)
