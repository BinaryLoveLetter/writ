"""千万字长篇修复计划。

本服务只做本地 metadata 编排：把发布就绪、自检队列和千万字生产闸门
汇总成可执行修复批次。它不调用 LLM，不返回正文、证据片段、prompt 或密钥。
"""

from __future__ import annotations

from typing import Any

from web.api.services.chapter_self_check_plan import build_self_check_queue
from web.api.services.generation_readiness import build_generation_readiness
from web.api.services.publish_readiness import (
    ReadinessOptions,
    evaluate_novel_publish_readiness,
)
from web.database import fetch_one


DEFAULT_REPAIR_LIMIT = 20
MAX_REPAIR_LIMIT = 50

STRUCTURAL_PREFIXES = ("manuscript.", "chapter_contract.")
SELF_CHECK_PREFIX = "self_checks."
RULE_AUDIT_PREFIX = "chapter.audit."


def build_longform_repair_plan(
    novel_id: str,
    *,
    target_chapters: int | None = None,
    chapter_length: int | None = None,
    long_serial_mode: bool = False,
    limit: int = DEFAULT_REPAIR_LIMIT,
) -> dict[str, Any]:
    """构建千万字生产前后的本地修复计划。"""

    novel = fetch_one(
        "SELECT id, title, target_chapters, chapter_length FROM novels WHERE id = ?",
        (novel_id,),
    )
    if not novel:
        raise LookupError("novel not found")

    limit = _bounded_limit(limit)
    publish_result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(
            min_progress_pct=0.0,
            min_overall_health=0.0,
            require_self_checks=False,
        ),
    )
    generation_readiness = build_generation_readiness(
        novel_id,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    self_check_queue = build_self_check_queue(novel_id, action_type="all", limit=limit)

    issue_items = _items_from_publish_issues(novel_id, publish_result.get("issues") or [], limit)
    self_check_items = _items_from_self_check_queue(novel_id, self_check_queue, limit)
    longform_items = _items_from_longform_gate(novel_id, generation_readiness, limit)
    retry_items = _retry_recovery_items(
        novel_id,
        publish_result,
        generation_readiness,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )

    batches = [
        _batch("structure_blockers", "结构阻断修复", issue_items, structural_only=True),
        _batch("chapter_interventions", "章节干预修复", issue_items, structural_only=False),
        _batch("self_check_revisions", "自检与低分修订", self_check_items),
        _batch("longform_gate", "千万字生产闸门", longform_items),
        _batch("retry_recovery", "修复后重试恢复", retry_items),
    ]

    flat_items = _dedupe_items([item for batch in batches for item in batch["items"]])
    blocker_count = sum(1 for item in flat_items if item.get("severity") == "blocker")
    warning_count = sum(1 for item in flat_items if item.get("severity") == "warning")
    llm_required_count = sum(1 for item in flat_items if item.get("requires_llm"))
    manual_required_count = sum(1 for item in flat_items if item.get("requires_manual_review"))
    status = _status(blocker_count, warning_count, flat_items, generation_readiness)

    retry_after_repair = _retry_after_repair(
        novel_id,
        blocker_count=blocker_count,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )

    return {
        "novel_id": novel_id,
        "novel_title": novel.get("title") or "",
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "summary": {
            "status": status,
            "total_items": len(flat_items),
            "blocker_items": blocker_count,
            "warning_items": warning_count,
            "llm_required_items": llm_required_count,
            "manual_required_items": manual_required_count,
            "retry_allowed_after_repair": bool(retry_after_repair["allowed"]),
            "readiness_score": publish_result.get("score", 0),
            "generation_local_status": (generation_readiness.get("summary") or {}).get("local_status", ""),
        },
        "source_readiness": {
            "publish": {
                "passed": bool(publish_result.get("passed")),
                "score": publish_result.get("score", 0),
                "summary": dict(publish_result.get("summary") or {}),
                "issue_count": len(publish_result.get("issues") or []),
            },
            "generation": {
                "local_status": (generation_readiness.get("summary") or {}).get("local_status", ""),
                "sections": dict((generation_readiness.get("summary") or {}).get("sections") or {}),
            },
            "self_check_queue": {
                "total_items": int((self_check_queue.get("summary") or {}).get("total_items") or 0),
                "estimated_total_llm_calls": int(
                    (self_check_queue.get("summary") or {}).get("estimated_total_llm_calls") or 0
                ),
            },
        },
        "repair_batches": batches,
        "retry_after_repair": retry_after_repair,
        "actions": _summary_actions(novel_id, status, retry_after_repair, long_serial_mode=long_serial_mode),
    }


def _bounded_limit(limit: int) -> int:
    try:
        value = int(limit or DEFAULT_REPAIR_LIMIT)
    except (TypeError, ValueError):
        value = DEFAULT_REPAIR_LIMIT
    return max(1, min(value, MAX_REPAIR_LIMIT))


def _items_from_publish_issues(
    novel_id: str,
    issues: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for issue in issues[:limit]:
        code = str(issue.get("code") or "")
        if not code:
            continue
        rule = _repair_rule(code)
        items.append(
            _repair_item(
                novel_id,
                issue_code=code,
                severity=str(issue.get("severity") or "warning"),
                chapter_number=issue.get("chapter_number"),
                repair_type=rule["repair_type"],
                label=rule["label"],
                reason=str(issue.get("message") or rule["label"]),
                suggestion=str(issue.get("suggestion") or ""),
                requires_llm=bool(rule["requires_llm"]),
                requires_manual_review=bool(rule["requires_manual_review"]),
                target=_target_for_rule(novel_id, rule["repair_type"], issue.get("chapter_number")),
                retry_scope=rule["retry_scope"],
                source="publish_readiness",
            )
        )
    return _dedupe_items(items)


def _items_from_self_check_queue(
    novel_id: str,
    queue: dict[str, Any],
    limit: int,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in list(queue.get("items") or [])[:limit]:
        status = str(item.get("status") or "")
        chapter_number = item.get("chapter_number")
        if status == "low_score":
            repair_type = "revise_low_score_chapter"
            label = "修订低分章节"
            target = f"/api/chapters/self-check-queue/{novel_id}/revision-draft"
            requires_llm = True
        elif status in {"missing", "invalid"}:
            repair_type = "run_or_rerun_self_check"
            label = "补齐或重跑章节自检"
            target = f"/api/chapters/self-check-queue/{novel_id}/execute"
            requires_llm = True
        else:
            continue
        items.append(
            _repair_item(
                novel_id,
                issue_code=f"self_check_queue.{status}",
                severity="warning",
                chapter_number=chapter_number,
                repair_type=repair_type,
                label=label,
                reason=str(item.get("next_step_label") or label),
                suggestion="执行前必须显式确认 LLM 调用；应用修订仍需确认。",
                requires_llm=requires_llm,
                requires_manual_review=True,
                target=target,
                retry_scope="chapter",
                source="self_check_queue",
                extra={
                    "chapter_id": item.get("chapter_id") or "",
                    "overall_score": item.get("overall_score"),
                    "checked_at": item.get("checked_at"),
                },
            )
        )
    stage_actions = list(queue.get("stage_health_actions") or [])
    for action in stage_actions[: max(0, limit - len(items))]:
        items.append(
            _repair_item(
                novel_id,
                issue_code="story_scale_health.due",
                severity="warning",
                chapter_number=action.get("chapter_number"),
                repair_type="run_story_scale_health_review",
                label=str(action.get("label") or "执行阶段体检"),
                reason="当前已到阶段体检点。",
                suggestion="复核人物状态、伏笔债务、主线漂移和失败恢复记录。",
                requires_llm=False,
                requires_manual_review=True,
                target=str(action.get("target") or f"/api/chapters/self-check-plan/{novel_id}"),
                retry_scope="novel",
                source="self_check_queue",
            )
        )
    return _dedupe_items(items)


def _items_from_longform_gate(
    novel_id: str,
    readiness: dict[str, Any],
    limit: int,
) -> list[dict[str, Any]]:
    longform = readiness.get("longform_production") or {}
    items: list[dict[str, Any]] = []
    for issue in list(longform.get("issues") or [])[:limit]:
        code = str(issue.get("code") or "")
        if not code:
            continue
        requires_llm = code in {
            "longform.publish_compliance_blocked",
            "longform.self_check_action_required",
        }
        items.append(
            _repair_item(
                novel_id,
                issue_code=code,
                severity=str(issue.get("severity") or "warning"),
                chapter_number=None,
                repair_type=_longform_repair_type(code),
                label=_longform_label(code),
                reason=str(issue.get("message") or ""),
                suggestion=str(issue.get("suggestion") or ""),
                requires_llm=requires_llm,
                requires_manual_review=True,
                target=_longform_target(novel_id, code),
                retry_scope="novel",
                source="longform_production",
            )
        )
    return _dedupe_items(items)


def _retry_recovery_items(
    novel_id: str,
    publish_result: dict[str, Any],
    readiness: dict[str, Any],
    *,
    target_chapters: int | None,
    chapter_length: int | None,
    long_serial_mode: bool,
) -> list[dict[str, Any]]:
    summary = publish_result.get("summary") or {}
    target = int(target_chapters or summary.get("target_chapters") or 0)
    written = int(summary.get("written_chapters") or 0)
    items: list[dict[str, Any]] = []
    if target > written:
        items.append(
            _repair_item(
                novel_id,
                issue_code="generation.remaining_chapters",
                severity="info",
                chapter_number=None,
                repair_type="continue_generation",
                label="继续生成剩余章节",
                reason=f"目标 {target} 章，当前已写 {written} 章。",
                suggestion="仅在 blocker 修复并重新通过 readiness gate 后继续生成。",
                requires_llm=True,
                requires_manual_review=True,
                target="/api/generator/start",
                retry_scope="batch",
                source="generation_readiness",
                extra={
                    "suggested_request": {
                        "novel_id": novel_id,
                        "total_chapters": target,
                        "chapter_length": chapter_length,
                        "long_serial_mode": bool(long_serial_mode),
                    }
                },
            )
        )
    local_status = (readiness.get("summary") or {}).get("local_status")
    if local_status in {"blocked", "action_required", "review"}:
        items.append(
            _repair_item(
                novel_id,
                issue_code=f"generation.local_status.{local_status}",
                severity="blocker" if local_status == "blocked" else "warning",
                chapter_number=None,
                repair_type="rerun_generation_readiness",
                label="修复后重跑生成准备度",
                reason=f"当前本地生成准备度为 {local_status}。",
                suggestion="修复计划完成后先重跑生成准备度，再恢复批量生成或失败项重试。",
                requires_llm=False,
                requires_manual_review=False,
                target=_readiness_target(
                    novel_id,
                    target_chapters=target_chapters,
                    chapter_length=chapter_length,
                    long_serial_mode=long_serial_mode,
                ),
                retry_scope="batch",
                source="generation_readiness",
            )
        )
    return items


def _repair_item(
    novel_id: str,
    *,
    issue_code: str,
    severity: str,
    chapter_number: Any,
    repair_type: str,
    label: str,
    reason: str,
    suggestion: str,
    requires_llm: bool,
    requires_manual_review: bool,
    target: str,
    retry_scope: str,
    source: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    scope = "chapter" if _safe_int(chapter_number) else "novel"
    item = {
        "id": f"{repair_type}:{chapter_number or 'novel'}:{issue_code}",
        "novel_id": novel_id,
        "scope": scope,
        "chapter_number": _safe_int(chapter_number) or None,
        "issue_codes": [issue_code],
        "severity": severity if severity in {"blocker", "warning", "info"} else "warning",
        "repair_type": repair_type,
        "label": label,
        "reason": reason,
        "suggestion": suggestion,
        "requires_llm": bool(requires_llm),
        "requires_manual_review": bool(requires_manual_review),
        "safe_to_auto_apply": False,
        "target": target,
        "retry_scope": retry_scope,
        "source": source,
        "content_included": False,
    }
    if extra:
        item.update(extra)
    return item


def _repair_rule(code: str) -> dict[str, Any]:
    if code == "characters.none":
        return _rule("seed_character_records", "补齐核心人物档案", False, True, "novel")
    if code in {"chapters.none", "chapters.missing_numbers"}:
        return _rule("fill_missing_chapters", "补齐缺失章节", True, True, "batch")
    if code == "chapters.duplicate_numbers":
        return _rule("normalize_chapter_numbers", "整理重复章节序号", False, True, "novel")
    if code in {"manuscript.duplicate_title", "manuscript.repeated_title_core"}:
        return _rule("repair_title_loop", "修复标题重复", False, True, "chapter")
    if code in {
        "manuscript.duplicate_content",
        "manuscript.repeated_paragraph",
        "manuscript.near_duplicate_chapter",
        "manuscript.low_progress_signal",
        "manuscript.repeated_phrase_burst",
        "manuscript.low_adjacent_event_novelty",
    }:
        return _rule("rewrite_chapter_content", "重写低推进或复读章节", True, True, "chapter")
    if code in {"chapter.empty_content", "chapter.low_word_count"}:
        return _rule("expand_chapter", "补写或扩写章节", True, True, "chapter")
    if code in {"chapter.high_slop_score", "novel.high_avg_slop_score"}:
        return _rule("anti_slop_revision", "执行去 AI 味修订", True, True, "chapter")
    if code.startswith("chapter_contract."):
        return _rule("repair_chapter_contract", "修复章节结果契约", False, True, "chapter")
    if code.startswith(RULE_AUDIT_PREFIX):
        return _rule("rule_audit_revision", "修复规则审计问题", True, True, "chapter")
    if code.startswith(SELF_CHECK_PREFIX):
        return _rule("self_check_repair", "修复自检问题", True, True, "chapter")
    if code.startswith("rhythm."):
        return _rule("rhythm_revision", "补强钩子与冲突节奏", True, True, "novel")
    if code == "health.low_overall":
        return _rule("review_project_health", "复核项目健康度", False, True, "novel")
    return _rule("manual_review", "人工复核问题", False, True, "novel")


def _rule(repair_type: str, label: str, requires_llm: bool, requires_manual_review: bool, retry_scope: str) -> dict[str, Any]:
    return {
        "repair_type": repair_type,
        "label": label,
        "requires_llm": requires_llm,
        "requires_manual_review": requires_manual_review,
        "retry_scope": retry_scope,
    }


def _target_for_rule(novel_id: str, repair_type: str, chapter_number: Any) -> str:
    number = _safe_int(chapter_number)
    if repair_type == "anti_slop_revision" and number:
        return f"/api/novels/{novel_id}/anti-slop/{number}"
    if repair_type == "rule_audit_revision" and number:
        return f"/api/novels/{novel_id}/rule-audit/{number}"
    if repair_type in {"fill_missing_chapters", "expand_chapter", "rewrite_chapter_content"}:
        return "/api/generator/start"
    if repair_type == "self_check_repair":
        return f"/api/chapters/self-check-queue/{novel_id}?action_type=all&limit=20"
    if repair_type == "seed_character_records":
        return f"/api/characters/?novel_id={novel_id}"
    return f"/api/chapters/interventions/{novel_id}"


def _longform_repair_type(code: str) -> str:
    if code == "longform.target_word_goal_below_10m":
        return "adjust_mega_serial_target"
    if code == "longform.long_chain_regression_blocked":
        return "fix_long_chain_regression"
    if code == "longform.publish_compliance_blocked":
        return "complete_publish_blocker_repairs"
    if code == "longform.self_check_action_required":
        return "complete_self_check_repairs"
    if code == "longform.stage_health_due":
        return "run_story_scale_health_review"
    if code.startswith("longform.safeguard_missing"):
        return "repair_generation_safeguard"
    return "review_longform_gate"


def _longform_label(code: str) -> str:
    labels = {
        "longform.target_word_goal_below_10m": "调整为千万字目标",
        "longform.long_chain_regression_blocked": "修复长链路回归",
        "longform.publish_compliance_blocked": "处理发布阻断项",
        "longform.self_check_action_required": "完成章节自检修复",
        "longform.stage_health_due": "执行阶段体检",
    }
    if code.startswith("longform.safeguard_missing"):
        return "补齐生成安全约束"
    return labels.get(code, "复核千万字生产闸门")


def _longform_target(novel_id: str, code: str) -> str:
    if code == "longform.long_chain_regression_blocked":
        return "/api/novels/diagnostics/long-chain-regression"
    if code == "longform.publish_compliance_blocked":
        return f"/api/novels/{novel_id}/publish-readiness?min_progress_pct=0&min_overall_health=0"
    if code == "longform.self_check_action_required":
        return f"/api/chapters/self-check-queue/{novel_id}?action_type=all&limit=20"
    if code == "longform.stage_health_due":
        return f"/api/chapters/self-check-plan/{novel_id}"
    return f"/api/novels/{novel_id}/generation-readiness?long_serial_mode=true"


def _batch(
    name: str,
    label: str,
    items: list[dict[str, Any]],
    *,
    structural_only: bool | None = None,
) -> dict[str, Any]:
    if structural_only is True:
        selected = [
            item
            for item in items
            if any(str(code).startswith(STRUCTURAL_PREFIXES) for code in item.get("issue_codes") or [])
        ]
    elif structural_only is False:
        selected = [
            item
            for item in items
            if not any(str(code).startswith(STRUCTURAL_PREFIXES) for code in item.get("issue_codes") or [])
        ]
    else:
        selected = list(items)
    selected = _dedupe_items(selected)
    blocker_count = sum(1 for item in selected if item.get("severity") == "blocker")
    warning_count = sum(1 for item in selected if item.get("severity") == "warning")
    return {
        "name": name,
        "label": label,
        "status": "blocked" if blocker_count else "action_required" if selected else "ready",
        "item_count": len(selected),
        "blocker_count": blocker_count,
        "warning_count": warning_count,
        "llm_required_count": sum(1 for item in selected if item.get("requires_llm")),
        "content_included": False,
        "items": selected,
    }


def _status(
    blocker_count: int,
    warning_count: int,
    items: list[dict[str, Any]],
    readiness: dict[str, Any],
) -> str:
    if blocker_count:
        return "blocked"
    local_status = (readiness.get("summary") or {}).get("local_status")
    if local_status == "blocked":
        return "blocked"
    if local_status in {"action_required", "review"}:
        return str(local_status)
    if items or warning_count:
        return "action_required"
    return "ready"


def _retry_after_repair(
    novel_id: str,
    *,
    blocker_count: int,
    target_chapters: int | None,
    chapter_length: int | None,
    long_serial_mode: bool,
) -> dict[str, Any]:
    targets = [
        _readiness_target(
            novel_id,
            target_chapters=target_chapters,
            chapter_length=chapter_length,
            long_serial_mode=long_serial_mode,
        ),
        f"/api/novels/{novel_id}/publish-readiness?min_progress_pct=0&min_overall_health=0",
    ]
    requires = ["rerun_generation_readiness", "rerun_publish_readiness"]
    if blocker_count:
        requires.insert(0, "complete_blocker_repair_items")
    return {
        "allowed": blocker_count == 0,
        "blocked_reason": "仍有 blocker 修复项未完成。" if blocker_count else "",
        "requires": requires,
        "targets": targets,
        "batch_retry_target": "/api/generator/batches/{batch_id}/retry-failed",
        "content_included": False,
    }


def _summary_actions(
    novel_id: str,
    status: str,
    retry_after_repair: dict[str, Any],
    *,
    long_serial_mode: bool,
) -> list[dict[str, Any]]:
    actions = [
        {
            "type": "rerun_generation_readiness",
            "label": "重跑生成准备度",
            "target": f"/api/novels/{novel_id}/generation-readiness?long_serial_mode={str(bool(long_serial_mode)).lower()}",
            "requires_llm": False,
        },
        {
            "type": "rerun_publish_readiness",
            "label": "重跑发布就绪检查",
            "target": f"/api/novels/{novel_id}/publish-readiness?min_progress_pct=0&min_overall_health=0",
            "requires_llm": False,
        },
    ]
    if status == "blocked":
        actions.insert(
            0,
            {
                "type": "complete_repair_plan",
                "label": "先完成 blocker 修复项",
                "requires_llm": False,
            },
        )
    if retry_after_repair.get("allowed"):
        actions.append(
            {
                "type": "retry_failed_batch_after_guard_passes",
                "label": "通过 gate 后重试失败批次",
                "target": retry_after_repair.get("batch_retry_target"),
                "requires_llm": True,
            }
        )
    return actions


def _readiness_target(
    novel_id: str,
    *,
    target_chapters: int | None,
    chapter_length: int | None,
    long_serial_mode: bool,
) -> str:
    return f"/api/novels/{novel_id}/generation-readiness" + _query(
        {
            "long_serial_mode": str(bool(long_serial_mode)).lower(),
            "target_chapters": target_chapters,
            "chapter_length": chapter_length,
        }
    )


def _query(params: dict[str, Any]) -> str:
    pairs = [
        f"{key}={value}"
        for key, value in params.items()
        if value is not None and value != ""
    ]
    return "?" + "&".join(pairs) if pairs else ""


def _dedupe_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    result: list[dict[str, Any]] = []
    for item in items:
        key = (
            item.get("repair_type"),
            item.get("chapter_number"),
            tuple(item.get("issue_codes") or []),
            item.get("source"),
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _safe_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
