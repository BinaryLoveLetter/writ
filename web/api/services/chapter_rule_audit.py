"""Deterministic rule audit helpers for generated chapters."""

from __future__ import annotations

import re
from typing import Any


def rule_based_audit(content: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    issues = []

    try:
        from web.api.services.chapter_character_audit import audit_character_consistency
        char_audit_issues = audit_character_consistency(content, context)
        for cai in char_audit_issues:
            if cai.get("severity") == "critical":
                issues.append(cai)
            else:
                issues.append(cai)
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"人物一致性审计跳过: {e}")

    truth_files = context.get("truth_files", {})
    character_matrix = truth_files.get("character_matrix", {})
    characters = character_matrix.get("characters", [])
    if not characters:
        characters = context.get("characters", [])

    genre_profile = context.get("genre_profile", {})
    taboo_words = genre_profile.get("taboo", [])
    for word in taboo_words:
        if word and word in content:
            issues.append({
                "type": "genre_taboo",
                "severity": "warning",
                "description": f"题材禁忌词出现：{word}",
                "evidence": word,
            })

    protagonist = ""
    for c in characters:
        if c.get("is_protagonist") or c.get("role") == "主角":
            protagonist = c.get("name", "")
            break
    if not protagonist:
        novel = context.get("novel", {})
        protagonist = novel.get("protagonist_name", "")

    if protagonist and len(protagonist) >= 2:
        surname = protagonist[0]
        for c in characters:
            cn = c.get("name", "")
            if cn != protagonist and cn.startswith(surname) and len(cn) == len(protagonist):
                if cn in content:
                    surrounding = content[max(0, content.index(cn) - 10):content.index(cn) + len(cn) + 10]
                    if protagonist not in surrounding:
                        issues.append({
                            "type": "protagonist_name_variant",
                            "severity": "critical",
                            "description": f"疑似主角名变体：{cn}（主角名为{protagonist}）",
                            "evidence": cn,
                        })

    sentences = [s.strip() for s in re.split(r"[。！？]", content) if s.strip() and len(s.strip()) > 5]
    if sentences:
        lengths = [len(s) for s in sentences]
        if len(lengths) > 10:
            avg_len = sum(lengths) / len(lengths)
            uniform_count = sum(1 for l in lengths if abs(l - avg_len) < 3)
            if uniform_count / len(lengths) > 0.7:
                issues.append({
                    "type": "sentence_uniformity",
                    "severity": "warning",
                    "description": f"句子长度过于均匀（平均{avg_len:.0f}字，{uniform_count}/{len(lengths)}句偏差<3字）",
                    "evidence": f"均匀度{uniform_count / len(lengths):.0%}",
                })

    if len(content) < 1500:
        issues.append({
            "type": "word_count_abnormal",
            "severity": "warning",
            "description": f"章节字数过少：{len(content)}字",
            "evidence": f"{len(content)}字",
            })

    try:
        from web.api.services.story_scale_quality_audit import audit_story_scale_quality
        issues.extend(audit_story_scale_quality(content, context))
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"篇幅分型质量审稿跳过: {e}")

    try:
        from web.api.services.qidian_publish_audit import audit_qidian_publish_risk
        chapter_number = context.get("chapter_number")
        title = context.get("chapter_title", "")
        if not title and isinstance(context.get("outline"), dict):
            title = context["outline"].get("title", "")
        issues.extend(
            audit_qidian_publish_risk(
                content,
                context,
                chapter_number=chapter_number if isinstance(chapter_number, int) else None,
                title=title,
            )
        )
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"起点发布风险审计跳过: {e}")

    meta_leak_patterns = ["```", "```json", "作为AI", "作为人工智能", "以上是", "以下是生成"]
    for p in meta_leak_patterns:
        if p in content:
            issues.append({
                "type": "meta_info_leak",
                "severity": "critical",
                "description": f"元信息泄露：内容中包含'{p}'",
                "evidence": p,
            })

    # 纪实模式双文体审计（ending_style 非空才调用，网文模式跳过）
    try:
        issues.extend(audit_dual_style_consistency(content, context))
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"双文体审计跳过: {e}")

    return issues


def audit_dual_style_consistency(content: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    """纪实模式双文体一致性审计（正文白描 + 结尾拟人暗喻）

    仅当 novel.ending_style 非空（纪实模式）时进行实质审计，
    网文模式 ending_style 为空直接返回空列表，零影响。
    """
    issues: list[dict[str, Any]] = []

    novel = context.get("novel", {})
    if not isinstance(novel, dict):
        return issues
    ending_style = novel.get("ending_style", "") or ""
    if not ending_style:
        return issues  # 网文模式不审计

    # 检查1：结尾段落疑似人物描写（纪实模式结尾必须无一字写人，用万物拟人暗喻）
    last_200 = content[-200:] if len(content) >= 200 else content
    person_markers = ["他", "她", "我", "你", "他们", "她们", "说道", "心想", "走过", "看着", "笑了", "哭了"]
    person_hits = [m for m in person_markers if m in last_200]
    if person_hits:
        issues.append({
            "type": "ending_style_violation",
            "severity": "warning",
            "description": f"结尾段落疑似包含人物描写（{','.join(person_hits[:3])}），纪实模式结尾必须无一字写人，用万物拟人暗喻",
            "evidence": last_200[:100],
        })

    # 检查2：正文疑似AI痕迹词（纪实模式禁止）
    ai_traces = ["心中一紧", "嘴角微微上扬", "深吸一口气", "不由得", "喃喃自语", "眼眶微红", "心头一震"]
    ai_hits = [w for w in ai_traces if w in content]
    if ai_hits:
        issues.append({
            "type": "ending_style_violation",
            "severity": "warning",
            "description": f"正文疑似AI痕迹词（{','.join(ai_hits[:3])}），纪实模式禁止",
            "evidence": ai_hits[0],
        })

    # 检查3：正文疑似文艺化修辞（纪实模式禁止抒情议论）
    literary_markers = ["仿佛", "宛如", "犹如", "不禁", "油然而生", "百感交集", "感慨万千"]
    literary_hits = [m for m in literary_markers if m in content]
    if literary_hits:
        issues.append({
            "type": "ending_style_violation",
            "severity": "warning",
            "description": f"正文疑似文艺化修辞（{','.join(literary_hits[:3])}），纪实模式禁止抒情议论",
            "evidence": literary_hits[0],
        })

    return issues
