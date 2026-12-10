"""生成前准备度聚合。

只返回 metadata，不调用 LLM，不暴露正文、prompt、provider payload 或 API Key。
"""

from __future__ import annotations

from typing import Any

from web.api.services.chapter_self_check_plan import build_self_check_plan
from web.api.services.generation_run_strategy import build_generation_run_strategy
from web.api.services.long_chain_regression import run_long_chain_regression_suite
from web.api.services.publish_readiness import (
    ReadinessOptions,
    evaluate_novel_publish_readiness,
)
from web.database import fetch_one


LONGFORM_WORD_TARGET = 10_000_000
MEGA_BATCH_CHAPTER_LIMIT = 30
MEGA_CHECKPOINT_INTERVAL_LIMIT = 5
MEGA_CONSECUTIVE_FAILURE_LIMIT = 1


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
    long_chain_regression = _long_chain_regression_summary(run_long_chain_regression_suite())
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
    longform_production = _longform_production_summary(
        run_strategy=run_strategy,
        self_check=self_check,
        stage_health=stage_health,
        publish_compliance=publish_compliance,
        long_chain_regression=long_chain_regression,
    )
    local_status = _local_status(
        self_check,
        stage_health,
        publish_compliance,
        long_chain_regression,
        longform_production,
    )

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
                "long_chain_regression": long_chain_regression["status"],
                "longform_production": longform_production["status"],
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
        "long_chain_regression": long_chain_regression,
        "longform_production": longform_production,
        "run_strategy": run_strategy,
        "actions": _actions(
            self_check_plan,
            self_check,
            stage_health,
            publish_compliance,
            long_chain_regression,
            longform_production,
        ),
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


def _long_chain_regression_summary(result: dict[str, Any]) -> dict[str, Any]:
    summary = dict(result.get("summary") or {})
    failed_expectation_count = int(summary.get("failed_expectation_count") or 0)
    passed = bool(result.get("passed"))
    status = "ready" if passed else "blocked"
    failed_cases = [
        {
            "case_id": case.get("case_id") or "",
            "observed_codes": list(case.get("observed_codes") or []),
            "missing_expected_codes": list(case.get("missing_expected_codes") or []),
        }
        for case in list(result.get("cases") or [])
        if not case.get("expectation_met")
    ]
    return {
        "status": status,
        "message": "长链路固定样本回归通过。" if passed else "长链路固定样本回归未通过，生成闸门不可用。",
        "passed": passed,
        "llm_calls": False,
        "content_included": False,
        "summary": summary,
        "case_count": int(summary.get("case_count") or 0),
        "failed_expectation_count": failed_expectation_count,
        "blocker_count": int(summary.get("blocker_count") or 0),
        "warning_count": int(summary.get("warning_count") or 0),
        "failed_cases": failed_cases[:5],
    }


def _safe_issue(issue: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": issue.get("code", ""),
        "severity": issue.get("severity", ""),
        "message": issue.get("message", ""),
        "suggestion": issue.get("suggestion", ""),
        "chapter_number": issue.get("chapter_number"),
    }


