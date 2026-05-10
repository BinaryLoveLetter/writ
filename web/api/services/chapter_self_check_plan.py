"""Metadata-only chapter self-check remediation plan."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from llm_client import LLMClient
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one

ACTION_STATUS_MAP = {
    "run_missing_self_checks": {"missing"},
    "rerun_invalid_self_checks": {"invalid"},
    "revise_low_score_chapters": {"low_score"},
    "all": {"missing", "invalid", "low_score"},
}

EXECUTABLE_QUEUE_STATUSES = {"missing", "invalid"}
MAX_EXECUTION_LIMIT = 10
REVISION_DRAFT_MAX_CHARS = 24000


async def _llm_generate(llm_client: Any, **kwargs: Any) -> str:
    if hasattr(llm_client, "async_generate_text"):
        return await llm_client.async_generate_text(**kwargs)
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: llm_client.generate_text(**kwargs))


def build_self_check_plan(novel_id: str) -> dict[str, Any]:
    """Return a safe plan for missing or weak chapter self-check records."""

    novel = fetch_one("SELECT id, title, quality_threshold FROM novels WHERE id = ?", (novel_id,))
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
            "needs_action": any(item["status"] != "ok" for item in items),
        },
        "chapters": items,
        "actions": _summary_actions(status_counts),
    }


def build_self_check_queue(novel_id: str, action_type: str = "all", limit: int = 20) -> dict[str, Any]:
    """Return a dry-run execution queue for chapter self-check follow-up actions."""

    action_type = action_type if action_type in ACTION_STATUS_MAP else "all"
    limit = max(1, min(int(limit or 20), 50))
    plan = build_self_check_plan(novel_id)
    target_statuses = ACTION_STATUS_MAP[action_type]
    items = [
        _queue_item(item)
        for item in plan["chapters"]
        if item.get("status") in target_statuses
    ][:limit]
    estimated_llm_calls = sum(1 for item in items if item["llm_required_for_next_step"])
    revision_count = sum(1 for item in items if item["requires_revision"])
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
            "revision_count": revision_count,
            "requires_user_confirmation": bool(estimated_llm_calls),
            "first_chapter_number": first.get("chapter_number") if first else None,
            "first_status": first.get("status") if first else "",
        },
        "items": items,
        "safeguards": {
            "no_llm_calls": True,
            "no_content_returned": True,
            "requires_explicit_execution": True,
        },
    }


async def execute_self_check_queue(
    novel_id: str,
    action_type: str = "all",
    limit: int = 5,
    *,
    confirm_llm: bool = False,
    max_llm_calls: int = 5,
) -> dict[str, Any]:
    """Execute a bounded self-check queue and return metadata-only results."""

    action_type = action_type if action_type in ACTION_STATUS_MAP else "all"
    limit = max(1, min(int(limit or 5), MAX_EXECUTION_LIMIT))
    max_llm_calls = max(1, min(int(max_llm_calls or 5), MAX_EXECUTION_LIMIT))
    queue = build_self_check_queue(novel_id, action_type=action_type, limit=limit)
    executable_items = [
        item for item in queue["items"]
        if item.get("status") in EXECUTABLE_QUEUE_STATUSES
    ]

    if executable_items and not confirm_llm:
        raise ValueError("self-check batch execution requires confirm_llm=true")
    if len(executable_items) > max_llm_calls:
        raise ValueError("self-check batch exceeds max_llm_calls guard")

    novel = fetch_one("SELECT id, genre FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    results: list[dict[str, Any]] = []
    for item in queue["items"]:
        if item.get("status") not in EXECUTABLE_QUEUE_STATUSES:
            results.append(_skipped_queue_result(item, "requires_revision"))
            continue
        try:
            results.append(await _execute_queue_item(novel, item))
        except Exception as exc:  # keep batch progress even if one chapter fails
            results.append(_failed_queue_result(item, str(exc)[:160]))

    completed_count = sum(1 for item in results if item["execution_status"] == "completed")
    failed_count = sum(1 for item in results if item["execution_status"] == "failed")
    skipped_count = sum(1 for item in results if item["execution_status"] == "skipped")
    llm_calls_performed = sum(1 for item in results if item.get("llm_call_performed"))

    return {
        "novel_id": novel_id,
        "action_type": action_type,
        "llm_calls": llm_calls_performed > 0,
        "content_included": False,
        "dry_run": False,
        "summary": {
            "total_items": len(results),
            "executable_items": len(executable_items),
            "completed_count": completed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "llm_calls_performed": llm_calls_performed,
            "max_llm_calls": max_llm_calls,
            "content_returned": False,
        },
        "results": results,
        "safeguards": {
            "content_returned": False,
            "check_result_returned": False,
            "max_execution_limit": MAX_EXECUTION_LIMIT,
            "low_score_requires_revision": True,
        },
    }


async def create_low_score_revision_draft(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    confirm_llm: bool = False,
) -> dict[str, Any]:
    """Generate a revision draft for one low-score chapter without saving it."""

    if not confirm_llm:
        raise ValueError("revision draft generation requires confirm_llm=true")

    queue = build_self_check_queue(novel_id, action_type="revise_low_score_chapters", limit=50)
    candidates = [item for item in queue["items"] if item.get("requires_revision")]
    if chapter_number is not None:
        candidates = [
            item for item in candidates
            if int(item.get("chapter_number") or 0) == int(chapter_number)
        ]
    if not candidates:
        raise ValueError("no low-score self-check chapter found")

    item = candidates[0]
    novel = fetch_one("SELECT id, title, genre FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")
    chapter = fetch_one(
        """SELECT id, chapter_number, title, content, word_count
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, item.get("chapter_number")),
    )
    if not chapter:
        raise LookupError("chapter not found")
    content = chapter.get("content") or ""
    if not content.strip():
        raise ValueError("chapter content is empty")

    check = fetch_one(
        """SELECT check_result, overall_rating, checked_at
           FROM chapter_self_checks
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY checked_at DESC
           LIMIT 1""",
        (novel_id, item.get("chapter_number")),
    )
    prompt = _revision_draft_prompt(novel, chapter, check)
    draft_content = await _llm_generate(
        LLMClient(),
        prompt=prompt,
        system_prompt=(
            "You are a professional Chinese web-novel editor. "
            "Return only the revised full chapter text, with no analysis or markdown."
        ),
        max_tokens=8000,
        temperature=0.55,
    )
    draft_content = (draft_content or "").strip()
    if not draft_content:
        raise ValueError("revision draft is empty")

    return {
        "novel_id": novel_id,
        "chapter_id": chapter.get("id") or "",
        "chapter_number": int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
        "title": chapter.get("title") or item.get("title") or "",
        "status_before": item.get("status") or "low_score",
        "overall_score_before": item.get("overall_score"),
        "overall_rating_before": check.get("overall_rating") if check else "",
        "llm_calls": True,
        "saved": False,
        "draft_only": True,
        "original_content_included": False,
        "check_result_included": False,
        "draft_content_included": True,
        "original_word_count": int(chapter.get("word_count") or len(content)),
        "draft_word_count": len(draft_content),
        "draft_content": draft_content,
        "safeguards": {
            "does_not_overwrite_chapter": True,
            "requires_manual_apply": True,
            "rerun_self_check_after_apply": True,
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


async def _execute_queue_item(novel: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    from web.database import async_fetch_one
    from web.api.services import ai_generation

    novel_id = novel.get("id") or ""
    chapter = await async_fetch_one(
        """SELECT id, chapter_number, title, content
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, item.get("chapter_number")),
    )
    if not chapter:
        raise LookupError("chapter not found")
    content = chapter.get("content") or ""
    if not content.strip():
        raise ValueError("chapter content is empty")

    response = await ai_generation.self_check_chapter(
        ai_generation.SelfCheckRequest(
            content=content,
            chapter_num=int(chapter.get("chapter_number") or item.get("chapter_number") or 0),
            genre=novel.get("genre") or "",
            novel_id=novel_id,
            chapter_id=chapter.get("id"),
            auto_save=True,
        )
    )
    data = response.get("data") or {}
    return {
        "chapter_id": chapter.get("id") or item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or chapter.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "completed",
        "saved": bool(data.get("saved")),
        "overall_rating": data.get("overall_rating") or "",
        "overall_score": data.get("overall_score"),
        "llm_call_performed": True,
        "content_included": False,
        "check_result_included": False,
    }


def _skipped_queue_result(item: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "skipped",
        "reason": reason,
        "saved": False,
        "llm_call_performed": False,
        "content_included": False,
        "check_result_included": False,
    }


def _failed_queue_result(item: dict[str, Any], error: str) -> dict[str, Any]:
    return {
        "chapter_id": item.get("chapter_id") or "",
        "chapter_number": item.get("chapter_number"),
        "title": item.get("title") or "",
        "status_before": item.get("status") or "",
        "execution_status": "failed",
        "error": error,
        "saved": False,
        "llm_call_performed": False,
        "content_included": False,
        "check_result_included": False,
    }


def _revision_draft_prompt(
    novel: dict[str, Any],
    chapter: dict[str, Any],
    check: dict[str, Any] | None,
) -> str:
    check_payload = _safe_check_summary(check)
    content = (chapter.get("content") or "")[:REVISION_DRAFT_MAX_CHARS]
    return f"""Revise the following Chinese web-novel chapter so it can pass the saved self-check.

Rules:
- Keep the same chapter events, continuity, character intent, and ending beat.
- Improve weak motivation, scene clarity, conflict pressure, sensory specificity, and dialogue utility.
- Remove generic AI-like filler and vague abstract phrasing.
- Do not add analysis, headings, markdown fences, or explanations.
- Return only the revised full chapter text.

Novel title: {novel.get("title") or ""}
Genre: {novel.get("genre") or ""}
Chapter number: {chapter.get("chapter_number") or ""}
Chapter title: {chapter.get("title") or ""}
Previous self-check metadata: {json.dumps(check_payload, ensure_ascii=False)}

Current chapter:
{content}
"""


def _safe_check_summary(check: dict[str, Any] | None) -> dict[str, Any]:
    if not check:
        return {}
    raw = check.get("check_result") or ""
    parsed: dict[str, Any] = {}
    if raw:
        try:
            loaded = json.loads(raw)
            parsed = loaded if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            parsed = {"parse_error": True}
    return {
        "overall_rating": check.get("overall_rating") or parsed.get("overall_rating") or "",
        "overall_score": parsed.get("overall_score"),
        "fail_count": parsed.get("fail_count"),
        "partial_count": parsed.get("partial_count"),
        "checked_at": check.get("checked_at") or parsed.get("checked_at") or "",
    }


def _score_from_result(parsed: dict[str, Any], rating: Any) -> float | None:
    score = parsed.get("overall_score")
    if score is not None:
        try:
            return float(score)
        except (TypeError, ValueError):
            return None
    if rating in {"PASS", "excellent", "good"}:
        return 85.0
    if rating in {"PARTIAL", "qualified", "fair"}:
        return 70.0
    if rating in {"FAIL", "needs_edit", "bad"}:
        return 50.0
    return None


def _summary_actions(status_counts: dict[str, int]) -> list[dict[str, Any]]:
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
