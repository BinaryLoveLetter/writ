"""生成前准备度聚合。

只返回 metadata，不调用 LLM，不暴露正文、prompt、provider payload 或 API Key。
"""

from __future__ import annotations

from typing import Any

from web.api.services.chapter_self_check_plan import build_self_check_plan
from web.api.services.generation_run_strategy import build_generation_run_strategy
from web.api.services.publish_readiness import (
    ReadinessOptions,
    evaluate_novel_publish_readiness,
)
from web.database import fetch_one


def build_generation_readiness(
    novel_id: str,
    *,
    target_chapters: int | None = None,
    chapter_length: int | None = None,
    long_serial_mode: bool = False,
) -> dict[str, Any]:
    """聚合生成前可本地判断的准备状态。"""

    self_check_plan = build_self_check_plan(novel_id)
    novel = fetch_one(
        "SELECT target_chapters, chapter_length FROM novels WHERE id = ?",
        (novel_id,),
    ) or {}
    publish_result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(
            min_progress_pct=0.0,
            min_overall_health=0.0,
            require_self_checks=False,
        ),
    )

    if any(issue.get("code") == "novel.not_found" for issue in publish_result.get("issues", [])):
        raise LookupError("novel not found")

    self_check = _self_check_summary(self_check_plan)
    stage_health = _stage_health_summary(self_check_plan)
    publish_compliance = _publish_compliance_summary(publish_result)
    run_strategy = build_generation_run_strategy(
        total_chapters=_safe_positive_int(
            target_chapters,
            _safe_positive_int(
                novel.get("target_chapters"),
                publish_compliance.get("target_chapters") or 1,
            ),
        ),
        written_chapters=publish_compliance.get("written_chapters") or 0,
        chapter_length=_safe_positive_int(
            chapter_length,
            _safe_positive_int(novel.get("chapter_length"), 3000),
        ),
        long_serial_mode=long_serial_mode,
    )
    local_status = _local_status(self_check, stage_health, publish_compliance)

    return {
        "novel_id": novel_id,
        "novel_title": self_check_plan.get("novel_title") or publish_result.get("novel_title") or "",
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "summary": {
            "local_status": local_status,
            "provider_status": "not_run",
            "needs_action": local_status != "ready",
            "sections": {
                "provider_preflight": "not_run",
                "self_check": self_check["status"],
                "story_scale_health": stage_health["status"],
                "publish_compliance": publish_compliance["status"],
            },
        },
        "provider_preflight": {
            "status": "not_run",
            "requires_live_api": True,
            "llm_calls": False,
            "content_included": False,
            "action": {
                "type": "run_provider_preflight",
                "label": "执行 Provider/API 预检",
                "target": "/api/config/preflight",
                "requires_llm": True,
            },
        },
        "self_check": self_check,
        "story_scale_health": stage_health,
        "publish_compliance": publish_compliance,
        "run_strategy": run_strategy,
        "actions": _actions(self_check_plan, self_check, stage_health, publish_compliance),
    }


def _safe_positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return int(default)
    return parsed if parsed > 0 else int(default)


def _self_check_summary(plan: dict[str, Any]) -> dict[str, Any]:
    summary = plan.get("summary") or {}
    total = int(summary.get("total_chapters") or 0)
    missing = int(summary.get("missing_count") or 0)
    invalid = int(summary.get("invalid_count") or 0)
    low_score = int(summary.get("low_score_count") or 0)
    if total <= 0:
        status = "pending"
        message = "暂无已写章节，自检覆盖将在生成后统计。"
    elif missing or invalid or low_score:
        status = "action_required"
        message = "存在缺失、异常或低分章节自检。"
    else:
        status = "ready"
        message = "已写章节自检覆盖满足当前门槛。"

    return {
        "status": status,
        "message": message,
        "total_chapters": total,
        "checked_count": int(summary.get("checked_count") or 0),
        "coverage_pct": float(summary.get("coverage_pct") or 0.0),
        "missing_count": missing,
        "invalid_count": invalid,
        "low_score_count": low_score,
        "ok_count": int(summary.get("ok_count") or 0),
        "min_required_score": summary.get("min_required_score"),
        "stage_health_action_count": int(summary.get("stage_health_action_count") or 0),
    }


