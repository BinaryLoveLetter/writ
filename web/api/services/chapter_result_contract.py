"""章节结果契约。

这里不调用 LLM，只用本地规则为每章生成一份可审计的结构化结果：
目标、阻力、新信息、状态变化、代价、章尾钩子。它不是文学评分器，
而是长篇连载防跑偏的最小事实账本。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from web.database import async_execute_query, async_fetch_one, execute_query, fetch_all, fetch_one


BLOCKER = "blocker"
WARNING = "warning"


CONTRACT_FIELDS: tuple[str, ...] = (
    "goal",
    "obstacle",
    "new_information",
    "state_change",
    "cost",
    "hook",
)

PLAN_COLUMN_BY_FIELD: dict[str, str] = {field: f"planned_{field}" for field in CONTRACT_FIELDS}

CORE_FIELDS: frozenset[str] = frozenset({"goal", "obstacle", "state_change", "hook"})

FIELD_LABELS: dict[str, str] = {
    "goal": "本章目标",
    "obstacle": "阻力/冲突",
    "new_information": "新增信息",
    "state_change": "状态变化",
    "cost": "代价/后果",
    "hook": "章尾钩子",
}

FIELD_KEYWORDS: dict[str, tuple[str, ...]] = {
    "goal": (
        "决定", "必须", "需要", "准备", "打算", "想要", "为了", "要去", "要把",
        "寻找", "调查", "阻止", "救", "拿到", "进入", "离开", "追上",
    ),
    "obstacle": (
        "但是", "然而", "可是", "却", "不料", "突然", "阻止", "拦", "锁", "困",
        "追兵", "敌", "威胁", "拒绝", "失败", "陷害", "质问", "逼", "抢",
    ),
    "new_information": (
        "发现", "确认", "知道", "明白", "认出", "看见", "听见", "线索", "证据",
        "秘密", "真相", "身份", "消息", "规则", "名册", "指印", "姓氏", "钥匙",
    ),
    "state_change": (
        "拿到", "获得", "失去", "打开", "关上", "扣上", "交给", "带走", "留下",
        "进入", "离开", "受伤", "暴露", "改变", "成为", "击败", "喊出", "烧",
        "断裂", "完成", "跨出", "抛向", "撕开", "交换", "确认", "扣在",
        "揭开", "查清", "夺回",
    ),
    "cost": (
        "代价", "后果", "失去", "受伤", "暴露", "欠", "罚", "损失", "破裂",
        "耗尽", "牺牲", "追兵", "锁链", "扣上", "被发现", "风险", "逼", "困",
    ),
    "hook": (
        "？", "?", "！", "!", "……", "却不知道", "并不知道", "殊不知", "然而",
        "但是", "谁能想到", "门后", "锁链", "脚步", "暗处", "终于喊出", "下一刻",
        "章尾", "悬念", "钩子", "结尾", "最后",
    ),
}

PLAN_ALIGNMENT_MIN_TERMS = 6
PLAN_ALIGNMENT_WARNING_RATIO = 0.35
PLAN_ALIGNMENT_BLOCKER_RATIO = 0.18

PLAN_STOP_TERMS: frozenset[str] = frozenset(
    {
        "本章", "主角", "章节", "剧情", "推进", "继续", "需要", "通过", "进行",
        "一个", "一种", "一些", "然后", "同时", "最后", "开始", "出现", "发生",
        "故事", "人物", "角色", "场景", "目标", "冲突", "信息", "结果", "留下",
        "钩子", "伏笔", "节奏", "情绪", "读者", "内容", "描写", "表现", "体现",
    }
)


@dataclass(frozen=True)
class ChapterResultContract:
    novel_id: str
    chapter_number: int
    title: str
    fields: dict[str, str]
    source: str = "heuristic"
    confidence: float = 0.0


def build_chapter_result_contract(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str = "heuristic",
) -> ChapterResultContract:
    """Extract a deterministic result contract from chapter text."""

    sentences = _split_sentences(content)
    fields = {
        field: _select_sentence(field, sentences)
        for field in CONTRACT_FIELDS
    }
    if not fields["goal"] and sentences:
        fields["goal"] = _clip(sentences[0])
    if not fields["hook"] and sentences:
        last_sentence = sentences[-1]
        if _looks_like_hook(last_sentence):
            fields["hook"] = _clip(last_sentence)

    present_count = sum(1 for value in fields.values() if value)
    confidence = round(present_count / len(CONTRACT_FIELDS), 2)
    return ChapterResultContract(
        novel_id=novel_id,
        chapter_number=int(chapter_number or 0),
        title=title or "",
        fields=fields,
        source=source,
        confidence=confidence,
    )


def build_chapter_plan_contract(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    outline_text: str,
    source: str = "outline_heuristic",
) -> ChapterResultContract:
    """Extract the pre-write chapter contract from the saved outline."""

    sentences = _split_sentences(outline_text)
    fields = {
        field: _select_sentence(field, sentences)
        for field in CONTRACT_FIELDS
    }
    if not fields["goal"] and sentences:
        fields["goal"] = _clip(sentences[0])
    if not fields["hook"] and sentences:
        last_sentence = sentences[-1]
        if _looks_like_hook(last_sentence):
            fields["hook"] = _clip(last_sentence)

    present_count = sum(1 for value in fields.values() if value)
    confidence = round(present_count / len(CONTRACT_FIELDS), 2)
    return ChapterResultContract(
        novel_id=novel_id,
        chapter_number=int(chapter_number or 0),
        title=title or "",
        fields=fields,
        source=source,
        confidence=confidence,
    )


def audit_chapter_result_contract(contract: ChapterResultContract | dict[str, Any]) -> dict[str, Any]:
    """Audit one chapter contract without returning manuscript text."""

    normalized = _normalize_contract(contract)
    fields = normalized["fields"]
    missing = [field for field in CONTRACT_FIELDS if not str(fields.get(field) or "").strip()]
    missing_core = [field for field in missing if field in CORE_FIELDS]
    missing_secondary = [field for field in missing if field not in CORE_FIELDS]

    issues: list[dict[str, Any]] = []
    if missing_core:
        issues.append(
            _issue(
                "chapter_contract.missing_core_fields",
                BLOCKER,
                "章节结果契约缺少核心字段：" + "、".join(FIELD_LABELS[field] for field in missing_core),
                "补写本章的目标、冲突、结果变化或章尾钩子；不能只写氛围和说明。",
                normalized["chapter_number"],
                {"missing_fields": missing_core},
            )
        )
    if missing_secondary:
        issues.append(
            _issue(
                "chapter_contract.missing_secondary_fields",
                WARNING,
                "章节结果契约缺少辅助字段：" + "、".join(FIELD_LABELS[field] for field in missing_secondary),
                "补充新信息或代价后果，让章节结果能被后续章节继承。",
                normalized["chapter_number"],
                {"missing_fields": missing_secondary},
            )
        )

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": 1,
            "blocker_count": blocker_count,
            "warning_count": warning_count,
            "present_fields": len(CONTRACT_FIELDS) - len(missing),
            "missing_fields": missing,
        },
        "issues": issues,
        "field_status": {field: bool(str(fields.get(field) or "").strip()) for field in CONTRACT_FIELDS},
    }


def audit_chapter_plan_contract(contract: ChapterResultContract | dict[str, Any]) -> dict[str, Any]:
    """Audit the pre-write chapter contract without exposing outline text."""

    normalized = _normalize_contract(contract)
    fields = normalized["fields"]
    missing = [field for field in CONTRACT_FIELDS if not str(fields.get(field) or "").strip()]
    missing_core = [field for field in missing if field in CORE_FIELDS]
    missing_secondary = [field for field in missing if field not in CORE_FIELDS]

    issues: list[dict[str, Any]] = []
    if missing_core:
        issues.append(
            _issue(
                "chapter_contract.plan_missing_core_fields",
                BLOCKER,
                "章节写前契约缺少核心字段：" + "、".join(FIELD_LABELS[field] for field in missing_core),
                "先补强本章大纲，明确目标、阻力、状态变化和章尾钩子，再生成正文。",
                normalized["chapter_number"],
                {"missing_fields": missing_core},
            )
        )
    if missing_secondary:
        issues.append(
            _issue(
                "chapter_contract.plan_missing_secondary_fields",
                WARNING,
                "章节写前契约缺少辅助字段：" + "、".join(FIELD_LABELS[field] for field in missing_secondary),
                "在大纲中补充新信息或代价后果，避免章节只推进气氛。",
                normalized["chapter_number"],
                {"missing_fields": missing_secondary},
            )
        )

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": 1,
            "blocker_count": blocker_count,
            "warning_count": warning_count,
            "present_fields": len(CONTRACT_FIELDS) - len(missing),
            "missing_fields": missing,
            "contract_type": "chapter_plan",
        },
        "issues": issues,
        "field_status": {field: bool(str(fields.get(field) or "").strip()) for field in CONTRACT_FIELDS},
    }


def format_plan_contract_for_prompt(contract: ChapterResultContract | dict[str, Any]) -> str:
    """Format a locked plan contract for the generation prompt."""

    normalized = _normalize_contract(contract)
    fields = normalized["fields"]
    if not any(str(fields.get(field) or "").strip() for field in CONTRACT_FIELDS):
        return ""

    lines = [
        "【写前章节契约（必须兑现）】",
    ]
    grouped: dict[str, list[str]] = {}
    for field in CONTRACT_FIELDS:
        value = str(fields.get(field) or "").strip()
        if value:
            grouped.setdefault(value, []).append(FIELD_LABELS[field])
    for value, labels in grouped.items():
        lines.append(f"- {'、'.join(labels)}：{value}")
    lines.extend(
        [
            "写作硬约束：正文必须兑现以上事项；不得改写成另一条事件线。",
            "输出要求：只写正文，不要输出清单、JSON、自检说明或写作分析。",
        ]
    )
    return "\n".join(lines)


def audit_chapter_plan_alignment(
    contract: ChapterResultContract | dict[str, Any],
    *,
    outline_text: str,
    content: str,
) -> dict[str, Any]:
    """Audit whether the chapter result still matches its outline intent."""

    normalized = _normalize_contract(contract)
    chapter_number = int(normalized.get("chapter_number") or 0)
    outline_terms = _extract_intent_terms(outline_text)
    if len(outline_terms) < PLAN_ALIGNMENT_MIN_TERMS:
        return {
            "passed": True,
            "llm_calls": False,
            "content_included": False,
            "summary": {
                "checked_chapters": 1,
                "blocker_count": 0,
                "warning_count": 0,
                "outline_terms_checked": len(outline_terms),
                "matched_terms": 0,
                "alignment_ratio": 1.0,
                "skipped": True,
            },
            "issues": [],
        }

    result_text = content + "\n" + "\n".join(str(v) for v in normalized["fields"].values())
    result_terms = _extract_intent_terms(result_text, limit=96)
    matched = sorted(outline_terms.intersection(result_terms))
    ratio = len(matched) / max(len(outline_terms), 1)

    issues: list[dict[str, Any]] = []
    if ratio < PLAN_ALIGNMENT_BLOCKER_RATIO:
        issues.append(
            _issue(
                "chapter_contract.outline_misaligned",
                BLOCKER,
                f"第{chapter_number}章结果与大纲意图明显不对齐。",
                "重写本章或修订大纲，确保核心事件、关键对象和章尾结果互相兑现。",
                chapter_number,
                {
                    "outline_terms_checked": len(outline_terms),
                    "matched_terms": len(matched),
                    "alignment_ratio": round(ratio, 2),
                },
            )
        )
    elif ratio < PLAN_ALIGNMENT_WARNING_RATIO:
        issues.append(
            _issue(
                "chapter_contract.outline_weak_alignment",
                WARNING,
                f"第{chapter_number}章结果与大纲意图对齐偏弱。",
                "人工复核本章是否偏离原定事件；必要时补写关键事件或更新大纲。",
                chapter_number,
                {
                    "outline_terms_checked": len(outline_terms),
                    "matched_terms": len(matched),
                    "alignment_ratio": round(ratio, 2),
                },
            )
        )

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": 1,
            "blocker_count": blocker_count,
            "warning_count": warning_count,
            "outline_terms_checked": len(outline_terms),
            "matched_terms": len(matched),
            "alignment_ratio": round(ratio, 2),
            "skipped": False,
        },
        "issues": issues,
    }


def audit_contracts_for_chapters(
    chapters: list[dict[str, Any]],
    contracts: list[dict[str, Any]],
    outlines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Audit saved plan/result contracts, deriving metadata-only findings for gaps."""

    by_chapter = {int(row.get("chapter_number") or 0): row for row in contracts}
    outlines_by_chapter = {
        int(row.get("chapter_number") or 0): str(row.get("outline") or "")
        for row in (outlines or [])
    }
    issues: list[dict[str, Any]] = []
    checked = 0
    missing_records = 0
    alignment_checked = 0
    plan_checked = 0
    plan_missing_records = 0

    for chapter in chapters:
        chapter_number = int(chapter.get("chapter_number") or 0)
        if chapter_number <= 0:
            continue
        outline_text = outlines_by_chapter.get(chapter_number, "")
        row = by_chapter.get(chapter_number)
        plan_basis_text = outline_text
        if row:
            checked += 1
            contract = contract_from_row(row)
            report = audit_chapter_result_contract(contract)
            issues.extend(report.get("issues") or [])

            plan_contract = plan_contract_from_row(row)
            if _contract_has_any_field(plan_contract):
                plan_checked += 1
                plan_report = audit_chapter_plan_contract(plan_contract)
                issues.extend(plan_report.get("issues") or [])
                plan_basis_text = _contract_fields_text(plan_contract) or outline_text
            elif outline_text:
                plan_missing_records += 1
                issues.append(
                    _issue(
                        "chapter_contract.plan_missing_record",
                        WARNING,
                        f"第{chapter_number}章没有落库的写前章节契约。",
                        "通过生成流程重新锁定本章写前契约，或补写计划契约后再做最终发布检查。",
                        chapter_number,
                        {"source": "outline_without_locked_plan"},
                    )
                )
        else:
            missing_records += 1
            contract = build_chapter_result_contract(
                novel_id=str(chapter.get("novel_id") or ""),
                chapter_number=chapter_number,
                title=str(chapter.get("title") or ""),
                content=str(chapter.get("content") or ""),
                source="derived_missing_record",
            )
            derived_report = audit_chapter_result_contract(contract)
            if any(issue.get("severity") == BLOCKER for issue in derived_report.get("issues", [])):
                issues.extend(derived_report.get("issues") or [])
            else:
                issues.append(
                    _issue(
                        "chapter_contract.missing_record",
                        WARNING,
                        f"第{chapter_number}章没有落库的章节结果契约。",
                        "通过章节写入服务重新保存本章，或补写契约记录后再做最终发布检查。",
                        chapter_number,
                        {"source": "derived_missing_record"},
                    )
                )
            if outline_text:
                plan_missing_records += 1
                issues.append(
                    _issue(
                        "chapter_contract.plan_missing_record",
                        WARNING,
                        f"第{chapter_number}章没有落库的写前章节契约。",
                        "通过生成流程重新锁定本章写前契约，或补写计划契约后再做最终发布检查。",
                        chapter_number,
                        {"source": "missing_contract_row"},
                    )
                )

        if outline_text:
            alignment_report = audit_chapter_plan_alignment(
                contract,
                outline_text=plan_basis_text,
                content=str(chapter.get("content") or ""),
            )
            if not (alignment_report.get("summary") or {}).get("skipped"):
                alignment_checked += 1
            issues.extend(alignment_report.get("issues") or [])

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": checked,
            "missing_records": missing_records,
            "plan_checked": plan_checked,
            "plan_missing_records": plan_missing_records,
            "alignment_checked": alignment_checked,
            "blocker_count": blocker_count,
            "warning_count": warning_count,
        },
        "issues": issues,
    }


