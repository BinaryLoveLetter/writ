from web.api.services.story_scale_quality_audit import audit_story_scale_quality
from web.api.services.chapter_context_pack import build_story_scale_context_pack


def _issue_types(issues):
    return {issue["type"] for issue in issues}


def test_short_form_flags_overexpanded_setting():
    context = {
        "novel": {"target_chapters": 12},
        "chapter_number": 3,
        "story_scale_context_pack_meta": {
            "mode": "short_form",
            "total_chapters": 12,
        },
    }
    content = (
        "少年走进宗门，听见帝国、王朝、大陆、神界、境界、家族和联盟的传闻。"
        "每一个势力都像要展开新的故事。"
    )

    issues = audit_story_scale_quality(content, context)

    assert "story_scale_short_overexpansion" in _issue_types(issues)


def test_short_form_late_stage_flags_unclosed_hooks():
    context = {
        "novel": {"target_chapters": 12},
        "chapter_number": 11,
        "story_scale_context_pack_meta": {
            "mode": "short_form",
            "total_chapters": 12,
        },
    }
    content = "雨停了，但真正的秘密尚未揭开。无人知道更大的秘密，这只是开始。"

    issues = audit_story_scale_quality(content, context)

    assert "story_scale_short_closure_risk" in _issue_types(issues)


def test_medium_form_flags_payoff_debt():
    context = {
        "novel": {"target_chapters": 120},
        "chapter_number": 80,
        "story_scale_context_pack_meta": {
            "mode": "medium_form",
            "total_chapters": 120,
        },
    }
    content = "新的谜团牵出伏笔，旧线索背后还有秘密。疑点、暗示和悬念越来越多。"

    issues = audit_story_scale_quality(content, context)

    assert "story_scale_medium_payoff_debt" in _issue_types(issues)


def test_long_form_flags_arc_drift_when_active_arc_missing():
    context = {
        "novel": {"target_chapters": 500},
        "chapter_number": 220,
        "story_scale_context_pack_meta": {
            "mode": "long_form",
            "total_chapters": 500,
        },
        "story_arcs": [
            {
                "arc_name": "灵脉真相",
                "status": "active",
                "description": "查明守山人隐瞒的灵脉来源。",
            }
        ],
    }
    content = "林轩在街市吃了一碗面，又看了半日雨，直到夜色落满檐角。"

    issues = audit_story_scale_quality(content, context)

    assert "story_scale_long_arc_drift" in _issue_types(issues)


def test_mega_serial_flags_character_state_gap_and_missing_trackable_hook():
    context = {
        "novel": {"target_chapters": 3334},
        "chapter_number": 120,
        "story_scale_context_pack_meta": {
            "mode": "mega_serial",
            "total_chapters": 3334,
        },
        "character_states_text": "- 林轩 | 位置:旧碑前 | 状态:追查灵脉真相",
    }
    content = "雨水落在空街上，灯火渐渐熄灭。众人各自回屋，夜色安静下来。"

    issues = audit_story_scale_quality(content, context)
    issue_types = _issue_types(issues)

    assert "story_scale_mega_character_state_gap" in issue_types
    assert "story_scale_mega_trackable_hook_missing" in issue_types


def test_observation_record_profile_skips_webnovel_scale_audit():
    context = {
        "novel": {
            "genre": "纪实",
            "writing_style": "纪实白描",
            "target_chapters": 210,
        },
        "chapter_number": 120,
        "story_scale_context_pack_meta": {
            "mode": "observation_record",
            "total_chapters": 210,
        },
        "story_arcs": [
            {
                "arc_name": "入浊卷主线",
                "status": "active",
                "description": "现实接入期观察。",
            }
        ],
    }
    content = "房租到期那天，她把手机扣在桌上，窗外的灯一盏一盏灭。"

    issues = audit_story_scale_quality(content, context)

    assert issues == []


def test_story_scale_context_pack_uses_observation_record_profile():
    context = {
        "novel": {
            "title": "持刃观生",
            "genre": "纪实",
            "writing_style": "纪实白描",
            "target_chapters": 210,
        },
        "outline": {"title": "抢走橡皮的那一刻没人觉得自己错了"},
        "volume_info": {
            "title": "稚隅",
            "start_chapter": 1,
            "end_chapter": 30,
            "core_positioning": "行为初形期",
        },
    }

    pack = build_story_scale_context_pack(
        context,
        chapter_number=1,
        chapter_length=3000,
    )

    assert pack["mode"] == "observation_record"
    assert pack["label"] == "观察录/纪实案例集"
    assert "观察录生产上下文包" in pack["pack_text"]
    assert "不按商业连载刺激密度评价" in pack["pack_text"]
