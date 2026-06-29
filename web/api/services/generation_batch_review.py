"""生成批次复盘聚合。

只返回任务与章节元数据，不返回正文、prompt、provider payload 或密钥。
"""

from __future__ import annotations

from typing import Any

from web.api.services.chapter_self_check_plan import build_self_check_plan
from web.api.services.generation_run_strategy import build_generation_run_strategy
from web.api.services.generation_task_store import GenerationTaskStore
from web.api.services.publish_readiness import (
    ReadinessOptions,
    evaluate_novel_publish_readiness,
)
from web.database import fetch_one


TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
PHASE_REVIEW_REQUIRED_ITEM_IDS = [
    "character_state",
    "foreshadowing_debt",
    "mainline_drift",
    "failure_recovery",
    "publish_compliance",
]


def build_generation_batch_review(
    task_id: str,
    *,
    task_status: dict[str, Any] | None = None,
    task_store: GenerationTaskStore | None = None,
) -> dict[str, Any]:
    """返回单个生成任务的批次复盘摘要。"""

    store = task_store or GenerationTaskStore()
    persisted = store.get_task(task_id) or {}
    if not task_status and not persisted:
        raise LookupError("task not found")

    status = {**persisted, **(task_status or {})}
    events = store.list_events(task_id, limit=200)
    task_started = _find_event(events, "task_started")
    start_payload = task_started.get("payload") if task_started else {}
    config = persisted.get("config") or {}

    novel_id = status.get("novel_id") or persisted.get("novel_id") or config.get("novel_id") or ""
    start_chapter = _positive_int(start_payload.get("start_chapter"), 1)
    end_chapter = _positive_int(
        start_payload.get("total_chapters"),
        _positive_int(status.get("total_chapters"), start_chapter),
    )
    novel_defaults = _novel_generation_defaults(novel_id)
    target_total_chapters = max(
        end_chapter,
        _positive_int(novel_defaults.get("target_chapters"), end_chapter),
    )
    chapter_length = _positive_int(
        start_payload.get("chapter_length")
        or config.get("chapter_length")
        or novel_defaults.get("chapter_length"),
        3000,
    )
    long_serial_mode = bool(start_payload.get("long_serial_mode", config.get("long_serial_mode", False)))
    completed_numbers = sorted(
        set(_chapter_numbers(status.get("completed_chapter_numbers")) + _event_chapters(events, "chapter_completed"))
    )
    failed_numbers = sorted(
        set(_chapter_numbers(status.get("failed_chapter_numbers")) + _event_chapters(events, "chapter_failed"))
    )
    target_numbers = [number for number in range(start_chapter, end_chapter + 1)]
    terminal = status.get("status") in TERMINAL_STATUSES

    self_check = _self_check_summary(novel_id, target_numbers)
    story_scale_quality = _story_scale_quality_summary(events)
    publish_compliance = _publish_compliance_summary(novel_id, events)
    phase_review_completion = _phase_review_completion(events, start_chapter, end_chapter)
    recommendation = _recommendation(
        terminal=terminal,
        failed_count=len(failed_numbers),
        self_check=self_check,
        story_scale_quality=story_scale_quality,
        publish_compliance=publish_compliance,
    )
    pipeline = _pipeline_summary(
        recommendation=recommendation,
        terminal=terminal,
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        current_chapter_count=len(target_numbers),
        target_total_chapters=target_total_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
        phase_review_completed=bool(phase_review_completion),
    )
    if pipeline.get("next_action", {}).get("action") == "phase_review":
        recommendation = {
            "action": "phase_gate_review",
            "expand_allowed": False,
            "message": "已到达阶段闸门，先完成人工阶段复核，再扩大下一批。",
        }
    next_run = _next_run_config(
        recommendation=recommendation,
        end_chapter=end_chapter,
        current_chapter_count=len(target_numbers),
        target_total_chapters=target_total_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    phase_review_checklist = _phase_review_checklist(
        pipeline=pipeline,
        end_chapter=end_chapter,
        current_chapter_count=len(target_numbers),
        target_total_chapters=target_total_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
        completion=phase_review_completion,
    )
    if (
        recommendation.get("expand_allowed")
        and not next_run.get("available")
        and next_run.get("blocked_reason") == "target_complete"
    ):
        recommendation = {
            "action": "target_complete",
            "expand_allowed": False,
            "message": "已覆盖目标章节，无需继续扩大批次。",
        }

    return {
        "task_id": task_id,
        "novel_id": novel_id,
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "range": {
            "start_chapter": start_chapter,
            "end_chapter": end_chapter,
            "target_chapters": len(target_numbers),
            "target_total_chapters": target_total_chapters,
        },
        "task": {
            "status": status.get("status") or "unknown",
            "is_terminal": terminal,
            "completed_count": len(completed_numbers),
            "failed_count": len(failed_numbers),
            "completed_chapters": completed_numbers,
            "failed_chapters": failed_numbers,
            "progress_percent": float(status.get("progress_percent") or 0),
        },
        "self_check": self_check,
        "story_scale_quality": story_scale_quality,
        "publish_compliance": publish_compliance,
        "pipeline": pipeline,
        "phase_review_checklist": phase_review_checklist,
        "recommendation": recommendation,
        "next_run": next_run,
    }


def _find_event(events: list[dict[str, Any]], event_type: str) -> dict[str, Any]:
    for event in events:
        if event.get("event_type") == event_type:
            return event
    return {}


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return int(default)
    return parsed if parsed > 0 else int(default)


def _chapter_numbers(value: Any) -> list[int]:
    if not isinstance(value, list):
        return []
    numbers: list[int] = []
    for item in value:
        try:
            number = int(item)
        except (TypeError, ValueError):
            continue
        if number > 0:
            numbers.append(number)
    return numbers


def _novel_generation_defaults(novel_id: str) -> dict[str, Any]:
    if not novel_id:
        return {}
    row = fetch_one(
        "SELECT target_chapters, chapter_length FROM novels WHERE id = ?",
        (novel_id,),
    )
    return dict(row or {})


def _event_chapters(events: list[dict[str, Any]], event_type: str) -> list[int]:
    return [
        int(event.get("chapter_number"))
        for event in events
        if event.get("event_type") == event_type and event.get("chapter_number")
    ]


def _self_check_summary(novel_id: str, target_numbers: list[int]) -> dict[str, Any]:
    if not novel_id:
        return _empty_self_check("missing_novel")
    try:
        plan = build_self_check_plan(novel_id)
    except LookupError:
        return _empty_self_check("missing_novel")

    target_set = set(target_numbers)
    chapters = [
        item for item in plan.get("chapters", [])
        if int(item.get("chapter_number") or 0) in target_set
    ]
    total = len(chapters)
    missing = sum(1 for item in chapters if item.get("status") == "missing")
    invalid = sum(1 for item in chapters if item.get("status") == "invalid")
    low_score = sum(1 for item in chapters if item.get("status") == "low_score")
    ok = sum(1 for item in chapters if item.get("status") == "ok")
    checked = total - missing
    coverage = round(checked / max(total, 1) * 100, 1) if total else 0.0
    status = "ready" if total and not (missing or invalid or low_score) else "action_required"
    if total == 0:
        status = "pending"
    return {
        "status": status,
        "total_chapters": total,
        "checked_count": checked,
        "coverage_pct": coverage,
        "missing_count": missing,
        "invalid_count": invalid,
        "low_score_count": low_score,
        "ok_count": ok,
    }


def _empty_self_check(reason: str) -> dict[str, Any]:
    return {
        "status": "pending",
        "reason": reason,
        "total_chapters": 0,
        "checked_count": 0,
        "coverage_pct": 0.0,
        "missing_count": 0,
        "invalid_count": 0,
        "low_score_count": 0,
        "ok_count": 0,
    }


def _story_scale_quality_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    chapter_warnings: list[dict[str, Any]] = []
    total_warnings = 0
    for event in events:
        if event.get("event_type") != "chapter_completed":
            continue
        payload = event.get("payload") or {}
        quality = payload.get("story_scale_quality") or {}
        warnings = quality.get("warnings") or quality.get("issues") or []
        warning_count = _positive_int(quality.get("warning_count"), len(warnings))
        if warning_count <= 0:
            continue
        total_warnings += warning_count
        chapter_warnings.append(
            {
                "chapter_number": event.get("chapter_number"),
                "warning_count": warning_count,
                "mode": quality.get("mode", ""),
                "label": quality.get("label", ""),
                "descriptions": [
                    str(item.get("description") or item.get("message") or "")
                    for item in warnings[:3]
                    if isinstance(item, dict)
                ],
            }
        )
    status = "ready" if total_warnings == 0 else "review"
    return {
        "status": status,
        "warning_count": total_warnings,
        "chapters_with_warnings": len(chapter_warnings),
        "chapters": sorted(chapter_warnings, key=lambda item: int(item.get("chapter_number") or 0)),
    }


def _publish_compliance_summary(novel_id: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    event_blockers = 0
    event_warnings = 0
    for event in events:
        if event.get("event_type") != "chapter_completed":
            continue
        compliance = (event.get("payload") or {}).get("publish_compliance") or {}
        event_blockers += _positive_int(
            compliance.get("critical_count", compliance.get("blocker_count")),
            0,
        )
        event_warnings += _positive_int(compliance.get("warning_count"), 0)

    project_summary = {
        "score": 0,
        "blocker_count": event_blockers,
        "warning_count": event_warnings,
        "qidian_issue_count": 0,
    }
    if novel_id and fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        result = evaluate_novel_publish_readiness(
            novel_id,
            ReadinessOptions(min_progress_pct=0.0, min_overall_health=0.0, require_self_checks=False),
        )
        issues = list(result.get("issues") or [])
        project_summary = {
            "score": int(result.get("score") or 0),
            "blocker_count": sum(1 for issue in issues if issue.get("severity") == "blocker"),
            "warning_count": sum(1 for issue in issues if issue.get("severity") == "warning"),
            "qidian_issue_count": sum(1 for issue in issues if "qidian" in str(issue.get("code") or "")),
        }

    status = "blocked" if project_summary["blocker_count"] else "review" if project_summary["warning_count"] else "ready"
    return {
        "status": status,
        "event_blocker_count": event_blockers,
        "event_warning_count": event_warnings,
        **project_summary,
    }


def _pipeline_summary(
    *,
    recommendation: dict[str, Any],
    terminal: bool,
    start_chapter: int,
    end_chapter: int,
    current_chapter_count: int,
    target_total_chapters: int,
    chapter_length: int,
    long_serial_mode: bool,
    phase_review_completed: bool = False,
) -> dict[str, Any]:
    strategy = build_generation_run_strategy(
        total_chapters=target_total_chapters,
        written_chapters=min(end_chapter, target_total_chapters),
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    smoke_chapters = _positive_int(strategy.get("smoke_chapters"), 1)
    trial_chapters = _positive_int(strategy.get("first_run_chapters"), smoke_chapters)
    stable_batch_chapters = _positive_int(strategy.get("batch_chapters"), max(current_chapter_count, 1))
    manual_review_every = _positive_int(strategy.get("manual_review_every_chapters"), 0)
    stage = _current_pipeline_stage(
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        current_chapter_count=current_chapter_count,
        target_total_chapters=target_total_chapters,
        smoke_chapters=smoke_chapters,
        trial_chapters=trial_chapters,
        manual_review_every=manual_review_every,
        mode=strategy.get("mode") or "",
    )
    phase_gate_due = stage == "phase_gate"
    next_action = _pipeline_next_action(
        recommendation=recommendation,
        terminal=terminal,
        stage=stage,
        phase_gate_due=phase_gate_due,
        phase_review_completed=phase_review_completed,
    )
    return {
        "mode": strategy.get("mode") or "",
        "mode_label": strategy.get("label") or "",
        "stage": stage,
        "stage_label": _pipeline_stage_label(stage),
        "current_batch": {
            "start_chapter": start_chapter,
            "end_chapter": end_chapter,
            "chapter_count": max(current_chapter_count, 0),
        },
        "rules": {
            "smoke_chapters": smoke_chapters,
            "trial_chapters": trial_chapters,
            "stable_batch_chapters": stable_batch_chapters,
            "manual_review_every_chapters": manual_review_every,
        },
        "phase_gate": {
            "due": phase_gate_due,
            "completed": bool(phase_review_completed),
            "manual_review_every_chapters": manual_review_every,
            "requires_manual_review": phase_gate_due and not phase_review_completed,
        },
        "next_action": next_action,
        "content_included": False,
        "llm_calls": False,
    }


def _current_pipeline_stage(
    *,
    start_chapter: int,
    end_chapter: int,
    current_chapter_count: int,
    target_total_chapters: int,
    smoke_chapters: int,
    trial_chapters: int,
    manual_review_every: int,
    mode: str,
) -> str:
    if end_chapter >= target_total_chapters:
        return "target_complete"
    if (
        mode in {"long_form", "mega_serial"}
        and manual_review_every > 0
        and end_chapter > 0
        and end_chapter % manual_review_every == 0
    ):
        return "phase_gate"
    if start_chapter == 1 and current_chapter_count <= smoke_chapters:
        return "smoke"
    if start_chapter == 1 and current_chapter_count <= trial_chapters:
        return "trial"
    return "stable_batch"


def _pipeline_stage_label(stage: str) -> str:
    labels = {
        "smoke": "接口烟测",
        "trial": "首轮试跑",
        "stable_batch": "稳定批次",
        "phase_gate": "阶段闸门",
        "target_complete": "目标完成",
    }
    return labels.get(stage, "未知阶段")


def _pipeline_next_action(
    *,
    recommendation: dict[str, Any],
    terminal: bool,
    stage: str,
    phase_gate_due: bool,
    phase_review_completed: bool = False,
) -> dict[str, Any]:
    if not terminal:
        return _pipeline_action("wait_for_completion", "等待完成", "批次仍在运行，完成后再判断下一步。")
    if recommendation.get("action") == "target_complete":
        return _pipeline_action("target_complete", "目标完成", "已覆盖目标章节，无需继续扩大批次。")
    if not recommendation.get("expand_allowed"):
        return _pipeline_action("pause_for_repair", "暂停修复", "批次复盘未通过，先处理失败、自检、质量或发布合规问题。")
    if stage == "target_complete":
        return _pipeline_action("target_complete", "目标完成", "已覆盖目标章节，无需继续扩大批次。")
    if phase_gate_due and phase_review_completed:
        return _pipeline_action("continue_expand", "继续扩大", "阶段复核已完成，可启动下一批。")
    if phase_gate_due:
        return _pipeline_action("phase_review", "阶段复核", "已到达阶段闸门，先复核人物状态、伏笔债务、主线漂移和失败恢复记录。")
    return _pipeline_action("continue_expand", "继续扩大", "批次复盘通过，可启动下一批。")


def _pipeline_action(action: str, label: str, message: str) -> dict[str, Any]:
    return {
        "action": action,
        "label": label,
        "message": message,
        "start_next_batch_allowed": action == "continue_expand",
        "requires_manual_review": action == "phase_review",
        "requires_repair": action == "pause_for_repair",
    }


def _phase_review_checklist(
    *,
    pipeline: dict[str, Any],
    end_chapter: int,
    current_chapter_count: int,
    target_total_chapters: int,
    chapter_length: int,
    long_serial_mode: bool,
    completion: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if pipeline.get("stage") != "phase_gate":
        return {
            "available": False,
            "required": False,
            "status": "not_required",
            "items": [],
            "content_included": False,
            "llm_calls": False,
        }

    next_run_after_completion = _next_run_config(
        recommendation={"expand_allowed": True},
        end_chapter=end_chapter,
        current_chapter_count=current_chapter_count,
        target_total_chapters=target_total_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    completed_ids = set(_phase_review_completed_item_ids(completion or {}))
    completed = bool(completion)
    return {
        "available": True,
        "required": True,
        "status": "completed" if completed else "action_required",
        "title": "阶段复核清单",
        "summary": "阶段复核已完成，可继续扩大下一批。" if completed else "完成五类阶段复核后，才允许继续扩大下一批。",
        "completion_required": not completed,
        "operator_can_complete_locally": True,
        "completed_at": completion.get("created_at") if completion else "",
        "completed_item_ids": sorted(completed_ids),
        "items": _phase_review_items(completed_ids),
        "next_run_after_completion": next_run_after_completion,
        "content_included": False,
        "llm_calls": False,
    }


def _phase_review_completion(
    events: list[dict[str, Any]],
    start_chapter: int,
    end_chapter: int,
) -> dict[str, Any]:
    for event in events:
        if event.get("event_type") != "phase_review_completed":
            continue
        payload = event.get("payload") or {}
        event_start = _positive_int(payload.get("start_chapter"), start_chapter)
        event_end = _positive_int(payload.get("end_chapter"), end_chapter)
        if event_start == start_chapter and event_end == end_chapter:
            return event
    return {}


def _phase_review_completed_item_ids(completion: dict[str, Any]) -> list[str]:
    payload = completion.get("payload") or {}
    values = payload.get("completed_item_ids") or []
    if not isinstance(values, list):
        return []
    return [
        str(item)
        for item in values
        if str(item) in PHASE_REVIEW_REQUIRED_ITEM_IDS
    ]


def _phase_review_items(completed_ids: set[str] | None = None) -> list[dict[str, Any]]:
    completed = completed_ids or set()
    items = [
        ("character_state", "人物状态", "核对核心人物的目标、关系、能力、情绪和立场是否与当前阶段一致。"),
        ("foreshadowing_debt", "伏笔债务", "核对已埋伏笔、未兑现承诺、悬念债务和后续回收计划。"),
        ("mainline_drift", "主线漂移", "核对当前章节推进是否偏离卷目标、阶段目标和读者期待。"),
        ("failure_recovery", "失败恢复", "核对失败章节、重试记录、断点恢复和可回滚状态是否清晰。"),
        ("publish_compliance", "发布合规", "核对起点发布风险、敏感表达、章节完整度和合规警告是否已处理。"),
    ]
    return [
        {
            "id": item_id,
            "label": label,
            "description": description,
            "required": True,
            "completed": item_id in completed,
        }
        for item_id, label, description in items
    ]


def _next_run_config(
    *,
    recommendation: dict[str, Any],
    end_chapter: int,
    current_chapter_count: int,
    target_total_chapters: int,
    chapter_length: int,
    long_serial_mode: bool,
) -> dict[str, Any]:
    if not recommendation.get("expand_allowed"):
        return _empty_next_run("recommendation_blocked", "批次复盘未通过，不能扩大下一批。")

    remaining = max(target_total_chapters - end_chapter, 0)
    if remaining <= 0:
        return _empty_next_run("target_complete", "已覆盖目标章节，无需扩大下一批。")

    strategy = build_generation_run_strategy(
        total_chapters=target_total_chapters,
        written_chapters=end_chapter,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    stable_batch = _positive_int(strategy.get("batch_chapters"), max(current_chapter_count, 1))
    first_run = _positive_int(strategy.get("first_run_chapters"), max(current_chapter_count, 1))
    current_count = max(current_chapter_count, 1)
    if remaining <= stable_batch:
        next_count = remaining
    else:
        next_count = min(remaining, stable_batch, max(current_count * 2, first_run))

    next_start = end_chapter + 1
    next_end = next_start + next_count - 1
    checkpoint_interval = min(
        next_count,
        _positive_int(strategy.get("checkpoint_interval_chapters"), max(1, min(current_count, next_count))),
    )
    return {
        "available": True,
        "blocked_reason": "",
        "type": "expanded_batch",
        "label": "复盘扩大下一批",
        "description": "基于上一批复盘结果自动计算下一段章节范围，启动前仍执行 Provider/API 与本地准备检查。",
        "start_chapter": next_start,
        "end_chapter": next_end,
        "chapter_count": next_count,
        "total_chapters": next_end,
        "target_total_chapters": target_total_chapters,
        "chapter_length": chapter_length,
        "checkpoint_interval": max(1, checkpoint_interval),
        "sequential_generation": True,
        "long_serial_mode": bool(long_serial_mode),
        "volumes": [],
        "scale": "custom",
        "requires_readiness_gate": True,
        "requires_readiness_refresh": True,
        "requires_operator_confirmation": True,
        "content_included": False,
        "llm_calls": False,
    }


def _empty_next_run(reason: str, message: str) -> dict[str, Any]:
    return {
        "available": False,
        "blocked_reason": reason,
        "message": message,
        "content_included": False,
        "llm_calls": False,
    }


def _recommendation(
    *,
    terminal: bool,
    failed_count: int,
    self_check: dict[str, Any],
    story_scale_quality: dict[str, Any],
    publish_compliance: dict[str, Any],
) -> dict[str, Any]:
    if not terminal:
        return {
            "action": "wait_for_completion",
            "expand_allowed": False,
            "message": "批次仍在运行，完成后再复盘。",
        }
    if failed_count:
        return {
            "action": "fix_failed_chapters",
            "expand_allowed": False,
            "message": "存在失败章节，先修复或重跑失败章节，再扩大批次。",
        }
    if self_check.get("status") == "action_required":
        return {
            "action": "complete_self_checks",
            "expand_allowed": False,
            "message": "本批次自检未覆盖或存在低分，先补齐自检再扩大批次。",
        }
    if publish_compliance.get("status") == "blocked":
        return {
            "action": "fix_publish_blockers",
            "expand_allowed": False,
            "message": "发布合规存在阻断项，先处理后再扩大批次。",
        }
    if story_scale_quality.get("status") == "review" or publish_compliance.get("status") == "review":
        return {
            "action": "manual_review_before_expand",
            "expand_allowed": False,
            "message": "存在分型质量或发布合规警告，建议人工复核后再扩大批次。",
        }
    return {
        "action": "expand_next_batch",
        "expand_allowed": True,
        "message": "本批次复盘通过，可考虑扩大到下一稳定批次。",
    }