def _stage_health_summary(plan: dict[str, Any]) -> dict[str, Any]:
    schedule = plan.get("story_scale_health") or {}
    if not schedule.get("enabled", True):
        status = "disabled"
        message = "篇幅分型阶段体检暂不可用。"
    elif schedule.get("due_now"):
        status = "due"
        message = f"当前建议执行{schedule.get('check_type') or '阶段体检'}。"
    else:
        status = "ready"
        next_chapter = schedule.get("next_check_chapter")
        message = f"当前未到强制体检点，下一次建议第{next_chapter}章。" if next_chapter else "当前未到强制体检点。"

    return {
        "status": status,
        "message": message,
        "mode": schedule.get("mode", ""),
        "label": schedule.get("label", ""),
        "current_chapter": schedule.get("current_chapter"),
        "total_chapters": schedule.get("total_chapters"),
        "cadence_label": schedule.get("cadence_label", ""),
        "due_now": bool(schedule.get("due_now")),
        "next_check_chapter": schedule.get("next_check_chapter"),
        "risk_level": schedule.get("risk_level", "low"),
        "check_type": schedule.get("check_type", ""),
        "checklist": list(schedule.get("checklist") or []),
    }


def _publish_compliance_summary(result: dict[str, Any]) -> dict[str, Any]:
    summary = result.get("summary") or {}
    written = int(summary.get("written_chapters") or 0)
    issues = list(result.get("issues") or [])
    if written <= 0:
        status = "pending"
        message = "暂无已写章节，起点发布风险将在章节生成后评估。"
    elif any(issue.get("severity") == "blocker" for issue in issues):
        status = "blocked"
        message = "当前已写章节存在发布前必须处理的阻断项。"
    elif any(issue.get("severity") == "warning" for issue in issues):
        status = "review"
        message = "当前已写章节存在发布前建议复核项。"
    else:
        status = "ready"
        message = "当前已写章节未发现阻断级发布风险。"

    qidian_issues = [issue for issue in issues if "qidian" in str(issue.get("code") or "")]
    top_issues = qidian_issues[:5]
    if len(top_issues) < 5:
        top_issues.extend([issue for issue in issues if issue not in top_issues][: 5 - len(top_issues)])

    return {
        "status": status,
        "message": message,
        "platform": "qidian",
        "score": int(result.get("score") or 0),
        "passed": bool(result.get("passed")),
        "written_chapters": written,
        "target_chapters": int(summary.get("target_chapters") or 0),
        "progress_pct": float(summary.get("progress_pct") or 0.0),
        "blocker_count": sum(1 for issue in issues if issue.get("severity") == "blocker"),
        "warning_count": sum(1 for issue in issues if issue.get("severity") == "warning"),
        "qidian_issue_count": len(qidian_issues),
        "top_issues": [_safe_issue(issue) for issue in top_issues],
    }


def _safe_issue(issue: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": issue.get("code", ""),
        "severity": issue.get("severity", ""),
        "message": issue.get("message", ""),
        "suggestion": issue.get("suggestion", ""),
        "chapter_number": issue.get("chapter_number"),
    }


def _local_status(
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
) -> str:
    if publish_compliance["status"] == "blocked":
        return "blocked"
    if self_check["status"] == "action_required" or stage_health["status"] == "due":
        return "action_required"
    if publish_compliance["status"] == "review":
        return "review"
    return "ready"


def _actions(
    plan: dict[str, Any],
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
) -> list[dict[str, Any]]:
    actions = [
        {
            "type": "run_provider_preflight",
            "label": "执行 Provider/API 预检",
            "target": "/api/config/preflight",
            "requires_llm": True,
            "requires_live_api": True,
        }
    ]
    for action in plan.get("actions") or []:
        if action.get("type") == "self_checks_ready":
            continue
        actions.append({**action, "source": "self_check"})
    if stage_health.get("status") == "due" and not any(
        action.get("type") == "run_story_scale_health_review" for action in actions
    ):
        actions.append(
            {
                "type": "run_story_scale_health_review",
                "label": stage_health.get("check_type") or "执行阶段体检",
                "requires_llm": False,
                "source": "story_scale_health",
            }
        )
    if publish_compliance.get("status") in {"blocked", "review"}:
        actions.append(
            {
                "type": "review_publish_compliance",
                "label": "查看发布合规详情",
                "target": f"/api/novels/{plan.get('novel_id')}/publish-readiness",
                "requires_llm": False,
                "source": "publish_compliance",
            }
        )
    return actions
