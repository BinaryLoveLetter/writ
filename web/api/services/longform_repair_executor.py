"""千万字修复执行编排器。

本服务只编排已有本地 gate、自检队列、低分修订批次和失败批次重试。
除显式确认的自检/修订动作外，不触发 LLM；所有响应保持 metadata-only。
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from typing import Any

from web.api.services.chapter_self_check_plan import (
    build_self_check_queue,
    execute_self_check_queue,
    prepare_low_score_revision_batch,
)
from web.api.services.generation_readiness import build_generation_readiness
from web.api.services.longform_repair_plan import build_longform_repair_plan
from web.api.services.publish_readiness import (
    ReadinessOptions,
    evaluate_novel_publish_readiness,
)


DEFAULT_EXECUTION_LIMIT = 20
MAX_EXECUTION_LIMIT = 50
DEFAULT_REVISION_LIMIT = 3
MAX_REVISION_LIMIT = 5

LOCAL_GATE_TYPES = {"rerun_generation_readiness", "rerun_publish_readiness"}
SECRET_PATTERNS = [
    re.compile(r"sk-(?:cp|ant|proj)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]


def build_longform_repair_execution_queue(
    novel_id: str,
    *,
    target_chapters: int | None = None,
    chapter_length: int | None = None,
    long_serial_mode: bool = False,
    limit: int = DEFAULT_EXECUTION_LIMIT,
    revision_limit: int = DEFAULT_REVISION_LIMIT,
    retry_batch_id: str | None = None,
) -> dict[str, Any]:
    """把修复计划投影成可控执行队列。"""

    limit = _bounded(limit, default=DEFAULT_EXECUTION_LIMIT, maximum=MAX_EXECUTION_LIMIT)
    revision_limit = _bounded(
        revision_limit,
        default=DEFAULT_REVISION_LIMIT,
        maximum=MAX_REVISION_LIMIT,
    )
    plan = build_longform_repair_plan(
        novel_id,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
        limit=limit,
    )
    self_check_queue = build_self_check_queue(novel_id, action_type="all", limit=limit)
    steps = _execution_steps_from_plan(
        novel_id,
        plan,
        self_check_queue,
        revision_limit=revision_limit,
        retry_batch_id=retry_batch_id,
    )
    summary = _queue_summary(plan, steps)
    return {
        "novel_id": novel_id,
        "novel_title": plan.get("novel_title") or "",
        "dry_run": True,
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "summary": summary,
        "steps": steps,
        "source_plan_summary": dict(plan.get("summary") or {}),
        "safeguards": {
            "metadata_only": True,
            "content_returned": False,
            "prompt_returned": False,
            "secret_values_returned": False,
            "llm_steps_require_confirm_llm": True,
            "revision_batch_has_rollback_snapshots": True,
            "retry_failed_batch_requires_batch_id": True,
        },
    }


async def execute_longform_repair_queue(
    novel_id: str,
    *,
    target_chapters: int | None = None,
    chapter_length: int | None = None,
    long_serial_mode: bool = False,
    limit: int = DEFAULT_EXECUTION_LIMIT,
    revision_limit: int = DEFAULT_REVISION_LIMIT,
    run_local_gates: bool = True,
    execute_self_checks: bool = False,
    start_revision_batch: bool = False,
    confirm_llm: bool = False,
    max_llm_calls: int = 6,
    auto_apply: bool = True,
    rerun_self_check: bool = True,
    retry_batch_id: str | None = None,
    confirm_retry_batch: bool = False,
    schedule_revision_batch: Callable[[str], bool] | None = None,
    retry_failed_batch_runner: Callable[[str], Awaitable[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """按显式开关执行可自动化的修复步骤。"""

    if (execute_self_checks or start_revision_batch) and not confirm_llm:
        raise ValueError("repair execution with LLM steps requires confirm_llm=true")
    if retry_batch_id and not confirm_retry_batch:
        raise ValueError("retry failed generation batch requires confirm_retry_batch=true")

    queue = build_longform_repair_execution_queue(
        novel_id,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
        limit=limit,
        revision_limit=revision_limit,
        retry_batch_id=retry_batch_id,
    )
    results: list[dict[str, Any]] = []

    if run_local_gates:
        results.extend(
            _run_local_gate_steps(
                novel_id,
                target_chapters=target_chapters,
                chapter_length=chapter_length,
                long_serial_mode=long_serial_mode,
            )
        )

    if execute_self_checks:
        results.append(
            await _run_self_check_step(
                novel_id,
                limit=limit,
                max_llm_calls=max_llm_calls,
            )
        )

    if start_revision_batch:
        results.append(
            _prepare_revision_batch_step(
                novel_id,
                revision_limit=revision_limit,
                max_llm_calls=max_llm_calls,
                auto_apply=auto_apply,
                rerun_self_check=rerun_self_check,
                schedule_revision_batch=schedule_revision_batch,
            )
        )

    if retry_batch_id:
        retry_step = _find_step(queue, "retry_failed_generation_batch")
        if retry_step.get("status") != "ready":
            results.append(
                {
                    "type": "retry_failed_generation_batch",
                    "label": "通过 gate 后重试失败批次",
                    "status": "skipped",
                    "llm_calls": False,
                    "content_included": False,
                    "reason": retry_step.get("reason") or "修复 gate 未通过，不能重试失败批次。",
                }
            )
        else:
            results.append(
                await _retry_failed_batch_step(
                    retry_batch_id,
                    retry_failed_batch_runner=retry_failed_batch_runner,
                )
            )

    return {
        "novel_id": novel_id,
        "dry_run": False,
        "llm_calls": bool(execute_self_checks or start_revision_batch),
        "content_included": False,
        "secret_values_exposed": False,
        "queue_summary": queue["summary"],
        "executed_steps": results,
        "summary": {
            "executed_count": len(results),
            "completed_count": sum(1 for result in results if result.get("status") == "completed"),
            "scheduled_count": sum(1 for result in results if result.get("status") == "scheduled"),
            "failed_count": sum(1 for result in results if result.get("status") == "failed"),
            "llm_calls_requested": bool(execute_self_checks or start_revision_batch),
            "retry_batch_requested": bool(retry_batch_id),
        },
        "safeguards": queue["safeguards"],
    }


def _execution_steps_from_plan(
    novel_id: str,
    plan: dict[str, Any],
    self_check_queue: dict[str, Any],
    *,
    revision_limit: int,
    retry_batch_id: str | None,
) -> list[dict[str, Any]]:
    items = _flatten_plan_items(plan)
    self_check_items = [
        item for item in self_check_queue.get("items") or []
        if item.get("status") in {"missing", "invalid"}
    ]
    revision_items = [
        item for item in self_check_queue.get("items") or []
        if item.get("requires_revision")
    ]
    manual_items = [
        item for item in items
        if _requires_manual_repair_before_execution(item)
    ]
    steps: list[dict[str, Any]] = []
    if manual_items:
        steps.append(
            _step(
                "complete_manual_repairs",
                "先完成人工修复项",
                status="blocked",
                item_count=len(manual_items),
                blocker_count=sum(1 for item in manual_items if item.get("severity") == "blocker"),
                requires_llm=any(item.get("requires_llm") for item in manual_items),
                requires_manual_review=True,
                target=f"/api/novels/{novel_id}/longform-repair-plan?long_serial_mode=true",
                reason="仍有标题、正文、结构契约或发布阻断项不能安全自动套用。",
            )
        )
    if self_check_items:
        steps.append(
            _step(
                "execute_self_check_queue",
                "补跑缺失或异常自检",
                status="awaiting_confirmation",
                item_count=len(self_check_items),
                requires_llm=True,
                requires_manual_review=False,
                target=f"/api/chapters/self-check-queue/{novel_id}/execute",
                reason="只处理缺失或异常自检；低分章节进入修订批次。",
                extra={"estimated_llm_calls": len(self_check_items)},
            )
        )
    if revision_items:
        revision_count = min(len(revision_items), revision_limit)
        steps.append(
            _step(
                "prepare_low_score_revision_batch",
                "创建低分章节修订批次",
                status="awaiting_confirmation",
                item_count=revision_count,
                requires_llm=True,
                requires_manual_review=True,
                target=f"/api/chapters/self-check-queue/{novel_id}/revision-batch/start",
                reason="创建持久化修订批次，逐章生成、应用并保留回滚快照。",
                extra={
                    "estimated_llm_calls": revision_count * 2,
                    "rollback_available_after_apply": True,
                },
            )
        )
    steps.extend(_local_gate_steps(plan))
    steps.append(_retry_step(plan, retry_batch_id))
    return steps


def _local_gate_steps(plan: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for action in plan.get("actions") or []:
        action_type = action.get("type") or ""
        if action_type not in LOCAL_GATE_TYPES:
            continue
        result.append(
            _step(
                action_type,
                str(action.get("label") or action_type),
                status="ready",
                item_count=1,
                requires_llm=False,
                requires_manual_review=False,
                target=str(action.get("target") or ""),
                reason="metadata-only 本地 gate，可在修复后重跑。",
            )
        )
    return result


def _retry_step(plan: dict[str, Any], retry_batch_id: str | None) -> dict[str, Any]:
    retry_state = plan.get("retry_after_repair") or {}
    allowed = bool(retry_state.get("allowed"))
    if retry_batch_id and allowed:
        status = "ready"
        reason = "修复 gate 允许后，可重试指定失败批次。"
        target = f"/api/generator/batches/{retry_batch_id}/retry-failed"
    elif retry_batch_id:
        status = "blocked"
        reason = str(retry_state.get("blocked_reason") or "修复 gate 未通过，不能重试失败批次。")
        target = f"/api/generator/batches/{retry_batch_id}/retry-failed"
    else:
        status = "waiting_for_batch"
        reason = "需要传入 retry_batch_id 才能重试具体失败批次。"
        target = str(retry_state.get("batch_retry_target") or "")
    return _step(
        "retry_failed_generation_batch",
        "通过 gate 后重试失败批次",
        status=status,
        item_count=1 if retry_batch_id else 0,
        requires_llm=True,
        requires_manual_review=True,
        target=target,
        reason=reason,
        extra={"retry_allowed_after_repair": allowed},
    )


def _queue_summary(plan: dict[str, Any], steps: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "plan_status": (plan.get("summary") or {}).get("status") or "",
        "total_steps": len(steps),
        "ready_steps": sum(1 for step in steps if step.get("status") == "ready"),
        "blocked_steps": sum(1 for step in steps if step.get("status") == "blocked"),
        "waiting_steps": sum(1 for step in steps if str(step.get("status") or "").startswith("waiting")),
        "llm_required_steps": sum(1 for step in steps if step.get("requires_llm")),
        "manual_required_steps": sum(1 for step in steps if step.get("requires_manual_review")),
        "local_gate_steps": sum(1 for step in steps if step.get("type") in LOCAL_GATE_TYPES),
        "retry_allowed_after_repair": bool((plan.get("retry_after_repair") or {}).get("allowed")),
        "content_included": False,
    }


def _run_local_gate_steps(
    novel_id: str,
    *,
    target_chapters: int | None,
    chapter_length: int | None,
    long_serial_mode: bool,
) -> list[dict[str, Any]]:
    generation = build_generation_readiness(
        novel_id,
        target_chapters=target_chapters,
        chapter_length=chapter_length,
        long_serial_mode=long_serial_mode,
    )
    publish = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(
            min_progress_pct=0.0,
            min_overall_health=0.0,
            require_self_checks=False,
        ),
    )
    return [
        {
            "type": "rerun_generation_readiness",
            "label": "重跑生成准备度",
            "status": "completed",
            "llm_calls": False,
            "content_included": False,
            "result": {
                "local_status": (generation.get("summary") or {}).get("local_status") or "",
                "sections": dict((generation.get("summary") or {}).get("sections") or {}),
            },
        },
        {
            "type": "rerun_publish_readiness",
            "label": "重跑发布就绪检查",
            "status": "completed",
            "llm_calls": False,
            "content_included": False,
            "result": {
                "passed": bool(publish.get("passed")),
                "score": int(publish.get("score") or 0),
                "blockers": int((publish.get("summary") or {}).get("blockers") or 0),
                "warnings": int((publish.get("summary") or {}).get("warnings") or 0),
            },
        },
    ]


async def _run_self_check_step(
    novel_id: str,
    *,
    limit: int,
    max_llm_calls: int,
) -> dict[str, Any]:
    try:
        result = await execute_self_check_queue(
            novel_id,
            action_type="all",
            limit=min(limit, 10),
            confirm_llm=True,
            max_llm_calls=max_llm_calls,
        )
        return {
            "type": "execute_self_check_queue",
            "label": "补跑缺失或异常自检",
            "status": "completed",
            "llm_calls": bool(result.get("llm_calls")),
            "content_included": False,
            "result": {
                "summary": dict(result.get("summary") or {}),
            },
        }
    except Exception as exc:
        return _failed_execution_step("execute_self_check_queue", "补跑缺失或异常自检", exc)


def _prepare_revision_batch_step(
    novel_id: str,
    *,
    revision_limit: int,
    max_llm_calls: int,
    auto_apply: bool,
    rerun_self_check: bool,
    schedule_revision_batch: Callable[[str], bool] | None,
) -> dict[str, Any]:
    try:
        result = prepare_low_score_revision_batch(
            novel_id,
            limit=revision_limit,
            confirm_llm=True,
            max_llm_calls=max_llm_calls,
            auto_apply=auto_apply,
            rerun_self_check=rerun_self_check,
        )
        batch_id = result.get("batch_id") or ""
        scheduled = bool(schedule_revision_batch(batch_id)) if schedule_revision_batch and batch_id else False
        return {
            "type": "prepare_low_score_revision_batch",
            "label": "创建低分章节修订批次",
            "status": "scheduled" if scheduled else "completed",
            "llm_calls": False,
            "llm_calls_scheduled": scheduled,
            "content_included": False,
            "result": {
                "batch_id": batch_id,
                "status": result.get("status") or "",
                "scheduled": scheduled,
                "summary": dict(result.get("summary") or {}),
                "rollback_available_after_apply": True,
            },
        }
    except Exception as exc:
        return _failed_execution_step("prepare_low_score_revision_batch", "创建低分章节修订批次", exc)


async def _retry_failed_batch_step(
    retry_batch_id: str,
    *,
    retry_failed_batch_runner: Callable[[str], Awaitable[dict[str, Any]]] | None,
) -> dict[str, Any]:
    if retry_failed_batch_runner is None:
        return {
            "type": "retry_failed_generation_batch",
            "label": "通过 gate 后重试失败批次",
            "status": "skipped",
            "llm_calls": False,
            "content_included": False,
            "reason": "retry_failed_batch_runner 未配置。",
        }
    try:
        result = await retry_failed_batch_runner(retry_batch_id)
        return {
            "type": "retry_failed_generation_batch",
            "label": "通过 gate 后重试失败批次",
            "status": "completed",
            "llm_calls": True,
            "content_included": False,
            "result": {
                "batch_id": result.get("batch_id") or retry_batch_id,
                "status": result.get("status") or "",
            },
        }
    except Exception as exc:
        return _failed_execution_step("retry_failed_generation_batch", "通过 gate 后重试失败批次", exc)


def _failed_execution_step(action_type: str, label: str, exc: Exception) -> dict[str, Any]:
    return {
        "type": action_type,
        "label": label,
        "status": "failed",
        "llm_calls": False,
        "content_included": False,
        "error": _safe_error(exc),
    }


def _step(
    action_type: str,
    label: str,
    *,
    status: str,
    item_count: int,
    requires_llm: bool,
    requires_manual_review: bool,
    target: str,
    reason: str,
    blocker_count: int = 0,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = {
        "type": action_type,
        "label": label,
        "status": status,
        "item_count": max(0, int(item_count or 0)),
        "blocker_count": max(0, int(blocker_count or 0)),
        "requires_llm": bool(requires_llm),
        "requires_confirmation": bool(requires_llm or action_type == "retry_failed_generation_batch"),
        "requires_manual_review": bool(requires_manual_review),
        "target": target,
        "reason": reason,
        "content_included": False,
    }
    if extra:
        data.update(extra)
    return data


def _flatten_plan_items(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for batch in plan.get("repair_batches") or []
        for item in batch.get("items") or []
    ]


def _find_step(queue: dict[str, Any], step_type: str) -> dict[str, Any]:
    for step in queue.get("steps") or []:
        if step.get("type") == step_type:
            return step
    return {}


def _requires_manual_repair_before_execution(item: dict[str, Any]) -> bool:
    repair_type = str(item.get("repair_type") or "")
    if repair_type in {
        "run_or_rerun_self_check",
        "revise_low_score_chapter",
        "rerun_generation_readiness",
    }:
        return False
    if item.get("source") == "generation_readiness" and repair_type == "continue_generation":
        return False
    return item.get("severity") == "blocker" or repair_type in {
        "repair_title_loop",
        "rewrite_chapter_content",
        "expand_chapter",
        "anti_slop_revision",
        "rule_audit_revision",
        "repair_chapter_contract",
        "fill_missing_chapters",
        "normalize_chapter_numbers",
        "seed_character_records",
        "complete_publish_blocker_repairs",
        "fix_long_chain_regression",
    }


def _safe_error(exc: Exception) -> str:
    message = f"{exc.__class__.__name__}: {str(exc)[:160]}"
    for pattern in SECRET_PATTERNS:
        message = pattern.sub("[redacted-secret]", message)
    lowered = message.lower()
    if "api_key" in lowered or "authorization" in lowered or "bearer" in lowered:
        return f"{exc.__class__.__name__}: details redacted"
    return message


def _bounded(value: int, *, default: int, maximum: int) -> int:
    try:
        number = int(value or default)
    except (TypeError, ValueError):
        number = default
    return max(1, min(number, maximum))
