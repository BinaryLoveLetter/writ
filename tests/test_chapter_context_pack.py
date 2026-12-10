from web.api.services.chapter_context_pack import (
    LONG_SERIAL_MAX_CHAPTERS,
    STANDARD_MAX_CHAPTERS,
    build_long_serial_context_pack,
    build_story_scale_context_pack,
    max_total_chapters,
    resolve_story_scale_profile,
)


def test_max_total_chapters_by_generation_mode():
    assert max_total_chapters(long_serial_mode=False) == STANDARD_MAX_CHAPTERS
    assert max_total_chapters(long_serial_mode=True) == LONG_SERIAL_MAX_CHAPTERS


def test_resolve_story_scale_profile_by_chapter_count():
    assert resolve_story_scale_profile(12)["mode"] == "short_form"
    assert resolve_story_scale_profile(120)["mode"] == "medium_form"
    assert resolve_story_scale_profile(500)["mode"] == "long_form"
    assert resolve_story_scale_profile(3334, long_serial_mode=True)["mode"] == "mega_serial"


def test_build_story_scale_context_pack_uses_short_form_closure_rules():
    pack = build_story_scale_context_pack(
        {
            "novel": {"title": "雨巷", "genre": "都市奇幻", "target_chapters": 12},
            "outline": {"title": "尾声", "outline": "主角归还借来的时间。"},
        },
        chapter_number=12,
        chapter_length=1500,
    )
    text = pack["pack_text"]

    assert pack["mode"] == "short_form"
    assert "短篇闭环生产上下文包" in text
    assert "结尾优先情绪余味或反转回响" in text
    assert "不要扩写过多势力、境界、地图和支线人物" in text


def test_build_story_scale_context_pack_uses_medium_form_stage_rules():
    pack = build_story_scale_context_pack(
        {
            "novel": {"title": "雾港", "genre": "悬疑", "target_chapters": 120},
            "outline": {"title": "中段转折", "outline": "主角发现旧案新证据。"},
        },
        chapter_number=60,
        chapter_length=2500,
    )

    assert pack["mode"] == "medium_form"
    assert "中篇三幕生产上下文包" in pack["pack_text"]
    assert "每 20-50 章形成阶段兑现" in pack["pack_text"]


def test_build_long_serial_context_pack_contains_production_constraints():
    context = {
        "novel": {
            "title": "万界归墟",
            "genre": "玄幻",
            "target_chapters": 3334,
        },
        "outline": {
            "title": "第一百二十章 旧碑裂响",
            "outline": "林轩发现旧碑裂纹，逼出守山人的隐瞒。",
        },
        "volume_info": {
            "title": "青岚试炼",
            "outline": "主角在青岚山界完成第一次身份跃迁。",
            "start_chapter": 101,
            "end_chapter": 160,
        },
        "story_arcs": [
            {
                "arc_name": "灵脉真相",
                "arc_type": "主线",
                "status": "active",
                "description": "查明守山人隐瞒的灵脉来源。",
            }
        ],
        "character_states_text": "- 林轩 | 实力:炼体九重 | 位置:旧碑前",
        "foreshadowing_reminder": "[must] 旧碑裂纹需要推进",
        "main_promise_check": "当前进展：主角正在逼近灵脉真相",
        "world_setting_enhanced": "境界体系：炼体、通脉、灵海",
        "resource_constraints": "当前持有物品：旧碑碎片",
        "plot_repetition_warning": "避免重复上一章问询桥段",
    }

    pack = build_long_serial_context_pack(
        context,
        chapter_number=120,
        chapter_length=3000,
        strict_publish_gate=True,
    )
    text = pack["pack_text"]

    assert pack["enabled"] is True
    assert pack["mode"] == "mega_serial"
    assert pack["total_chapters"] == 3334
    assert "千万字长篇生产上下文包" in text
    assert "第120章/3334章" in text
    assert "起点发布严格闸门：开启" in text
    assert "林轩" in text
    assert "灵脉真相" in text
    assert "不得让角色知道其不可能知道的信息" in text
