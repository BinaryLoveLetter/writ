from __future__ import annotations

import re
from typing import Any

from web.api.services import ai_generation
from web.api.services.artifact_store import find_latest_artifact, get_artifact
from web.api.services.quality_report_store import save_quality_report
from web.database import fetch_one


def _issues_from_check_result(check_result: str) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for line in (check_result or "").splitlines():
        if "FAIL" not in line and "PARTIAL" not in line:
            continue
        verdict = "critical" if "FAIL" in line else "warning"
        description = re.sub(r"\s+(FAIL|PARTIAL)\s*$", "", line).strip()
        issues.append({
            "category": "self_check",
            "severity": verdict,
            "description": description or "自检发现问题",
        })
    return issues


async def run_quality_recheck(
    *,
    novel_id: str,
    chapter_number: int,
    artifact_id: str | None = None,
    confirm_llm: bool = False,
) -> dict[str, Any]:
    if not confirm_llm:
        raise ValueError("质量复检必须显式确认 confirm_llm=true")
    novel = fetch_one(
        "SELECT id, genre, writing_style, ending_style FROM novels WHERE id = ?",
        (novel_id,),
    )
    if not novel:
        raise LookupError("novel not found")
    chapter = fetch_one(
        """SELECT id, title, content
           FROM chapters
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, int(chapter_number)),
    )
    if not chapter:
        raise LookupError("chapter not found")

    if artifact_id:
        artifact = get_artifact(artifact_id)
        if artifact.get("novel_id") != novel_id or int(artifact.get("chapter_number") or 0) != int(chapter_number):
            raise ValueError("quality recheck artifact does not match chapter")
    else:
        artifact = (
            find_latest_artifact(novel_id, chapter_number, "manuscript")
            or find_latest_artifact(novel_id, chapter_number, "reviewed_candidate")
            or find_latest_artifact(novel_id, chapter_number, "candidate")
        )
    content = artifact.get("content") if artifact else chapter.get("content") or ""
    if not content:
        raise ValueError("quality recheck content is empty")

    response = await ai_generation.self_check_chapter(
        ai_generation.SelfCheckRequest(
            content=content,
            chapter_num=int(chapter_number),
            genre=novel.get("genre") or "玄幻",
            writing_style=novel.get("writing_style") or "",
            ending_style=novel.get("ending_style") or "",
            novel_id=novel_id,
            chapter_id=chapter.get("id"),
            auto_save=True,
        )
    )
    payload = response.get("data") or {}
    quality = {
        "overall_score": payload.get("overall_score"),
        "detailed_issues": _issues_from_check_result(payload.get("check_result") or ""),
    }
    report = save_quality_report(
        novel_id=novel_id,
        chapter_id=chapter.get("id"),
        chapter_number=int(chapter_number),
        artifact_id=artifact.get("id") if artifact else None,
        quality=quality,
        chapter_data={},
    )
    issue_dimensions = [
        item["dimension_key"]
        for item in report.get("dimensions", [])
        if item.get("status") == "warning"
    ]
    return {
        "novel_id": novel_id,
        "chapter_id": chapter.get("id"),
        "chapter_number": int(chapter_number),
        "artifact_id": artifact.get("id") if artifact else None,
        "report_id": report.get("report_id"),
        "overall_score": report.get("overall_score"),
        "quality_dimensions": report.get("dimensions"),
        "self_check": {
            "overall_rating": payload.get("overall_rating"),
            "overall_score": payload.get("overall_score"),
            "fail_count": payload.get("fail_count", 0),
            "partial_count": payload.get("partial_count", 0),
            "pass_count": payload.get("pass_count", 0),
            "saved": payload.get("saved", False),
        },
        "revision_target": {
            "chapter_number": int(chapter_number),
            "artifact_id": artifact.get("id") if artifact else None,
            "dimension_keys": issue_dimensions,
        },
        "llm_called": True,
        "content_included": False,
        "raw_result_included": False,
    }
