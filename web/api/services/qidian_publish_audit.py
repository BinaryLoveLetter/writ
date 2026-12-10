"""起点发布前合规风险扫描。"""

from __future__ import annotations

import re
from typing import Any


QIDIAN_PLATFORM = "qidian"

CRITICAL_KEYWORD_RULES: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
    (
        "qidian_pornographic_content",
        "疑似涉黄或露骨性内容",
        ("淫秽", "色情", "露骨性描写", "卖淫", "嫖娼", "乱伦", "强奸"),
        "删除或改写露骨性内容，保留情节冲突但避免具体描写。",
    ),
    (
        "qidian_gambling_or_drug_content",
        "疑似赌博或毒品相关内容",
        ("赌博", "赌场", "下注", "吸毒", "贩毒", "毒品"),
        "弱化违法行为细节，避免把赌博、毒品写成可模仿流程。",
    ),
    (
        "qidian_terror_or_crime_instruction",
        "疑似恐怖、极端或犯罪教学内容",
        ("恐怖袭击", "极端组织", "制造炸弹", "杀人教程", "犯罪教程", "教唆犯罪"),
        "删除操作性细节，只保留必要的反派行为结果或后果描写。",
    ),
    (
        "qidian_minor_harm",
        "疑似未成年人伤害或不良诱导",
        ("未成年人色情", "诱导未成年人", "校园欺凌教程", "未成年打赏"),
        "删除涉及未成年人的伤害、诱导或不良行为细节。",
    ),
)

WARNING_KEYWORD_RULES: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
    (
        "qidian_real_political_sensitive",
        "现实政治或时事敏感元素",
        ("国家领导人", "国务院", "中央军委", "人大代表", "真实官员", "政治运动"),
        "改为架空组织、虚构官职与虚构历史背景，避免现实映射。",
    ),
    (
        "qidian_religion_or_ethnic_sensitive",
        "宗教、民族或现实群体敏感元素",
        ("民族仇恨", "民族歧视", "宗教政策", "邪教", "现实宗教冲突"),
        "改为虚构族群或架空信仰，避免现实群体对立。",
    ),
    (
        "qidian_real_person_or_event",
        "真实人物、真实事件或现实案件风险",
        ("真实姓名", "真实案件", "真实事件", "真实学校", "真实公司", "身份证号"),
        "使用虚构名称和虚构事件，删除可定位到现实个人或机构的信息。",
    ),
)


def _matched_keywords(content: str, keywords: tuple[str, ...]) -> list[str]:
    return [word for word in keywords if word and word in content]


def _issue(
    *,
    issue_type: str,
    severity: str,
    description: str,
    evidence: str,
    suggestion: str,
) -> dict[str, Any]:
    return {
        "type": issue_type,
        "severity": severity,
        "description": description,
        "evidence": evidence,
        "suggestion": suggestion,
        "platform": QIDIAN_PLATFORM,
    }


def audit_qidian_publish_risk(
    content: str,
    context: dict[str, Any] | None = None,
    *,
    chapter_number: int | None = None,
    title: str = "",
) -> list[dict[str, Any]]:
    """返回起点发布前风险项；不做外部请求，适合生成流程内调用。"""
    context = context or {}
    text = f"{title}\n{content or ''}"
    issues: list[dict[str, Any]] = []

    if chapter_number is None:
        raw_chapter_number = context.get("chapter_number")
        if isinstance(raw_chapter_number, int):
            chapter_number = raw_chapter_number

    if chapter_number == 1 and len(content or "") < 1000:
        issues.append(
            _issue(
                issue_type="qidian_first_chapter_too_short",
                severity="critical",
                description=f"起点新书正文分卷首章可能不足1000字：当前{len(content or '')}字",
                evidence=f"{len(content or '')}字",
                suggestion="扩写首章正文到1000字以上后再发布。",
            )
        )

    for issue_type, label, keywords, suggestion in CRITICAL_KEYWORD_RULES:
        matched = _matched_keywords(text, keywords)
        if matched:
            issues.append(
                _issue(
                    issue_type=issue_type,
                    severity="critical",
                    description=f"起点发布风险：{label}",
                    evidence="、".join(matched[:5]),
                    suggestion=suggestion,
                )
            )

    for issue_type, label, keywords, suggestion in WARNING_KEYWORD_RULES:
        matched = _matched_keywords(text, keywords)
        if matched:
            issues.append(
                _issue(
                    issue_type=issue_type,
                    severity="warning",
                    description=f"起点发布复核：{label}",
                    evidence="、".join(matched[:5]),
                    suggestion=suggestion,
                )
            )

    if re.search(r"1[3-9]\d{9}", text):
        issues.append(
            _issue(
                issue_type="qidian_phone_number_privacy",
                severity="warning",
                description="疑似包含真实手机号",
                evidence="手机号模式",
                suggestion="删除或虚构可识别的个人联系方式。",
            )
        )

    if re.search(r"\b\d{17}[\dXx]\b", text):
        issues.append(
            _issue(
                issue_type="qidian_id_number_privacy",
                severity="critical",
                description="疑似包含身份证号",
                evidence="身份证号模式",
                suggestion="删除身份证号等个人敏感信息。",
            )
        )

    return issues


def summarize_qidian_publish_risk(issues: list[dict[str, Any]]) -> dict[str, Any]:
    critical_count = sum(1 for issue in issues if issue.get("severity") == "critical")
    warning_count = sum(1 for issue in issues if issue.get("severity") == "warning")
    if critical_count:
        status = "BLOCKED"
    elif warning_count:
        status = "REVIEW"
    else:
        status = "PASS"

    return {
        "platform": QIDIAN_PLATFORM,
        "status": status,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "issue_count": len(issues),
        "issues": issues,
    }
