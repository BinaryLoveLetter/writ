"""观察录模式的本地确定性审计。

这里只做低成本风险提示，不替代 LLM 自检，也不尝试判断文学好坏。
"""

from __future__ import annotations

import re
from typing import Any

from web.api.services.observation_concept_cards import has_source_backing
from web.api.services.observation_mode import is_observation_mode


PSEUDO_ACADEMIC_PATTERNS = [
    r"研究表明",
    r"数据(?:显示|表明|证明)",
    r"实验(?:显示|表明|证明|发现)",
    r"(?:心理学|社会学).{0,12}(?:证明|显示|表明|认为)",
    r"(?:临床|调查).{0,12}(?:显示|表明|证明)",
]

SERMON_TERMS = [
    "这告诉我们",
    "所以我们应该",
    "人生就是",
    "人性就是",
    "活该",
    "注定",
    "所有人都",
    "没有人会",
]

SHORT_VIDEO_TERMS = [
    "人间清醒",
    "成年人的世界",
    "你要明白",
    "情绪价值",
    "格局打开",
    "破防",
    "上岸",
    "都是筛选",
]

WEB_NOVEL_META_TERMS = [
    "主角",
    "反派",
    "打脸",
    "升级",
    "爽点",
    "金手指",
    "章尾钩子",
    "伏笔回收",
]

CONCRETE_DETAIL_TERMS = [
    "桌",
    "门",
    "窗",
    "椅",
    "手",
    "书包",
    "橡皮",
    "饭盒",
    "走廊",
    "教室",
    "手机",
    "杯",
    "灯",
    "鞋",
    "衣角",
    "雨",
    "风",
    "公交",
    "电梯",
    "房租",
    "工位",
    "键盘",
    "床",
    "碗",
]


def audit_observation_narrative(content: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    """审计观察录章节的确定性风险。"""
    text = str(content or "").strip()
    if not text or not is_observation_mode(context=context):
        return []

    issues: list[dict[str, Any]] = []

    pseudo_hits = _regex_hits(text, PSEUDO_ACADEMIC_PATTERNS)
    if pseudo_hits and not _has_source_support(context):
        issues.append(
            _issue(
                "observation_pseudo_academic_claim",
                "观察录正文出现疑似心理学/社会学/数据断言，但上下文缺少概念卡或来源支撑。",
                "、".join(pseudo_hits[:5]),
                severity="critical",
                suggestion="将断言改成具体场景观察，或为本章补充概念卡与来源备注。",
            )
        )

    sermon_hits = _term_hits(text, SERMON_TERMS)
    if len(sermon_hits) >= 2:
        issues.append(
            _issue(
                "observation_sermonizing_tone",
                "观察录正文说教或审判口吻偏重，可能削弱白描质感。",
                "、".join(sermon_hits[:5]),
                suggestion="删掉直接结论，让动作、对话、沉默或物件承担判断。",
            )
        )

    short_video_hits = _term_hits(text, SHORT_VIDEO_TERMS)
    if short_video_hits:
        issues.append(
            _issue(
                "observation_short_video_slogan",
                "观察录正文出现短视频式流行判断，容易让章节变成观点稿。",
                "、".join(short_video_hits[:5]),
                suggestion="改成具体人物处境和场景细节，不直接喊观点。",
            )
        )

    web_meta_hits = _term_hits(text, WEB_NOVEL_META_TERMS)
    if web_meta_hits:
        issues.append(
            _issue(
                "observation_webnovel_leakage",
                "观察录正文出现网文生产术语或元叙事词，可能破坏纪实观察感。",
                "、".join(web_meta_hits[:5]),
                suggestion="删除生产术语，改成正文内可见的行为、关系和场景。",
            )
        )

    if _detail_count(text) < 3 and len(text) >= 500:
        issues.append(
            _issue(
                "observation_concrete_detail_gap",
                "观察录正文具体生活细节不足，可能只剩观点和概念。",
                "生活物件/场景细节少于3处",
                suggestion="补入物件、动作、地点、语气、停顿或普通对话。",
            )
        )

    ending = text[-220:]
    if _term_hits(ending, ["这说明", "归根到底", "所以说", "最终告诉我们", "这就是人生"]):
        issues.append(
            _issue(
                "observation_ending_overexplained",
                "观察录结尾解释过满，留白不足。",
                ending[:100],
                suggestion="结尾停在物件、动作、环境或一句未说完的话上。",
            )
        )

    return issues


def _has_source_support(context: dict[str, Any]) -> bool:
    if has_source_backing(context.get("concept_cards")):
        return True
    for key in ("source_refs", "academic_sources", "reference_sources"):
        value = context.get(key)
        if isinstance(value, (list, tuple, set)) and value:
            return True
        if isinstance(value, dict) and value:
            return True
        if isinstance(value, str) and value.strip():
            return True
    return False


def _issue(
    issue_type: str,
    description: str,
    evidence: str,
    *,
    severity: str = "warning",
    suggestion: str = "",
) -> dict[str, Any]:
    issue = {
        "type": issue_type,
        "severity": severity,
        "description": description,
        "evidence": evidence,
        "category": "observation_narrative",
    }
    if suggestion:
        issue["suggestion"] = suggestion
    return issue


def _term_hits(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if term and term in text]


def _regex_hits(text: str, patterns: list[str]) -> list[str]:
    hits: list[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            hits.append(match.group(0))
    return hits


def _detail_count(text: str) -> int:
    return sum(1 for term in CONCRETE_DETAIL_TERMS if term in text)
