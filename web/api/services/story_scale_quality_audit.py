"""篇幅分型质量审稿器。

本模块只做本地确定性检查，不调用 LLM，不读取或记录 API Key。
它复用章节上下文包的短篇/中篇/长篇/千万字分型，让后置审稿
不再用同一套标准评价不同体量的作品。
"""

from __future__ import annotations

import re
from typing import Any

from web.api.services.chapter_context_pack import (
    STORY_SCALE_PROFILES,
    resolve_story_scale_profile,
)
from web.api.services.observation_mode import is_observation_mode


SETTING_EXPANSION_TERMS = [
    "宗门",
    "帝国",
    "王朝",
    "大陆",
    "神界",
    "魔界",
    "位面",
    "星域",
    "境界",
    "家族",
    "势力",
    "联盟",
    "公会",
    "学院",
    "地图",
    "秘境",
]

HOOK_TERMS = [
    "尚未揭开",
    "日后再说",
    "以后再说",
    "真正的秘密",
    "更大的秘密",
    "这只是开始",
    "新的谜团",
    "无人知道",
    "谁也不知道",
    "终有一日",
    "总有一天",
    "未来某天",
    "迟早有一天",
    "还有答案",
]

FORESHADOWING_TERMS = [
    "伏笔",
    "线索",
    "谜团",
    "秘密",
    "疑点",
    "真相",
    "暗示",
    "悬念",
]

PAYOFF_TERMS = [
    "终于",
    "原来",
    "答案",
    "真相",
    "兑现",
    "归还",
    "回到",
    "结束",
    "了结",
    "收束",
    "明白",
    "释然",
    "放下",
    "完成",
    "尾声",
    "破局",
]

MEGA_END_HOOK_TERMS = [
    "线索",
    "伏笔",
    "约定",
    "目标",
    "下一步",
    "必须",
    "决定",
    "发现",
    "真相",
    "代价",
    "追查",
    "前往",
    "等待",
]

POWER_TERMS = [
    "境界",
    "修为",
    "战力",
    "神器",
    "系统",
    "功法",
    "血脉",
    "天赋",
    "资源",
]


def audit_story_scale_quality(content: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    """按作品篇幅分型检查章节质量风险。"""
    text = str(content or "").strip()
    if not text:
        return []

    profile = _resolve_profile(context)
    mode = profile["mode"]
    ratio = _chapter_ratio(context)

    if mode == "short_form":
        return _audit_short_form(text, ratio)
    if mode == "medium_form":
        return _audit_medium_form(text, ratio)
    if mode == "long_form":
        return _audit_long_form(text, context)
    if mode == "mega_serial":
        return _audit_mega_serial(text, context, ratio)
    if mode == "observation_record":
        return []
    return []


def _resolve_profile(context: dict[str, Any]) -> dict[str, Any]:
    meta = (
        context.get("story_scale_context_pack_meta")
        or context.get("long_serial_context_pack_meta")
        or {}
    )
    mode = str(meta.get("mode") or "")
    if mode in STORY_SCALE_PROFILES:
        profile = dict(STORY_SCALE_PROFILES[mode])
        profile["mode"] = mode
        return profile

    novel = context.get("novel") or {}
    if is_observation_mode(context=context):
        profile = dict(STORY_SCALE_PROFILES["observation_record"])
        profile["mode"] = "observation_record"
        return profile

    total_chapters = _to_int(
        meta.get("total_chapters")
        or novel.get("target_chapters")
        or context.get("total_chapters")
        or context.get("chapter_number")
        or 1
    )
    return resolve_story_scale_profile(
        total_chapters,
        long_serial_mode=bool(context.get("long_serial_mode")),
    )


def _chapter_ratio(context: dict[str, Any]) -> float:
    meta = (
        context.get("story_scale_context_pack_meta")
        or context.get("long_serial_context_pack_meta")
        or {}
    )
    novel = context.get("novel") or {}
    chapter_number = _to_int(
        context.get("chapter_number")
        or meta.get("chapter_number")
        or 1
    )
    total_chapters = _to_int(
        meta.get("total_chapters")
        or novel.get("target_chapters")
        or context.get("total_chapters")
        or chapter_number
        or 1
    )
    if total_chapters <= 0:
        return 0.0
    return max(0.0, min(1.0, chapter_number / total_chapters))


def _to_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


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
        "category": "story_scale_quality",
    }
    if suggestion:
        issue["suggestion"] = suggestion
    return issue


def _unique_hits(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if term and term in text]


def _term_count(text: str, terms: list[str]) -> int:
    return sum(text.count(term) for term in terms if term)


def _has_any(text: str, terms: list[str]) -> bool:
    return any(term in text for term in terms if term)


