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

    try:
        from web.api.services.observation_narrative_audit import audit_observation_narrative
        issues.extend(audit_observation_narrative(content, context))
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning(f"观察录叙事审计跳过: {e}")

    return issues


def audit_dual_style_consistency(content: str, context: dict[str, Any]) -> list[dict[str, Any]]:
    """传统文学书模式结尾文体一致性审计（保留接口，实质审计交给 LLM 自检）

    设计说明：
    - ending_style 为空（网文模式）直接返回空列表，零影响。
    - ending_style 非空（传统文学书模式）也返回空列表。
      原因：用户自由描述文体（如"古典白话章回体""红楼梦式婉约"
      "三国演义式宏大叙事"等），确定性规则无法判断 LLM 是否
      执行了用户描述的文体——这类语义级判断应交给 AI 自检
      （_ai_self_check）而非规则审计。
    - 保留函数签名与调用链路，避免影响 rule_based_audit 的 try/except 调用。
    """
    return []