def _longform_production_summary(
    *,
    run_strategy: dict[str, Any],
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
    long_chain_regression: dict[str, Any],
) -> dict[str, Any]:
    mode = str(run_strategy.get("mode") or "")
    estimated_words = int(run_strategy.get("estimated_total_words") or 0)
    remaining_words = int(run_strategy.get("estimated_remaining_words") or 0)
    target_word_goal_met = estimated_words >= LONGFORM_WORD_TARGET
    issues: list[dict[str, Any]] = []

    if mode != "mega_serial":
        return {
            "status": "not_applicable",
            "message": "当前不是千万字长篇模式，按普通长篇/中短篇生成门槛执行。",
            "mode": mode,
            "label": run_strategy.get("label") or "",
            "target_word_goal": LONGFORM_WORD_TARGET,
            "estimated_total_words": estimated_words,
            "estimated_remaining_words": remaining_words,
            "target_word_goal_met": target_word_goal_met,
            "local_go": True,
            "llm_calls": False,
            "content_included": False,
            "gates": [],
            "quality_loop": _longform_quality_loop(run_strategy),
            "issues": [],
            "blocker_count": 0,
            "warning_count": 0,
        }

    if not target_word_goal_met:
        issues.append(
            _production_issue(
                "longform.target_word_goal_below_10m",
                "warning",
                f"当前目标约 {estimated_words} 字，未达到千万字长文验收目标。",
                "若目标确实是千万字，请提高 target_chapters 或 chapter_length；否则按普通长篇验收。",
            )
        )

    if long_chain_regression.get("status") == "blocked":
        issues.append(
            _production_issue(
                "longform.long_chain_regression_blocked",
                "blocker",
                "长链路固定样本回归未通过，千万字生产闸门不可用。",
                "先修复长链回归，确保标题循环、正文复读和低推进样本能被拦截。",
            )
        )

    if publish_compliance.get("status") == "blocked":
        issues.append(
            _production_issue(
                "longform.publish_compliance_blocked",
                "blocker",
                "当前已写章节存在发布或结构阻断项。",
                "先处理发布就绪里的 blocker，再继续扩大自动生成批次。",
            )
        )
    elif publish_compliance.get("status") == "review":
        issues.append(
            _production_issue(
                "longform.publish_compliance_review",
                "warning",
                "当前已写章节存在发布前建议复核项。",
                "扩大批次前先抽样确认警告项不会扩散成系统性问题。",
            )
        )

    if self_check.get("status") == "action_required":
        issues.append(
            _production_issue(
                "longform.self_check_action_required",
                "warning",
                "已写章节存在缺失、异常或低分自检。",
                "补齐自检和低分修复后再进入稳定批次。",
            )
        )

    if stage_health.get("status") == "due":
        issues.append(
            _production_issue(
                "longform.stage_health_due",
                "warning",
                "当前已到阶段体检点。",
                "先复核人物状态、伏笔债务、主线漂移和失败恢复记录。",
            )
        )

    batch_chapters = int(run_strategy.get("batch_chapters") or 0)
    checkpoint_interval = int(run_strategy.get("checkpoint_interval_chapters") or 0)
    max_consecutive_failures = int(run_strategy.get("max_consecutive_failures") or 0)
    safeguards = run_strategy.get("safeguards") or {}
    if batch_chapters > MEGA_BATCH_CHAPTER_LIMIT:
        issues.append(
            _production_issue(
                "longform.batch_too_large",
                "blocker",
                f"千万字模式单批 {batch_chapters} 章，超过安全上限 {MEGA_BATCH_CHAPTER_LIMIT} 章。",
                "降低单批章节数，避免一次失败污染过大范围。",
            )
        )
    if checkpoint_interval > MEGA_CHECKPOINT_INTERVAL_LIMIT:
        issues.append(
            _production_issue(
                "longform.checkpoint_interval_too_large",
                "blocker",
                f"千万字模式断点间隔 {checkpoint_interval} 章，超过安全上限 {MEGA_CHECKPOINT_INTERVAL_LIMIT} 章。",
                "缩短断点间隔，保证失败后能小范围恢复。",
            )
        )
    if max_consecutive_failures > MEGA_CONSECUTIVE_FAILURE_LIMIT:
        issues.append(
            _production_issue(
                "longform.consecutive_failure_limit_too_loose",
                "blocker",
                f"连续失败阈值为 {max_consecutive_failures}，超过千万字模式上限。",
                "千万字流水线应连续失败 1 次即停，先诊断再继续。",
            )
        )
    for key in ("requires_provider_preflight", "requires_readiness_gate", "requires_checkpointing"):
        if not safeguards.get(key):
            issues.append(
                _production_issue(
                    f"longform.safeguard_missing.{key}",
                    "blocker",
                    f"缺少安全约束：{key}。",
                    "补齐生成策略安全约束后再进入千万字自动化生产。",
                )
            )

    blocker_count = sum(1 for issue in issues if issue["severity"] == "blocker")
    warning_count = sum(1 for issue in issues if issue["severity"] == "warning")
    if blocker_count:
        status = "blocked"
        message = "千万字生产验收未通过，存在必须修复的阻断项。"
    elif not target_word_goal_met or self_check.get("status") == "action_required" or stage_health.get("status") == "due":
        status = "action_required"
        message = "千万字生产验收需要先处理配置或阶段动作。"
    elif warning_count:
        status = "review"
        message = "千万字生产验收可进入小批量，但扩大前需要复核警告项。"
    else:
        status = "ready_to_smoke"
        message = "千万字生产本地验收通过，可先执行烟测/首轮试跑。"

    return {
        "status": status,
        "message": message,
        "mode": mode,
        "label": run_strategy.get("label") or "",
        "target_word_goal": LONGFORM_WORD_TARGET,
        "estimated_total_words": estimated_words,
        "estimated_remaining_words": remaining_words,
        "target_word_goal_met": target_word_goal_met,
        "local_go": status in {"ready_to_smoke", "review"},
        "llm_calls": False,
        "content_included": False,
        "gates": _longform_gates(
            run_strategy,
            self_check,
            stage_health,
            publish_compliance,
            long_chain_regression,
            target_word_goal_met=target_word_goal_met,
        ),
        "quality_loop": _longform_quality_loop(run_strategy),
        "issues": issues[:12],
        "blocker_count": blocker_count,
        "warning_count": warning_count,
    }


def _production_issue(
    code: str,
    severity: str,
    message: str,
    suggestion: str,
) -> dict[str, Any]:
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "suggestion": suggestion,
    }