def _audit_short_form(text: str, ratio: float) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    expansion_hits = _unique_hits(text, SETTING_EXPANSION_TERMS)
    if len(expansion_hits) >= 4:
        issues.append(
            _issue(
                "story_scale_short_overexpansion",
                "短篇/短故事出现过多势力、地图、境界或设定扩张，可能挤压核心冲突和情绪闭环。",
                "、".join(expansion_hits[:8]),
                suggestion="短篇优先收束人物欲望、阻碍、代价和结尾余味，减少新势力和新体系展开。",
            )
        )

    hook_count = _term_count(text, HOOK_TERMS)
    payoff_count = _term_count(text, PAYOFF_TERMS)
    if ratio >= 0.75 and hook_count >= 2 and payoff_count == 0:
        issues.append(
            _issue(
                "story_scale_short_closure_risk",
                "短篇后段仍在制造新悬念，但缺少明显回收、答案或情绪落点。",
                f"悬念词{hook_count}处，回收词0处",
                suggestion="短篇后段应优先回收核心意象或冲突，开放式结尾也要让本篇可独立成立。",
            )
        )
    return issues


def _audit_medium_form(text: str, ratio: float) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    foreshadowing_count = _term_count(text, FORESHADOWING_TERMS)
    payoff_count = _term_count(text, PAYOFF_TERMS)
    hook_count = _term_count(text, HOOK_TERMS)

    if ratio >= 0.45 and foreshadowing_count >= 5 and payoff_count == 0:
        issues.append(
            _issue(
                "story_scale_medium_payoff_debt",
                "中篇中后段伏笔、线索或谜团密度偏高，但缺少阶段性兑现信号。",
                f"伏笔/线索类词{foreshadowing_count}处，回收词0处",
                suggestion="中篇应每 20-50 章形成一次阶段兑现，避免只铺垫不回收。",
            )
        )

    if ratio >= 0.70 and hook_count >= 3 and payoff_count == 0:
        issues.append(
            _issue(
                "story_scale_medium_late_hook_load",
                "中篇后段新增悬念偏多，可能压缩终局兑现空间。",
                f"后段悬念词{hook_count}处，回收词0处",
                suggestion="后段新增悬念应服务已有主线收束，避免临近终局继续扩坑。",
            )
        )
    return issues


def _audit_long_form(text: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    active_arc_names = _active_arc_names(context)
    if active_arc_names and not _has_any(text, active_arc_names):
        issues.append(
            _issue(
                "story_scale_long_arc_drift",
                "长篇章节未明显触达当前活跃故事线名称，存在卷级主线漂移风险。",
                "、".join(active_arc_names[:5]),
                suggestion="长篇章节应服务当前卷目标、活跃故事线或人物长期成长线，避免变成无关支线。",
            )
        )
    return issues


def _audit_mega_serial(text: str, context: dict[str, Any], ratio: float) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    character_names = _character_names(context)
    if character_names and not _has_any(text, character_names[:8]):
        issues.append(
            _issue(
                "story_scale_mega_character_state_gap",
                "千万字长篇章节未明显触达已记录的人物状态，存在人物连续性断层风险。",
                "、".join(character_names[:8]),
                suggestion="千万字生产应显式延续人物位置、关系、资源或战力状态，方便后续记忆更新。",
            )
        )

    if ratio < 0.98:
        ending = text[-220:]
        if not _has_any(ending, MEGA_END_HOOK_TERMS):
            issues.append(
                _issue(
                    "story_scale_mega_trackable_hook_missing",
                    "千万字长篇章节结尾缺少可追踪钩子，可能影响连续追读和后续记忆更新。",
                    ending[:80],
                    suggestion="章节结尾应留下可登记的目标、线索、代价、约定或下一步行动。",
                )
            )

    if re.search(r"(突然|莫名|凭空|毫无征兆|无缘无故|不知为何).{0,12}(突破|晋升|获得|得到|出现|觉醒)", text) and _has_any(text, POWER_TERMS):
        issues.append(
            _issue(
                "story_scale_mega_unprepared_power_change",
                "千万字长篇出现疑似无铺垫的战力、资源或能力变化。",
                "疑似突然获得/突破/觉醒",
                suggestion="关键能力、资源和战力变化必须有前置铺垫，并进入后续事实记忆。",
            )
        )
    return issues


def _active_arc_names(context: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for arc in context.get("story_arcs") or []:
        if not isinstance(arc, dict):
            continue
        status = str(arc.get("status") or "active").lower()
        if status not in {"active", "进行中", "open", "ongoing"}:
            continue
        name = str(arc.get("arc_name") or arc.get("name") or "").strip()
        if len(name) >= 2:
            names.append(name)
    return _dedupe(names)


def _character_names(context: dict[str, Any]) -> list[str]:
    names: list[str] = []
    truth_files = context.get("truth_files") or {}
    matrix = truth_files.get("character_matrix") or {}
    for character in list(matrix.get("characters") or []) + list(context.get("characters") or []):
        if not isinstance(character, dict):
            continue
        name = str(character.get("name") or "").strip()
        if len(name) >= 2:
            names.append(name)

    novel = context.get("novel") or {}
    protagonist = str(novel.get("protagonist_name") or "").strip()
    if len(protagonist) >= 2:
        names.append(protagonist)

    state_text = str(context.get("character_states_text") or "")
    for match in re.finditer(r"[-*]\s*([\u4e00-\u9fffA-Za-z0-9_]{2,12})\s*[|：:]", state_text):
        names.append(match.group(1))
    return _dedupe(names)


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result
