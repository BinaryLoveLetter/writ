import asyncio

from web.api.services.chapter_context_hygiene import ContextHygienePipeline
from web.api.services.chapter_engine import ContextHygienePipeline as LegacyContextHygienePipeline


def test_context_hygiene_legacy_import_path_still_works():
    assert LegacyContextHygienePipeline is ContextHygienePipeline


def test_run_snip_deduplicates_and_limits_context_lists():
    context = {
        "characters": [
            {"name": "林轩"},
            {"name": "林轩"},
            {"name": "苏婉"},
            {"name": "秦烈"},
            {"name": "白洛"},
            {"name": "沈青"},
            {"name": "越界角色"},
        ],
        "memories": [
            {"content": "山门异动" * 20},
            {"content": "山门异动" * 20},
            {"content": "密室旧信"},
        ],
        "story_arcs": list(range(8)),
    }

    cleaned = ContextHygienePipeline.run_snip(context)

    assert [item["name"] for item in cleaned["characters"]] == ["林轩", "苏婉", "秦烈", "白洛", "沈青"]
    assert [item["content"] for item in cleaned["memories"]] == ["山门异动" * 20, "密室旧信"]
    assert cleaned["story_arcs"] == [0, 1, 2, 3, 4]
    assert len(context["characters"]) == 7


def test_run_microcompact_prioritizes_key_turning_points():
    summary = "\n".join(
        [
            "众人在山下等待，气氛平静。",
            "然而林轩发现密室旧信，真相开始浮现。",
            "旁支人物讨论天气和路途。",
            "不料秦烈背叛，局势突然失控。",
        ]
    )

    compacted = ContextHygienePipeline.run_microcompact(summary, max_chars=40)

    assert "然而林轩发现密室旧信" in compacted
    assert "不料秦烈背叛" in compacted
    assert len(compacted) <= 43


def test_run_collapse_extracts_key_plot_nodes():
    chapters = [
        {
            "chapter_number": 1,
            "title": "第一章",
            "content": "林轩进入山门。突然石门开启。众人决定深入。",
        },
        {
            "chapter_number": 2,
            "title": "第二章",
            "content": "旅途平静。没有明显转折。",
        },
    ]

    collapsed = ContextHygienePipeline.run_collapse(chapters, limit=2)

    assert "第一章：突然石门开启；众人决定深入" in collapsed
    assert "第二章：旅途平静" in collapsed


def test_run_autocompact_without_llm_uses_rule_fallback():
    chapters = [
        {"chapter_number": 1, "title": "第一章", "content": "甲" * 300},
        {"chapter_number": 2, "title": "第二章", "content": "乙" * 300},
    ]

    summary = asyncio.run(ContextHygienePipeline.run_autocompact(chapters, max_chars=120))

    assert summary.endswith("...")
    assert len(summary) == 123
    assert "第一章" in summary


def test_apply_pipeline_without_novel_stays_off_database():
    context = {
        "characters": [{"name": "林轩"}, {"name": "林轩"}],
        "previous_summary": "然而林轩发现线索。\n普通闲谈很多。",
    }

    result = asyncio.run(ContextHygienePipeline.apply_pipeline(context, chapter_number=8))

    assert [item["name"] for item in result["characters"]] == ["林轩"]
    assert "然而林轩发现线索" in result["previous_summary"]
