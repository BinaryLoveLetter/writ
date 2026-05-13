from web.api.services.chapter_engine import apply_patches as legacy_apply_patches
from web.api.services.chapter_text_tools import (
    _check_timeline_consistency,
    _extract_evidence,
    apply_patches,
    generate_search_replace_patches,
)
from web.api.services.novel_generator import QualityIssue, TextPatch


def test_extract_evidence_returns_context_window():
    content = "前情铺垫很长，林轩忽然发现密室里藏着旧信，随后局势逆转。"

    evidence = _extract_evidence(content, "密室", context_radius=5)

    assert evidence == "...轩忽然发现密室里藏着旧信..."


def test_apply_patches_supports_exact_dict_patch():
    result = apply_patches(
        "林轩推开木门，屋内一片昏暗。",
        [{"search_text": "屋内一片昏暗", "replace_text": "屋内灯火通明", "reason": "增强画面"}],
    )

    assert result.patched_content == "林轩推开木门，屋内灯火通明。"
    assert len(result.applied_patches) == 1
    assert not result.failed_patches


def test_apply_patches_fuzzy_matches_close_text():
    result = apply_patches(
        "林轩推开木门，屋内一片昏暗。",
        [TextPatch(search_text="屋内一片暗暗", replace_text="屋内灯火通明", reason="模糊匹配")],
    )

    assert result.patched_content == "林轩推开木门，屋内灯火通明。"
    assert len(result.applied_patches) == 1


def test_legacy_chapter_engine_apply_patches_export_still_works():
    result = legacy_apply_patches(
        "旧句子需要修改。",
        [TextPatch(search_text="旧句子", replace_text="新句子", reason="兼容旧导入")],
    )

    assert result.patched_content == "新句子需要修改。"


async def test_generate_search_replace_patches_without_llm_uses_issue_evidence():
    issue = QualityIssue(
        category="plot",
        subcategory="hook",
        severity="critical",
        description="伏笔未推进",
        evidence="...密室里的旧信没有后续...",
        suggestion="让旧信指向下一处线索",
    )

    patches = await generate_search_replace_patches("密室里的旧信没有后续。", [issue])

    assert len(patches) == 1
    assert patches[0].search_text == "密室里的旧信没有后续"
    assert patches[0].replace_text == "让旧信指向下一处线索"


def test_check_timeline_consistency_reports_location_conflict():
    truth_files = {
        "character_matrix": {
            "characters": [
                {
                    "name": "林轩",
                    "location_timeline": [{"chapter": 8, "location": "青云山"}],
                },
                {
                    "name": "苏婉",
                    "location_timeline": [{"chapter": 8, "location": "落霞城"}],
                },
            ]
        }
    }
    content = "林轩和苏婉并肩站在殿前，低声商量下一步。"

    issues = _check_timeline_consistency(content, truth_files, chapter_number=9)

    assert len(issues) == 1
    assert issues[0].subcategory == "location_contradiction"
    assert "林轩在青云山" in issues[0].description
