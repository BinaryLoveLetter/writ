from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from web.database import fetch_one, get_connection

DIMENSIONS = (
    "logic",
    "character",
    "continuity",
    "timeline",
    "pacing",
    "opening_ending",
    "style",
    "publish_compliance",
)

_DIMENSION_ALIASES = {
    "logic": ("logic", "factual", "plot", "逻辑"),
    "character": ("character", "consistency", "人物", "角色"),
    "continuity": ("continuity", "coherence", "连续性", "连贯"),
    "timeline": ("timeline", "time", "时间线"),
    "pacing": ("pacing", "readability", "节奏"),
    "opening_ending": ("opening", "ending", "hook", "开头", "结尾"),
    "style": ("style", "ai", "文风"),
    "publish_compliance": ("publish", "compliance", "qidian", "发布规范"),
}


def _jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    return value


def _quality_value(quality: Any, key: str, default: Any = None) -> Any:
    if isinstance(quality, dict):
        return quality.get(key, default)
    return getattr(quality, key, default)


def _bounded_score(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return max(0.0, min(100.0, float(value)))
    except (TypeError, ValueError):
        return None


def _issue_payload(value: Any) -> list[dict[str, Any]]:
    raw = _quality_value(value, "detailed_issues", []) or []
    rows = _jsonable(raw)
    if isinstance(rows, dict):
        rows = [rows]
    return [row for row in rows if isinstance(row, dict)]


def _issue_count(issues: list[dict[str, Any]], dimension_key: str) -> int:
    aliases = _DIMENSION_ALIASES[dimension_key]
    count = 0
    for issue in issues:
        haystack = json.dumps(issue, ensure_ascii=False).lower()
        if any(alias in haystack for alias in aliases):
            count += 1
    return count


def _dimension(
    key: str,
    score: float | None,
    issues: list[dict[str, Any]],
    *,
    summary: str = "",
    suggestion: str = "",
) -> dict[str, Any]:
    issue_count = _issue_count(issues, key)
    if issue_count:
        status = "warning"
    elif score is None:
        status = "unknown"
    elif score < 70:
        status = "warning"
    else:
        status = "pass"
    return {
        "dimension_key": key,
        "score": round(score, 1) if score is not None else None,
        "status": status,
        "issue_count": issue_count,
        "summary": summary,
        "suggestion": suggestion,
    }


def build_quality_dimensions(
    quality: Any,
    chapter_data: dict[str, Any],
) -> list[dict[str, Any]]:
    quality = quality or {}
    chapter_data = chapter_data or {}
    issues = _issue_payload(quality)
    text = json.dumps(issues, ensure_ascii=False).lower()
    publish = chapter_data.get("publish_compliance") or {}
    publish_status = str(publish.get("status", "")).upper()
    readability = _quality_value(quality, "readability", {}) or {}

    values: dict[str, float | None] = {
        "logic": None,
        "character": _bounded_score(_quality_value(quality, "consistency_score")),
        "continuity": _bounded_score(_quality_value(quality, "coherence_score")),
        "timeline": 55.0 if "timeline" in text else _bounded_score(_quality_value(quality, "coherence_score")),
        "pacing": _bounded_score(readability.get("readability_score") if isinstance(readability, dict) else None),
        "opening_ending": 55.0 if any(token in text for token in ("opening", "ending", "开头", "结尾")) else None,
        "style": _bounded_score(_quality_value(quality, "ai_score")),
        "publish_compliance": {
            "PASS": 100.0,
            "REVIEW": 55.0,
            "FAIL": 20.0,
        }.get(publish_status),
    }
    summaries = {
        "timeline": "发现时间线问题" if "timeline" in text else "",
        "opening_ending": "发现开头或结尾问题" if values["opening_ending"] == 55.0 else "",
    }
    return [
        _dimension(
            key,
            values[key],
            issues,
            summary=summaries.get(key, ""),
            suggestion="请结合问题列表复核该维度" if values[key] is None else "",
        )
        for key in DIMENSIONS
    ]


def _overall_score(quality: Any) -> float | None:
    return _bounded_score(_quality_value(quality, "overall_score"))


def _report_payload(
    *,
    report_id: str,
    novel_id: str,
    chapter_id: str | None,
    chapter_number: int,
    artifact_id: str | None,
    overall_score: float | None,
    dimensions: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "report_id": report_id,
        "novel_id": novel_id,
        "chapter_id": chapter_id,
        "chapter_number": int(chapter_number),
        "artifact_id": artifact_id,
        "overall_score": overall_score,
        "status": "unknown" if overall_score is None else "complete",
        "source": "chapter_quality",
        "issue_count": sum(int(item.get("issue_count") or 0) for item in dimensions),
        "dimensions": dimensions,
    }


def save_quality_report(
    *,
    novel_id: str,
    chapter_id: str | None,
    chapter_number: int,
    artifact_id: str | None,
    quality: Any,
    chapter_data: dict[str, Any],
) -> dict[str, Any]:
    dimensions = build_quality_dimensions(quality, chapter_data)
    report_id = f"quality_{uuid4().hex}"
    payload = _report_payload(
        report_id=report_id,
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        artifact_id=None,
        overall_score=_overall_score(quality),
        dimensions=dimensions,
    )
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        artifact_bound = False
        bound_artifact_id = None
        if artifact_id:
            artifact = conn.execute(
                "SELECT id, novel_id, chapter_number FROM chapter_artifacts WHERE id = ?",
                (artifact_id,),
            ).fetchone()
            if artifact is not None:
                if artifact["novel_id"] != novel_id or int(artifact["chapter_number"]) != int(chapter_number):
                    raise ValueError("quality report artifact does not match chapter")
                artifact_bound = True
                bound_artifact_id = artifact_id
        payload["artifact_id"] = bound_artifact_id
        conn.execute(
            """INSERT INTO chapter_quality_reports
               (id, novel_id, chapter_id, chapter_number, artifact_id, overall_score,
                status, source, issue_count, report_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                report_id,
                novel_id,
                chapter_id,
                int(chapter_number),
                bound_artifact_id,
                payload["overall_score"],
                payload["status"],
                payload["source"],
                payload["issue_count"],
                json.dumps(payload, ensure_ascii=False),
                now,
                now,
            ),
        )
        for dimension in dimensions:
            conn.execute(
                """INSERT INTO chapter_quality_dimensions
                   (id, report_id, dimension_key, score, status, issue_count,
                    summary, evidence_json, suggestion, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    f"quality_dim_{uuid4().hex}",
                    report_id,
                    dimension["dimension_key"],
                    dimension["score"],
                    dimension["status"],
                    dimension["issue_count"],
                    dimension["summary"],
                    json.dumps({"issue_count": dimension["issue_count"]}, ensure_ascii=False),
                    dimension["suggestion"],
                    now,
                ),
            )
        if artifact_bound:
            row = conn.execute(
                "SELECT source_refs_json FROM chapter_artifacts WHERE id = ?",
                (bound_artifact_id,),
            ).fetchone()
            source_refs = json.loads(row["source_refs_json"] or "{}") if row else {}
            source_refs["quality_report"] = payload
            conn.execute(
                "UPDATE chapter_artifacts SET source_refs_json = ? WHERE id = ?",
                (json.dumps(source_refs, ensure_ascii=False), bound_artifact_id),
            )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        return {
            "report_id": report_id,
            "artifact_id": None,
            "artifact_binding_status": "missing_reference",
            "overall_score": payload["overall_score"],
            "status": payload["status"],
            "issue_count": payload["issue_count"],
            "dimensions": dimensions,
            "content_included": False,
            "persisted": False,
        }
    except sqlite3.OperationalError as exc:
        conn.rollback()
        if "no such table" not in str(exc):
            raise
        return {
            "report_id": report_id,
            "artifact_id": artifact_id,
            "overall_score": payload["overall_score"],
            "status": payload["status"],
            "issue_count": payload["issue_count"],
            "dimensions": dimensions,
            "content_included": False,
            "persisted": False,
        }
    except Exception:
        conn.rollback()
        raise
    return {
        "report_id": report_id,
        "artifact_id": bound_artifact_id,
        "artifact_binding_status": "bound" if artifact_bound else "missing_artifact",
        "overall_score": payload["overall_score"],
        "status": payload["status"],
        "issue_count": payload["issue_count"],
        "dimensions": dimensions,
        "content_included": False,
        "persisted": True,
    }


def get_latest_quality_report(novel_id: str, chapter_number: int) -> dict[str, Any] | None:
    row = fetch_one(
        """SELECT report_json
           FROM chapter_quality_reports
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY created_at DESC, id DESC
           LIMIT 1""",
        (novel_id, int(chapter_number)),
    )
    if row:
        try:
            return json.loads(row["report_json"] or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            return None
    artifact = fetch_one(
        """SELECT source_refs_json
           FROM chapter_artifacts
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY created_at DESC, id DESC
           LIMIT 1""",
        (novel_id, int(chapter_number)),
    )
    if not artifact:
        return None
    try:
        return json.loads(artifact["source_refs_json"] or "{}").get("quality_report")
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
