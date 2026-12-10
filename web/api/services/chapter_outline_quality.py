"""章节大纲质量闸门。

大纲生成后、保存前先做本地确定性检查：
1. 把整份大纲切成逐章细纲，避免每章保存同一份总纲；
2. 验证每章细纲能形成写前契约；
3. 返回不含大纲正文的审计报告。
"""

from __future__ import annotations

import re
from typing import Any

from web.api.services.chapter_result_contract import (
    CONTRACT_FIELDS,
    FIELD_LABELS,
    audit_chapter_plan_contract,
    build_chapter_plan_contract,
)


BLOCKER = "blocker"
WARNING = "warning"


def outline_generation_requirements() -> str:
    """Return prompt requirements that make generated outlines contract-ready."""

    return """

【章节大纲硬格式】
每章必须独立成段，不要只写标题。每章至少包含以下六项：
- 本章目标：主角本章要完成的具体事
- 阻力/冲突：谁或什么阻止目标
- 新增信息：本章新揭露的线索、规则、身份或资源
- 状态变化：本章结束时人物、关系、资源或局势发生的可继承变化
- 代价/后果：主角或阵营为推进付出的损失、风险或债务
- 章尾钩子：章末未解决的问题、反转、威胁或诱因

禁止输出“推进主线、继续调查、留下钩子”这类空泛描述。每章都要有可写成正文的具体对象、动作和结果。
""".rstrip()


def analyze_outline_text(
    outline_text: str,
    *,
    novel_id: str = "",
    expected_chapters: int | None = None,
) -> dict[str, Any]:
    sections = parse_chapter_outline_sections(outline_text, max_chapters=expected_chapters)
    report = audit_chapter_outline_sections(
        sections,
        novel_id=novel_id,
        expected_chapters=expected_chapters,
    )
    return {"sections": sections, "report": report}


