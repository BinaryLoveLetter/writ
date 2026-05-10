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
    for record in records:
        verdict_counts[record["manual_verdict"]] = verdict_counts.get(record["manual_verdict"], 0) + 1
        for tag in record["issue_tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "novel_id": novel_id,
        "total_records": len(records),
        "verdict_counts": verdict_counts,
        "tag_counts": dict(sorted(tag_counts.items())),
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