async def build_chapter_result_contract_report_async(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str = "write_gate_preview",
    outline_text: str | None = None,
) -> dict[str, Any]:
    """Build a metadata-only result contract report without saving it."""

    if outline_text is None:
        outline_text = await _load_outline_text_async(novel_id, chapter_number)
    existing = await async_fetch_one(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    contract, report = _build_result_contract_and_report(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        source=source,
        outline_text=outline_text or "",
        existing=existing,
    )
    return public_contract_report(report)


def build_chapter_result_contract_report_sync(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str = "write_gate_preview",
    outline_text: str | None = None,
) -> dict[str, Any]:
    """Build a metadata-only result contract report without saving it."""

    if outline_text is None:
        outline_text = _load_outline_text_sync(novel_id, chapter_number)
    existing = fetch_one(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    contract, report = _build_result_contract_and_report(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        source=source,
        outline_text=outline_text or "",
        existing=existing,
    )
    return public_contract_report(report)


async def save_chapter_plan_contract_async(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    outline_text: str,
    source: str = "outline_heuristic",
) -> dict[str, Any]:
    contract = build_chapter_plan_contract(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        outline_text=outline_text,
        source=source,
    )
    report = audit_chapter_plan_contract(contract)
    fields = contract.fields
    missing_json = json.dumps(report["summary"]["missing_fields"], ensure_ascii=False)
    audit_json = json.dumps(_audit_json(report), ensure_ascii=False)
    existing = await async_fetch_one(
        "SELECT id FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    if existing:
        await async_execute_query(
            """UPDATE chapter_result_contracts
               SET planned_goal = ?, planned_obstacle = ?, planned_new_information = ?,
                   planned_state_change = ?, planned_cost = ?, planned_hook = ?,
                   plan_source = ?, plan_confidence = ?, plan_missing_fields = ?,
                   plan_audit_json = ?, plan_locked_at = CURRENT_TIMESTAMP,
                   updated_at = CURRENT_TIMESTAMP
               WHERE novel_id = ? AND chapter_number = ?""",
            (
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
                novel_id,
                chapter_number,
            ),
        )
    else:
        await async_execute_query(
            """INSERT INTO chapter_result_contracts
               (id, novel_id, chapter_id, chapter_number, goal, obstacle,
                new_information, state_change, cost, hook, source, confidence,
                missing_fields, audit_json, planned_goal, planned_obstacle,
                planned_new_information, planned_state_change, planned_cost,
                planned_hook, plan_source, plan_confidence, plan_missing_fields,
                plan_audit_json, plan_locked_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                f"contract_{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}",
                novel_id,
                None,
                chapter_number,
                "",
                "",
                "",
                "",
                "",
                "",
                "pending_result",
                0,
                "[]",
                "{}",
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
            ),
        )
    return public_plan_contract_report(report)


def save_chapter_plan_contract_sync(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    outline_text: str,
    source: str = "outline_heuristic",
) -> dict[str, Any]:
    contract = build_chapter_plan_contract(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        outline_text=outline_text,
        source=source,
    )
    report = audit_chapter_plan_contract(contract)
    fields = contract.fields
    missing_json = json.dumps(report["summary"]["missing_fields"], ensure_ascii=False)
    audit_json = json.dumps(_audit_json(report), ensure_ascii=False)
    existing = fetch_one(
        "SELECT id FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    if existing:
        execute_query(
            """UPDATE chapter_result_contracts
               SET planned_goal = ?, planned_obstacle = ?, planned_new_information = ?,
                   planned_state_change = ?, planned_cost = ?, planned_hook = ?,
                   plan_source = ?, plan_confidence = ?, plan_missing_fields = ?,
                   plan_audit_json = ?, plan_locked_at = CURRENT_TIMESTAMP,
                   updated_at = CURRENT_TIMESTAMP
               WHERE novel_id = ? AND chapter_number = ?""",
            (
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
                novel_id,
                chapter_number,
            ),
        )
    else:
        execute_query(
            """INSERT INTO chapter_result_contracts
               (id, novel_id, chapter_id, chapter_number, goal, obstacle,
                new_information, state_change, cost, hook, source, confidence,
                missing_fields, audit_json, planned_goal, planned_obstacle,
                planned_new_information, planned_state_change, planned_cost,
                planned_hook, plan_source, plan_confidence, plan_missing_fields,
                plan_audit_json, plan_locked_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                f"contract_{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}",
                novel_id,
                None,
                chapter_number,
                "",
                "",
                "",
                "",
                "",
                "",
                "pending_result",
                0,
                "[]",
                "{}",
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
            ),
        )
    return public_plan_contract_report(report)


async def save_chapter_result_contract_async(
    *,
    novel_id: str,
    chapter_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str = "heuristic",
    outline_text: str | None = None,
) -> dict[str, Any]:
    safe_chapter_id = chapter_id or None
    if outline_text is None:
        outline_text = await _load_outline_text_async(novel_id, chapter_number)
    existing = await async_fetch_one(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    contract, report = _build_result_contract_and_report(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        source=source,
        outline_text=outline_text or "",
        existing=existing,
    )
    missing_fields = report["summary"]["missing_fields"]
    fields = contract.fields
    audit_json = json.dumps(_audit_json(report), ensure_ascii=False)
    missing_json = json.dumps(missing_fields, ensure_ascii=False)
    if existing:
        await async_execute_query(
            """UPDATE chapter_result_contracts
               SET chapter_id = ?, goal = ?, obstacle = ?, new_information = ?,
                   state_change = ?, cost = ?, hook = ?, source = ?, confidence = ?,
                   missing_fields = ?, audit_json = ?, updated_at = CURRENT_TIMESTAMP
               WHERE novel_id = ? AND chapter_number = ?""",
            (
                safe_chapter_id,
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
                novel_id,
                chapter_number,
            ),
        )
    else:
        await async_execute_query(
            """INSERT INTO chapter_result_contracts
               (id, novel_id, chapter_id, chapter_number, goal, obstacle,
                new_information, state_change, cost, hook, source, confidence,
                missing_fields, audit_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"contract_{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}",
                novel_id,
                safe_chapter_id,
                chapter_number,
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
            ),
        )
    return public_contract_report(report)


def save_chapter_result_contract_sync(
    *,
    novel_id: str,
    chapter_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str = "heuristic",
    outline_text: str | None = None,
) -> dict[str, Any]:
    safe_chapter_id = chapter_id or None
    if outline_text is None:
        outline_text = _load_outline_text_sync(novel_id, chapter_number)
    existing = fetch_one(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    contract, report = _build_result_contract_and_report(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        source=source,
        outline_text=outline_text or "",
        existing=existing,
    )
    missing_fields = report["summary"]["missing_fields"]
    fields = contract.fields
    audit_json = json.dumps(_audit_json(report), ensure_ascii=False)
    missing_json = json.dumps(missing_fields, ensure_ascii=False)
    if existing:
        execute_query(
            """UPDATE chapter_result_contracts
               SET chapter_id = ?, goal = ?, obstacle = ?, new_information = ?,
                   state_change = ?, cost = ?, hook = ?, source = ?, confidence = ?,
                   missing_fields = ?, audit_json = ?, updated_at = CURRENT_TIMESTAMP
               WHERE novel_id = ? AND chapter_number = ?""",
            (
                safe_chapter_id,
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
                novel_id,
                chapter_number,
            ),
        )
    else:
        execute_query(
            """INSERT INTO chapter_result_contracts
               (id, novel_id, chapter_id, chapter_number, goal, obstacle,
                new_information, state_change, cost, hook, source, confidence,
                missing_fields, audit_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"contract_{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}",
                novel_id,
                safe_chapter_id,
                chapter_number,
                fields["goal"],
                fields["obstacle"],
                fields["new_information"],
                fields["state_change"],
                fields["cost"],
                fields["hook"],
                source,
                contract.confidence,
                missing_json,
                audit_json,
            ),
        )
    return public_contract_report(report)


def fetch_chapter_result_contracts(novel_id: str) -> list[dict[str, Any]]:
    return fetch_all(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )


def fetch_chapter_plan_contract(novel_id: str, chapter_number: int) -> dict[str, Any] | None:
    return fetch_one(
        "SELECT * FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )


def contract_from_row(row: dict[str, Any]) -> ChapterResultContract:
    return ChapterResultContract(
        novel_id=str(row.get("novel_id") or ""),
        chapter_number=int(row.get("chapter_number") or 0),
        title="",
        fields={field: str(row.get(field) or "") for field in CONTRACT_FIELDS},
        source=str(row.get("source") or "saved"),
        confidence=float(row.get("confidence") or 0),
    )


def plan_contract_from_row(row: dict[str, Any]) -> ChapterResultContract:
    return ChapterResultContract(
        novel_id=str(row.get("novel_id") or ""),
        chapter_number=int(row.get("chapter_number") or 0),
        title="",
        fields={field: str(row.get(PLAN_COLUMN_BY_FIELD[field]) or "") for field in CONTRACT_FIELDS},
        source=str(row.get("plan_source") or "saved_plan"),
        confidence=float(row.get("plan_confidence") or 0),
    )


def public_contract_report(report: dict[str, Any]) -> dict[str, Any]:
    issues = []
    for issue in list(report.get("issues") or [])[:8]:
        issues.append(
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "message": issue.get("message", ""),
                "suggestion": issue.get("suggestion", ""),
                "chapter_number": issue.get("chapter_number"),
                "evidence": issue.get("evidence", {}),
            }
        )
    return {
        "passed": bool(report.get("passed")),
        "llm_calls": False,
        "content_included": False,
        "summary": dict(report.get("summary") or {}),
        "field_status": dict(report.get("field_status") or {}),
        "issues": issues,
    }


def public_plan_contract_report(report: dict[str, Any]) -> dict[str, Any]:
    payload = public_contract_report(report)
    payload["summary"]["contract_type"] = "chapter_plan"
    return payload


def _build_result_contract_and_report(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    source: str,
    outline_text: str,
    existing: dict[str, Any] | None,
) -> tuple[ChapterResultContract, dict[str, Any]]:
    plan_basis_text = outline_text or ""
    if existing:
        plan_basis_text = _contract_fields_text(plan_contract_from_row(existing)) or plan_basis_text
    contract = build_chapter_result_contract(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        source=source,
    )
    report = _combine_contract_reports(
        audit_chapter_result_contract(contract),
        audit_chapter_plan_alignment(contract, outline_text=plan_basis_text, content=content),
    )
    return contract, report


def _combine_contract_reports(*reports: dict[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    summary: dict[str, Any] = {}
    field_status: dict[str, bool] = {}
    for index, report in enumerate(reports):
        if not report:
            continue
        issues.extend(report.get("issues") or [])
        report_summary = dict(report.get("summary") or {})
        if index == 0:
            summary.update(report_summary)
        else:
            summary[f"alignment_{index}"] = report_summary
        field_status.update(report.get("field_status") or {})

    blocker_count = sum(1 for issue in issues if issue.get("severity") == BLOCKER)
    warning_count = sum(1 for issue in issues if issue.get("severity") == WARNING)
    summary["blocker_count"] = blocker_count
    summary["warning_count"] = warning_count
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": summary,
        "issues": issues,
        "field_status": field_status,
    }


def _contract_has_any_field(contract: ChapterResultContract | dict[str, Any]) -> bool:
    normalized = _normalize_contract(contract)
    return any(str(normalized["fields"].get(field) or "").strip() for field in CONTRACT_FIELDS)


def _contract_fields_text(contract: ChapterResultContract | dict[str, Any]) -> str:
    normalized = _normalize_contract(contract)
    lines = []
    for field in CONTRACT_FIELDS:
        value = str(normalized["fields"].get(field) or "").strip()
        if value:
            lines.append(value)
    return "\n".join(lines)


async def _load_outline_text_async(novel_id: str, chapter_number: int) -> str:
    row = await async_fetch_one(
        "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    return str(row.get("outline") or "") if row else ""


def _load_outline_text_sync(novel_id: str, chapter_number: int) -> str:
    row = fetch_one(
        "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    return str(row.get("outline") or "") if row else ""


def _split_sentences(content: str) -> list[str]:
    text = re.sub(r"\s+", " ", content or "").strip()
    if not text:
        return []
    parts = re.split(r"(?<=[。！？!?])\s*|[\n\r]+", text)
    return [_clip(part) for part in parts if part and part.strip()]


def _extract_intent_terms(text: str, *, limit: int = 48) -> set[str]:
    normalized = re.sub(r"\s+", "", text or "")
    if not normalized:
        return set()

    counts: dict[str, int] = {}
    for word in re.findall(r"[A-Za-z0-9_]{3,}", normalized.lower()):
        if word not in PLAN_STOP_TERMS:
            counts[word] = counts.get(word, 0) + 1

    for seq in re.findall(r"[\u4e00-\u9fff]{2,32}", normalized):
        for size in (4, 3, 2):
            if len(seq) < size:
                continue
            for start in range(0, len(seq) - size + 1):
                term = seq[start:start + size]
                if _is_usable_intent_term(term):
                    counts[term] = counts.get(term, 0) + 1

    ranked = sorted(counts, key=lambda item: (-len(item), -counts[item], item))
    selected: list[str] = []
    for term in ranked:
        if any(term in existing for existing in selected):
            continue
        selected = [existing for existing in selected if existing not in term]
        selected.append(term)
        if len(selected) >= limit:
            break
    return set(selected)


def _is_usable_intent_term(term: str) -> bool:
    if not term or len(term) < 2:
        return False
    if term in PLAN_STOP_TERMS:
        return False
    if any(stop in term for stop in PLAN_STOP_TERMS):
        return False
    if len(set(term)) == 1:
        return False
    if re.fullmatch(r"\d+", term):
        return False
    if len(term) == 2 and term in {"知道", "明白", "发现", "决定", "突然", "但是", "然而"}:
        return False
    return True


def _select_sentence(field: str, sentences: list[str]) -> str:
    keywords = FIELD_KEYWORDS[field]
    pool = sentences[-3:] if field == "hook" else sentences
    for sentence in pool:
        if any(keyword in sentence for keyword in keywords):
            if field == "hook" and not _looks_like_hook(sentence):
                continue
            return _clip(sentence)
    return ""


def _looks_like_hook(sentence: str) -> bool:
    stripped = sentence.strip()
    if not stripped:
        return False
    if stripped.endswith(("？", "?", "！", "!", "……")):
        return True
    return any(keyword in stripped for keyword in FIELD_KEYWORDS["hook"])


def _clip(text: str, limit: int = 120) -> str:
    normalized = re.sub(r"\s+", " ", text or "").strip()
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 1] + "…"


def _normalize_contract(contract: ChapterResultContract | dict[str, Any]) -> dict[str, Any]:
    if isinstance(contract, ChapterResultContract):
        return {
            "novel_id": contract.novel_id,
            "chapter_number": contract.chapter_number,
            "fields": dict(contract.fields),
        }
    return {
        "novel_id": str(contract.get("novel_id") or ""),
        "chapter_number": int(contract.get("chapter_number") or 0),
        "fields": {field: str(contract.get(field) or "") for field in CONTRACT_FIELDS},
    }


def _issue(
    code: str,
    severity: str,
    message: str,
    suggestion: str,
    chapter_number: int,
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


def _audit_json(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "passed": bool(report.get("passed")),
        "llm_calls": False,
        "content_included": False,
        "summary": dict(report.get("summary") or {}),
        "issues": [
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "chapter_number": issue.get("chapter_number"),
                "evidence": issue.get("evidence", {}),
            }
            for issue in report.get("issues", [])
        ],
    }