def parse_chapter_outline_sections(
    outline_text: str,
    *,
    max_chapters: int | None = None,
) -> list[dict[str, Any]]:
    """Parse a full outline into per-chapter sections."""

    text = (outline_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    matches = _find_chapter_headings(text)
    if not matches:
        return []

    sections: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        chapter_number = int(match.group("num"))
        if max_chapters and chapter_number > max_chapters:
            continue
        title = _clean_title(match.group("title"))
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section_text = _clean_section_text(text[start:end])
        sections.append(
            {
                "chapter_number": chapter_number,
                "title": title or f"第{chapter_number}章",
                "outline": section_text or title,
            }
        )
    return sections


def audit_chapter_outline_sections(
    sections: list[dict[str, Any]],
    *,
    novel_id: str = "",
    expected_chapters: int | None = None,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    if not sections:
        issues.append(
            _issue(
                "outline.no_chapter_sections",
                BLOCKER,
                "大纲没有解析出逐章结构。",
                "按“第1章：标题”或“1. 标题”的格式输出每章，并为每章补齐六项写前契约。",
                None,
                {},
            )
        )
        return _report(sections, issues, expected_chapters)

    if expected_chapters and len(sections) < expected_chapters:
        issues.append(
            _issue(
                "outline.missing_chapter_sections",
                BLOCKER,
                f"大纲只解析出{len(sections)}章，少于目标{expected_chapters}章。",
                "重新生成或补写缺失章节，保存前必须覆盖目标章节数。",
                None,
                {"parsed_chapters": len(sections), "expected_chapters": expected_chapters},
            )
        )

    number_counts: dict[int, int] = {}
    title_counts: dict[str, list[int]] = {}
    outline_counts: dict[str, list[int]] = {}
    for section in sections:
        chapter_number = int(section.get("chapter_number") or 0)
        number_counts[chapter_number] = number_counts.get(chapter_number, 0) + 1
        title_key = _title_core(str(section.get("title") or ""))
        if title_key:
            title_counts.setdefault(title_key, []).append(chapter_number)
        outline_key = _outline_fingerprint(str(section.get("outline") or ""))
        if outline_key:
            outline_counts.setdefault(outline_key, []).append(chapter_number)

    duplicates = sorted(number for number, count in number_counts.items() if count > 1)
    if duplicates:
        issues.append(
            _issue(
                "outline.duplicate_chapter_numbers",
                BLOCKER,
                "大纲存在重复章节号：" + "、".join(str(number) for number in duplicates[:20]),
                "修正重复章节号后再保存，避免覆盖或跳章。",
                None,
                {"chapter_numbers": duplicates[:20]},
            )
        )

    repeated_titles = {
        title: numbers for title, numbers in title_counts.items()
        if len(numbers) >= 3 and len(title) >= 2
    }
    for title, numbers in list(repeated_titles.items())[:5]:
        issues.append(
            _issue(
                "outline.repeated_title_core",
                BLOCKER,
                f"章节标题核心词重复过多：{title}",
                "重命名这些章节，让标题体现不同事件、地点、对象或结果。",
                None,
                {"chapter_numbers": numbers[:20], "repeat_count": len(numbers)},
            )
        )

    duplicate_outlines = {
        fingerprint: numbers for fingerprint, numbers in outline_counts.items()
        if len(numbers) >= 2
    }
    for _, numbers in list(duplicate_outlines.items())[:5]:
        issues.append(
            _issue(
                "outline.duplicate_chapter_outline",
                BLOCKER,
                "多章大纲正文完全相同。",
                "按章节切分并补写各自的目标、冲突、信息增量、状态变化、代价和钩子。",
                None,
                {"chapter_numbers": numbers[:20], "repeat_count": len(numbers)},
            )
        )

    weak_chapters = 0
    for section in sections:
        chapter_number = int(section.get("chapter_number") or 0)
        contract = build_chapter_plan_contract(
            novel_id=novel_id,
            chapter_number=chapter_number,
            title=str(section.get("title") or ""),
            outline_text=str(section.get("outline") or ""),
        )
        plan_report = audit_chapter_plan_contract(contract)
        if plan_report.get("issues"):
            weak_chapters += 1
        for plan_issue in plan_report.get("issues", []):
            code = str(plan_issue.get("code") or "").replace(
                "chapter_contract.plan_", "outline.chapter_plan_"
            )
            missing_fields = list((plan_issue.get("evidence") or {}).get("missing_fields") or [])
            severity = str(plan_issue.get("severity") or WARNING)
            issues.append(
                _issue(
                    code,
                    severity,
                    f"第{chapter_number}章大纲缺少写前契约字段："
                    + "、".join(FIELD_LABELS.get(field, field) for field in missing_fields),
                    "补齐本章目标、阻力、信息增量、状态变化、代价和章尾钩子后再保存。",
                    chapter_number,
                    {"missing_fields": missing_fields},
                )
            )

    report = _report(sections, issues, expected_chapters)
    report["summary"]["weak_chapters"] = weak_chapters
    return report


def _find_chapter_headings(text: str) -> list[re.Match[str]]:
    patterns = [
        r"(?m)^\s*[-*]?\s*第\s*(?P<num>\d+)\s*章[：:\s]+(?P<title>[^\n\r]+)",
        r"(?m)^\s*[-*]?\s*(?P<num>\d+)[.、]\s*(?P<title>[^\n\r]+)",
    ]
    for pattern in patterns:
        matches = list(re.finditer(pattern, text))
        if matches:
            return matches
    return []


def _clean_title(title: str) -> str:
    cleaned = re.sub(r"\s+", " ", title or "").strip()
    cleaned = re.sub(r"[#*`]+", "", cleaned).strip(" ：:-")
    return cleaned[:100]


def _clean_section_text(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", (text or "").strip())


def _title_core(title: str) -> str:
    text = re.sub(r"第?\d+章?", "", title or "")
    text = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]+", "", text)
    for word in ("本章", "章节", "标题", "事件", "钩子", "转折", "主线", "继续", "推进"):
        text = text.replace(word, "")
    return text[:12]


def _outline_fingerprint(outline: str) -> str:
    normalized = re.sub(r"\s+", "", outline or "")
    if len(normalized) < 24:
        return ""
    return normalized[:240]


def _report(
    sections: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    expected_chapters: int | None,
) -> dict[str, Any]:
    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    chapter_numbers = sorted(
        int(section.get("chapter_number") or 0)
        for section in sections
        if int(section.get("chapter_number") or 0) > 0
    )
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "chapter_sections": len(sections),
            "expected_chapters": expected_chapters or 0,
            "first_chapter": chapter_numbers[0] if chapter_numbers else 0,
            "last_chapter": chapter_numbers[-1] if chapter_numbers else 0,
            "blocker_count": blocker_count,
            "warning_count": warning_count,
        },
        "issues": issues[:16],
    }


def _issue(
    code: str,
    severity: str,
    message: str,
    suggestion: str,
    chapter_number: int | None,
    evidence: dict[str, Any],
) -> dict[str, Any]:
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "suggestion": suggestion,
        "chapter_number": chapter_number,
        "evidence": evidence,
    }
