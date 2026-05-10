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
