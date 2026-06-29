"""Metadata-only chapter self-check remediation plan."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

from llm_client import LLMClient
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one, get_connection


from ._constants import *
from ._utils import _score_from_result, _min_required_score
from ._reporter import get_latest_low_score_revision_batch

def build_self_check_plan(novel_id: str) -> dict[str, Any]:
    """Return a safe plan for missing or weak chapter self-check records."""

    novel = fetch_one(
        "SELECT id, title, quality_threshold, target_chapters FROM novels WHERE id = ?",
        (novel_id,),
    )
    if not novel:
        raise LookupError("novel not found")

    chapters = fetch_all(
        """SELECT id, chapter_number, title, word_count
           FROM chapters
           WHERE novel_id = ?
           ORDER BY chapter_number""",
        (novel_id,),
    )
    checks = fetch_all(
        """SELECT chapter_number, check_result, overall_rating, checked_at
           FROM chapter_self_checks
           WHERE novel_id = ?
           ORDER BY chapter_number, checked_at DESC""",
        (novel_id,),
    )
    checks_by_chapter = _latest_checks_by_chapter(checks)
    threshold_name = novel.get("quality_threshold") or "标准模式"
    preset = QUALITY_THRESHOLD_PRESETS.get(threshold_name, QUALITY_THRESHOLD_PRESETS["标准模式"])
    min_score = float(preset["min_overall_score"])

    items = []
    for chapter in chapters:
        chapter_number = int(chapter.get("chapter_number") or 0)
        check = checks_by_chapter.get(chapter_number)
        item = _chapter_plan_item(novel_id, chapter, check, min_score)
        items.append(item)

    status_counts = {
        "ok": sum(1 for item in items if item["status"] == "ok"),
        "missing": sum(1 for item in items if item["status"] == "missing"),
        "invalid": sum(1 for item in items if item["status"] == "invalid"),
        "low_score": sum(1 for item in items if item["status"] == "low_score"),
    }
    story_scale_health = _story_scale_health_plan(novel_id, novel, chapters)
    stage_health_actions = story_scale_health["actions"]
    checked_count = len(items) - status_counts["missing"]
    total = len(items)
    coverage_pct = round(checked_count / max(total, 1) * 100, 1) if total else 0.0
    return {
        "novel_id": novel_id,
        "novel_title": novel.get("title") or "",
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "total_chapters": total,
            "checked_count": checked_count,
            "coverage_pct": coverage_pct,
            "missing_count": status_counts["missing"],
            "invalid_count": status_counts["invalid"],
            "low_score_count": status_counts["low_score"],
            "ok_count": status_counts["ok"],
            "min_required_score": min_score,
            "stage_health_action_count": len(stage_health_actions),
            "needs_action": any(item["status"] != "ok" for item in items) or bool(stage_health_actions),
        },
        "chapters": items,
        "actions": _summary_actions(status_counts, stage_health_actions),
        "story_scale_health": story_scale_health["schedule"],
        "stage_health_actions": stage_health_actions,
        "latest_revision_batch": get_latest_low_score_revision_batch(novel_id),
    }

def build_self_check_queue(novel_id: str, action_type: str = "all", limit: int = 20) -> dict[str, Any]:
    """Return a dry-run execution queue for chapter self-check follow-up actions."""

    stage_health_action_type = "run_story_scale_health_review"
    is_stage_health_only = action_type == stage_health_action_type
    action_type = action_type if action_type in ACTION_STATUS_MAP or is_stage_health_only else "all"
    limit = max(1, min(int(limit or 20), 50))
    plan = build_self_check_plan(novel_id)
    target_statuses = set() if is_stage_health_only else ACTION_STATUS_MAP[action_type]
    items = [
        _queue_item(item)
        for item in plan["chapters"]
        if item.get("status") in target_statuses
    ][:limit]
    stage_health_actions = list(plan.get("stage_health_actions") or [])
    estimated_llm_calls = sum(1 for item in items if item["llm_required_for_next_step"])
    revision_count = sum(1 for item in items if item["requires_revision"])
    estimated_revision_llm_calls = revision_count * 2
    first = items[0] if items else None
    return {
        "novel_id": novel_id,
        "action_type": action_type,
        "llm_calls": False,
        "content_included": False,
        "dry_run": True,
        "summary": {
            "total_items": len(items),
            "estimated_llm_calls": estimated_llm_calls,
            "estimated_revision_llm_calls": estimated_revision_llm_calls,
            "estimated_total_llm_calls": estimated_llm_calls + estimated_revision_llm_calls,
            "revision_count": revision_count,
            "stage_health_action_count": len(stage_health_actions),
            "requires_user_confirmation": bool(estimated_llm_calls or estimated_revision_llm_calls),
            "first_chapter_number": first.get("chapter_number") if first else None,
            "first_status": first.get("status") if first else "",
        },
        "items": items,
        "stage_health_actions": stage_health_actions,
        "safeguards": {
            "no_llm_calls": True,
            "no_content_returned": True,
            "requires_explicit_execution": True,
        },
    }

def _latest_checks_by_chapter(checks: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    latest: dict[int, dict[str, Any]] = {}
    for check in checks:
        number = int(check.get("chapter_number") or 0)
        if number <= 0 or number in latest:
            continue
        latest[number] = check
    return latest

def _chapter_plan_item(
    novel_id: str,
    chapter: dict[str, Any],
    check: dict[str, Any] | None,
    min_score: float,
) -> dict[str, Any]:
    chapter_number = int(chapter.get("chapter_number") or 0)
    base = {
        "chapter_id": chapter.get("id") or "",
        "chapter_number": chapter_number,
        "title": chapter.get("title") or f"第{chapter_number}章",
        "word_count": int(chapter.get("word_count") or 0),
        "checked_at": check.get("checked_at") if check else None,
        "overall_rating": check.get("overall_rating") if check else "",
        "overall_score": None,
        "status": "missing",
        "reason": "self_check_missing",
        "action": {
            "type": "run_self_check",
            "label": "运行章节自检",
            "target": f"/api/ai/self-check",
            "chapter_number": chapter_number,
            "requires_llm": True,
        },
    }
    if not check:
        return base

    raw_result = check.get("check_result") or ""
    parsed: dict[str, Any] = {}
    if raw_result:
        try:
            loaded = json.loads(raw_result)
            parsed = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            base.update(
                {
                    "status": "invalid",
                    "reason": "self_check_invalid_json",
                    "action": {
                        **base["action"],
                        "label": "重新运行章节自检",
                    },
                }
            )
            return base

    score = _score_from_result(parsed, check.get("overall_rating"))
    base["overall_score"] = score
    if score is not None and score < min_score:
        base.update(
            {
                "status": "low_score",
                "reason": "self_check_low_score",
                "action": {
                    "type": "revise_and_rerun_self_check",
                    "label": "修订后重跑自检",
                    "target": f"/editor?novel_id={novel_id}&chapter_id={chapter.get('id')}",
                    "chapter_number": chapter_number,
                    "requires_llm": True,
                },
            }
        )
        return base

    base.update(
        {
            "status": "ok",
            "reason": "self_check_ok",
            "action": {
                "type": "review_self_check",
                "label": "查看自检结果",
                "target": f"/api/chapters/self-check/{novel_id}/{chapter_number}",
                "chapter_number": chapter_number,
                "requires_llm": False,
            },
        }
    )
    return base

def _queue_item(item: dict[str, Any]) -> dict[str, Any]:
    status = item.get("status") or ""
    action = item.get("action") or {}
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status": status,
        "overall_score": item.get("overall_score"),
        "checked_at": item.get("checked_at"),
        "next_action": action.get("type") or "",
        "next_step_label": action.get("label") or "",
        "target": action.get("target") or "",
        "llm_required_for_next_step": status in {"missing", "invalid"},
        "requires_revision": status == "low_score",
    }

def _validate_revision_batch_request(
    novel_id: str,
    *,
    limit: int,
    confirm_llm: bool,
    max_llm_calls: int,
    auto_apply: bool,
    rerun_self_check: bool,
) -> tuple[list[dict[str, Any]], int, int, int]:
    if not confirm_llm:
        raise ValueError("revision batch execution requires confirm_llm=true")
    if not auto_apply:
        raise ValueError("revision batch currently requires auto_apply=true")

    limit = max(1, min(int(limit or DEFAULT_REVISION_BATCH_LIMIT), MAX_REVISION_BATCH_LIMIT))
    max_llm_calls = max(1, min(int(max_llm_calls or limit * 2), MAX_REVISION_BATCH_LIMIT * 2))
    queue = build_self_check_queue(novel_id, action_type="revise_low_score_chapters", limit=limit)
    items = [item for item in queue["items"] if item.get("requires_revision")][:limit]
    if not items:
        raise ValueError("no low-score self-check chapter found")

    estimated_llm_calls = len(items) * (2 if rerun_self_check else 1)
    if estimated_llm_calls > max_llm_calls:
        raise ValueError("revision batch exceeds max_llm_calls guard")

    if not fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        raise LookupError("novel not found")

    return items, estimated_llm_calls, limit, max_llm_calls

def _story_scale_health_plan(
    novel_id: str,
    novel: dict[str, Any],
    chapters: list[dict[str, Any]],
) -> dict[str, Any]:
    chapter_numbers = [int(ch.get("chapter_number") or 0) for ch in chapters]
    current_chapter = max(chapter_numbers) if chapter_numbers else 1
    target_chapters = int(novel.get("target_chapters") or 0) or max(current_chapter, 1)
    try:
        from web.api.services.story_scale_health_schedule import build_story_scale_health_schedule
        schedule = build_story_scale_health_schedule(
            current_chapter=current_chapter,
            total_chapters=target_chapters,
        )
    except Exception:
        schedule = {
            "enabled": False,
            "mode": "",
            "label": "",
            "current_chapter": current_chapter,
            "total_chapters": target_chapters,
            "due_now": False,
            "next_check_chapter": target_chapters,
            "risk_level": "low",
            "check_type": "不可用",
            "checklist": [],
        }

    actions: list[dict[str, Any]] = []
    if schedule.get("due_now"):
        actions.append({
            "type": "run_story_scale_health_review",
            "label": f"执行{schedule.get('check_type') or '阶段体检'}",
            "count": 1,
            "requires_llm": False,
            "target": f"/api/chapters/self-check-plan/{novel_id}",
            "chapter_number": schedule.get("current_chapter"),
            "mode": schedule.get("mode", ""),
            "story_scale_label": schedule.get("label", ""),
            "risk_level": schedule.get("risk_level", "low"),
            "next_check_chapter": schedule.get("next_check_chapter"),
            "checklist": list(schedule.get("checklist") or []),
        })
    return {"schedule": schedule, "actions": actions}


def _summary_actions(
    status_counts: dict[str, int],
    stage_health_actions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    if status_counts["missing"]:
        actions.append(
            {
                "type": "run_missing_self_checks",
                "label": "补齐缺失自检",
                "count": status_counts["missing"],
                "requires_llm": True,
            }
        )
    if status_counts["invalid"]:
        actions.append(
            {
                "type": "rerun_invalid_self_checks",
                "label": "重跑异常自检",
                "count": status_counts["invalid"],
                "requires_llm": True,
            }
        )
    if status_counts["low_score"]:
        actions.append(
            {
                "type": "revise_low_score_chapters",
                "label": "修订低分章节",
                "count": status_counts["low_score"],
                "requires_llm": False,
            }
        )
    actions.extend(stage_health_actions or [])
    if not actions:
        actions.append(
            {
                "type": "self_checks_ready",
                "label": "自检覆盖已满足",
                "count": status_counts["ok"],
                "requires_llm": False,
            }
        )
    return actions
