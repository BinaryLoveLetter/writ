"""Publish-readiness calibration records.

Records store review metadata and readiness snapshots only. They intentionally
avoid manuscript/chapter text so reports are safe to share in project logs.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from web.database import execute_query, fetch_all, fetch_one


ALLOWED_VERDICTS = {"pass", "needs_edit", "reject"}


def build_manual_review_plan(novel_id: str, readiness: dict[str, Any]) -> dict[str, Any]:
    """Build a metadata-only manual sampling plan for publish review."""
    novel = fetch_one("SELECT id, title FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    chapters = fetch_all(
        "SELECT chapter_number, title, word_count FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    issues = readiness.get("issues") or []
    summary = readiness.get("summary") or {}
    sampled = _select_review_chapters(chapters, issues)
    recommended_tags = _recommended_tags(issues)
    recommended_verdict = _recommended_verdict(readiness)
    blockers = int(summary.get("blockers") or 0)
    warnings = int(summary.get("warnings") or 0)
    return {
        "novel_id": novel_id,
        "novel_title": novel.get("title") or "",
        "llm_calls": False,
        "content_included": False,
        "recommended_verdict": recommended_verdict,
        "recommended_tags": recommended_tags,
        "sample_chapters": sampled,
        "checklist": [
            "抽看建议章节的开头、中段和结尾钩子，只记录结论，不复制正文。",
            "确认主角目标、冲突压力、章节承诺和下一章悬念是否连续。",
            "若发布门槛已通过但仍有 warning，至少保存一次人工校准记录。",
        ],
        "summary": {
            "readiness_passed": bool(readiness.get("passed")),
            "readiness_score": readiness.get("score", 0),
            "blockers": blockers,
            "warnings": warnings,
            "sample_count": len(sampled),
            "calibration_required": blockers > 0 or warnings > 0,
        },
    }


def create_calibration_record(
    novel_id: str,
    *,
    manual_verdict: str,
    issue_tags: list[str] | None = None,
    notes: str = "",
    reviewer: str = "",
    readiness: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a manual calibration record for a novel."""
    if manual_verdict not in ALLOWED_VERDICTS:
        raise ValueError("manual_verdict must be pass, needs_edit, or reject")

    novel = fetch_one("SELECT id, title FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    readiness = dict(readiness or {})
    summary = readiness.get("summary") or {}
    snapshot = _sanitize_readiness_snapshot(readiness)
    record_id = str(uuid4())
    tags = _normalize_tags(issue_tags or [])
    created_at = datetime.now(timezone.utc).isoformat()
    score = float(readiness.get("score") or 0)
    passed = 1 if bool(readiness.get("passed")) else 0

    execute_query(
        """INSERT INTO publish_calibrations
           (id, novel_id, readiness_score, readiness_passed, manual_verdict,
            issue_tags, notes, reviewer, readiness_snapshot, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            record_id,
            novel_id,
            score,
            passed,
            manual_verdict,
            json.dumps(tags, ensure_ascii=False),
            notes.strip(),
            reviewer.strip(),
            json.dumps(snapshot, ensure_ascii=False),
            created_at,
        ),
    )
    return {
        "id": record_id,
        "novel_id": novel_id,
        "novel_title": novel.get("title", ""),
        "readiness_score": score,
        "readiness_passed": bool(passed),
        "manual_verdict": manual_verdict,
        "issue_tags": tags,
        "notes": notes.strip(),
        "reviewer": reviewer.strip(),
        "readiness_snapshot": snapshot,
        "created_at": created_at,
        "summary": summary,
    }


def list_calibration_records(novel_id: str | None = None) -> list[dict[str, Any]]:
    """List calibration records, newest first."""
    if novel_id:
        rows = fetch_all(
            """SELECT pc.*, n.title AS novel_title
               FROM publish_calibrations pc
               LEFT JOIN novels n ON n.id = pc.novel_id
               WHERE pc.novel_id = ?
               ORDER BY pc.created_at DESC""",
            (novel_id,),
        )
    else:
        rows = fetch_all(
            """SELECT pc.*, n.title AS novel_title
               FROM publish_calibrations pc
               LEFT JOIN novels n ON n.id = pc.novel_id
               ORDER BY pc.created_at DESC"""
        )
    return [_row_to_record(row) for row in rows]


def build_calibration_report(novel_id: str | None = None) -> dict[str, Any]:
    """Build a safe report with metadata only."""
    records = list_calibration_records(novel_id)
    verdict_counts: dict[str, int] = {verdict: 0 for verdict in sorted(ALLOWED_VERDICTS)}
    tag_counts: dict[str, int] = {}
    agreement_counts = {
        "auto_pass_manual_pass": 0,
        "auto_pass_manual_needs_edit": 0,
        "auto_pass_manual_reject": 0,
        "auto_fail_manual_pass": 0,
        "auto_fail_manual_needs_edit": 0,
        "auto_fail_manual_reject": 0,
    }
    score_deltas: list[float] = []
    for record in records:
        verdict_counts[record["manual_verdict"]] = verdict_counts.get(record["manual_verdict"], 0) + 1
        for tag in record["issue_tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        auto_key = "auto_pass" if record["readiness_passed"] else "auto_fail"
        manual_key = f"manual_{record['manual_verdict']}"
        agreement_key = f"{auto_key}_{manual_key}"
        if agreement_key in agreement_counts:
            agreement_counts[agreement_key] += 1
        score_deltas.append(_manual_target_score(record["manual_verdict"]) - float(record["readiness_score"] or 0))
    threshold_advice = _build_threshold_advice(records, agreement_counts, tag_counts, score_deltas)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "novel_id": novel_id,
        "total_records": len(records),
        "verdict_counts": verdict_counts,
        "tag_counts": dict(sorted(tag_counts.items())),
        "agreement": agreement_counts,
        "score_delta_avg": round(sum(score_deltas) / len(score_deltas), 2) if score_deltas else 0,
        "threshold_advice": threshold_advice,
        "records": records,
        "content_included": False,
    }


def format_calibration_report(report: dict[str, Any]) -> str:
    """Format a safe calibration report for CLI output."""
    lines = [
        "Publish calibration report",
        f"Generated: {report['generated_at']}",
        f"Novel: {report.get('novel_id') or 'all'}",
        f"Records: {report['total_records']}",
        "Content included: no",
        "",
        "Verdicts:",
    ]
    for verdict, count in report["verdict_counts"].items():
        lines.append(f"- {verdict}: {count}")
    if report["tag_counts"]:
        lines.extend(["", "Issue tags:"])
        for tag, count in report["tag_counts"].items():
            lines.append(f"- {tag}: {count}")
    if report.get("threshold_advice"):
        lines.extend(["", "Threshold advice:"])
        for item in report["threshold_advice"]:
            lines.append(f"- {item['level']}: {item['message']}")
    if report["records"]:
        lines.extend(["", "Recent records:"])
        for record in report["records"][:20]:
            tags = ", ".join(record["issue_tags"]) or "none"
            lines.append(
                f"- {record['created_at']} | {record['novel_title']} | "
                f"score={record['readiness_score']} | gate={record['readiness_passed']} | "
                f"manual={record['manual_verdict']} | tags={tags}"
            )
    return "\n".join(lines)


def _normalize_tags(tags: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        value = str(tag).strip()
        if not value or value in seen:
            continue
        seen.add(value)
        cleaned.append(value[:80])
    return cleaned


def _manual_target_score(verdict: str) -> float:
    if verdict == "pass":
        return 100.0
    if verdict == "needs_edit":
        return 70.0
    return 30.0


def _build_threshold_advice(
    records: list[dict[str, Any]],
    agreement: dict[str, int],
    tag_counts: dict[str, int],
    score_deltas: list[float],
) -> list[dict[str, str]]:
    if not records:
        return [{
            "level": "info",
            "message": "暂无校准记录，先保存人工复核结论再调整发布阈值。",
        }]

    advice: list[dict[str, str]] = []
    false_pass = agreement.get("auto_pass_manual_needs_edit", 0) + agreement.get("auto_pass_manual_reject", 0)
    false_block = agreement.get("auto_fail_manual_pass", 0)
    avg_delta = sum(score_deltas) / len(score_deltas) if score_deltas else 0
    if false_pass:
        advice.append({
            "level": "warning",
            "message": f"自动门槛放过了 {false_pass} 个需修改/不可发布样本，建议提高健康分或加强高频问题标签检查。",
        })
    if false_block:
        advice.append({
            "level": "info",
            "message": f"自动门槛拦截了 {false_block} 个人工可发布样本，可复核是否阈值过严。",
        })
    if avg_delta < -15:
        advice.append({
            "level": "warning",
            "message": "人工结论整体低于自动评分，建议收紧发布阈值。",
        })
    elif avg_delta > 15:
        advice.append({
            "level": "info",
            "message": "人工结论整体高于自动评分，建议检查是否存在过严的固定规则。",
        })
    if tag_counts:
        top_tag, top_count = sorted(tag_counts.items(), key=lambda item: item[1], reverse=True)[0]
        advice.append({
            "level": "info",
            "message": f"最高频问题标签是「{top_tag}」({top_count} 次)，优先把它沉淀为检查项或写作规则。",
        })
    if not advice:
        advice.append({
            "level": "pass",
            "message": "人工结论与自动门槛暂未出现明显偏差，继续积累样本。",
        })
    return advice


def _sanitize_readiness_snapshot(readiness: dict[str, Any]) -> dict[str, Any]:
    issues = []
    for issue in readiness.get("issues", []) or []:
        issues.append(
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "chapter_number": issue.get("chapter_number"),
                "message": issue.get("message", ""),
                "suggestion": issue.get("suggestion", ""),
            }
        )
    return {
        "passed": bool(readiness.get("passed")),
        "score": readiness.get("score", 0),
        "summary": readiness.get("summary") or {},
        "issues": issues,
    }


def _select_review_chapters(chapters: list[dict[str, Any]], issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_number = {int(ch.get("chapter_number") or 0): ch for ch in chapters}
    selected: list[int] = []
    reasons: dict[int, list[str]] = {}

    for issue in issues:
        number = issue.get("chapter_number")
        if not number:
            continue
        chapter_number = int(number)
        if chapter_number not in by_number:
            continue
        reasons.setdefault(chapter_number, []).append(issue.get("code", "review"))
        if chapter_number not in selected:
            selected.append(chapter_number)

    if chapters:
        ordered = sorted(by_number)
        fallback_numbers = [ordered[0], ordered[len(ordered) // 2], ordered[-1]]
        for chapter_number in fallback_numbers:
            if chapter_number not in selected:
                selected.append(chapter_number)
                reasons.setdefault(chapter_number, []).append("sample.baseline")
            if len(selected) >= 5:
                break

    sampled = []
    for chapter_number in selected[:5]:
        chapter = by_number.get(chapter_number)
        if not chapter:
            continue
        sampled.append({
            "chapter_number": chapter_number,
            "title": chapter.get("title") or f"第{chapter_number}章",
            "word_count": int(chapter.get("word_count") or 0),
            "reasons": reasons.get(chapter_number, []),
        })
    return sampled


def _recommended_tags(issues: list[dict[str, Any]]) -> list[str]:
    tag_map = {
        "progress.incomplete": "进度未完成",
        "chapter.low_word_count": "章节偏短",
        "rhythm.low_hook_rate": "结尾钩子不足",
        "rhythm.low_conflict_rate": "冲突不足",
        "outlines.missing_for_written": "大纲缺失",
        "self_checks.incomplete": "自检缺失",
        "novel.high_avg_slop_score": "套路感偏高",
        "chapter.high_slop_score": "章节套路感偏高",
        "health.low_overall": "健康分偏低",
    }
    tags: list[str] = []
    for issue in issues:
        code = issue.get("code", "")
        tag = tag_map.get(code)
        if not tag and code.startswith("chapter.audit."):
            tag = "规则审计风险"
        if tag and tag not in tags:
            tags.append(tag)
    if not tags:
        tags.append("人工抽样通过")
    return tags[:8]


def _recommended_verdict(readiness: dict[str, Any]) -> str:
    summary = readiness.get("summary") or {}
    blockers = int(summary.get("blockers") or 0)
    warnings = int(summary.get("warnings") or 0)
    if blockers:
        return "needs_edit"
    if warnings:
        return "pass"
    return "pass"


def _row_to_record(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "novel_id": row["novel_id"],
        "novel_title": row.get("novel_title") or "",
        "readiness_score": row.get("readiness_score") or 0,
        "readiness_passed": bool(row.get("readiness_passed")),
        "manual_verdict": row.get("manual_verdict") or "",
        "issue_tags": _load_json_list(row.get("issue_tags")),
        "notes": row.get("notes") or "",
        "reviewer": row.get("reviewer") or "",
        "readiness_snapshot": _load_json_dict(row.get("readiness_snapshot")),
        "created_at": row.get("created_at") or "",
    }


def _load_json_list(value: str | None) -> list[str]:
    try:
        parsed = json.loads(value or "[]")
    except json.JSONDecodeError:
        return []
    return parsed if isinstance(parsed, list) else []


def _load_json_dict(value: str | None) -> dict[str, Any]:
    try:
        parsed = json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