def _longform_gates(
    run_strategy: dict[str, Any],
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
    long_chain_regression: dict[str, Any],
    *,
    target_word_goal_met: bool,
) -> list[dict[str, Any]]:
    return [
        {
            "name": "target_scale",
            "label": "千万字规模",
            "status": "ready" if target_word_goal_met else "action_required",
            "current": int(run_strategy.get("estimated_total_words") or 0),
            "required": LONGFORM_WORD_TARGET,
        },
        {
            "name": "long_chain_regression",
            "label": "长链回归",
            "status": long_chain_regression.get("status") or "unknown",
        },
        {
            "name": "safe_batching",
            "label": "安全批次",
            "status": "ready"
            if int(run_strategy.get("batch_chapters") or 0) <= MEGA_BATCH_CHAPTER_LIMIT
            and int(run_strategy.get("checkpoint_interval_chapters") or 0) <= MEGA_CHECKPOINT_INTERVAL_LIMIT
            and int(run_strategy.get("max_consecutive_failures") or 0) <= MEGA_CONSECUTIVE_FAILURE_LIMIT
            else "blocked",
            "batch_chapters": run_strategy.get("batch_chapters"),
            "checkpoint_interval_chapters": run_strategy.get("checkpoint_interval_chapters"),
            "max_consecutive_failures": run_strategy.get("max_consecutive_failures"),
        },
        {
            "name": "self_check",
            "label": "章节自检覆盖",
            "status": self_check.get("status") or "unknown",
        },
        {
            "name": "stage_health",
            "label": "阶段体检",
            "status": stage_health.get("status") or "unknown",
        },
        {
            "name": "publish_compliance",
            "label": "发布与结构风险",
            "status": publish_compliance.get("status") or "unknown",
        },
    ]


def _longform_quality_loop(run_strategy: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "name": "provider_preflight",
            "label": "Provider/API 预检",
            "required": True,
            "llm_calls": True,
        },
        {
            "name": "smoke",
            "label": "烟测",
            "chapters": int(run_strategy.get("smoke_chapters") or 0),
            "required": True,
            "llm_calls": True,
        },
        {
            "name": "trial",
            "label": "首轮试跑",
            "chapters": int(run_strategy.get("first_run_chapters") or 0),
            "required": True,
            "llm_calls": True,
        },
        {
            "name": "stable_batch",
            "label": "稳定批次",
            "chapters": int(run_strategy.get("batch_chapters") or 0),
            "checkpoint_interval_chapters": int(run_strategy.get("checkpoint_interval_chapters") or 0),
            "required": True,
            "llm_calls": True,
        },
        {
            "name": "stage_gate",
            "label": "阶段闸门",
            "chapters": int(run_strategy.get("manual_review_every_chapters") or 0),
            "required": True,
            "llm_calls": False,
        },
        {
            "name": "recovery_drill",
            "label": "恢复演练",
            "chapters": int(run_strategy.get("manual_review_every_chapters") or 0),
            "required": run_strategy.get("mode") == "mega_serial",
            "llm_calls": False,
        },
    ]


def _local_status(
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
    long_chain_regression: dict[str, Any],
    longform_production: dict[str, Any],
) -> str:
    if long_chain_regression["status"] == "blocked":
        return "blocked"
    if publish_compliance["status"] == "blocked":
        return "blocked"
    if longform_production.get("status") == "blocked":
        return "blocked"
    if longform_production.get("status") == "action_required":
        return "action_required"
    if self_check["status"] == "action_required" or stage_health["status"] == "due":
        return "action_required"
    if publish_compliance["status"] == "review" or longform_production.get("status") == "review":
        return "review"
    return "ready"


def _actions(
    plan: dict[str, Any],
    self_check: dict[str, Any],
    stage_health: dict[str, Any],
    publish_compliance: dict[str, Any],
    long_chain_regression: dict[str, Any],
    longform_production: dict[str, Any],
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
        actions.append(
            {
                "type": "build_longform_repair_plan",
                "label": "生成修复计划",
                "target": f"/api/novels/{plan.get('novel_id')}/longform-repair-plan?long_serial_mode=true",
                "requires_llm": False,
                "source": "publish_compliance",
            }
        )
    if long_chain_regression.get("status") == "blocked":
        actions.append(
            {
                "type": "run_long_chain_regression",
                "label": "运行长链路固定样本回归",
                "target": "/api/novels/diagnostics/long-chain-regression",
                "requires_llm": False,
                "source": "long_chain_regression",
            }
        )
    if longform_production.get("status") in {"blocked", "action_required", "review"}:
        actions.append(
            {
                "type": "review_longform_production_gate",
                "label": "查看千万字生产验收",
                "target": f"/api/novels/{plan.get('novel_id')}/generation-readiness?long_serial_mode=true",
                "requires_llm": False,
                "source": "longform_production",
            }
        )
        if not any(action.get("type") == "build_longform_repair_plan" for action in actions):
            actions.append(
                {
                    "type": "build_longform_repair_plan",
                    "label": "生成修复计划",
                    "target": f"/api/novels/{plan.get('novel_id')}/longform-repair-plan?long_serial_mode=true",
                    "requires_llm": False,
                    "source": "longform_production",
                }
            )
    if any(
        issue.get("code") == "longform.target_word_goal_below_10m"
        for issue in longform_production.get("issues") or []
    ):
        actions.append(
            {
                "type": "adjust_mega_serial_target",
                "label": "调整为千万字目标",
                "requires_llm": False,
                "source": "longform_production",
                "suggested_min_total_words": LONGFORM_WORD_TARGET,
            }
        )
    return actions
