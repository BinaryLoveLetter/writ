"""Metadata-only diagnostics for Narrative OS state."""

from __future__ import annotations

import json
from typing import Any

from web.database import fetch_all, fetch_one


def _count(table: str, novel_id: str) -> int:
    row = fetch_one(f"SELECT COUNT(*) AS count FROM {table} WHERE novel_id = ?", (novel_id,))
    return int(row.get("count") or 0) if row else 0


def _truncate(text: str, limit: int = 160) -> str:
    cleaned = " ".join((text or "").split())
    return cleaned[:limit]


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def build_narrative_diagnostics(novel_id: str, *, recent_limit: int = 5) -> dict:
    novel = fetch_one("SELECT id, title FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        return {
            "exists": False,
            "novel_id": novel_id,
            "content_included": False,
        }

    recent_limit = max(1, min(int(recent_limit or 5), 20))
    event_counts = fetch_all(
        """SELECT event_type, COUNT(*) AS count
           FROM narrative_events
           WHERE novel_id = ?
           GROUP BY event_type
           ORDER BY event_type""",
        (novel_id,),
    )
    projection_counts = fetch_all(
        """SELECT projection_type, COUNT(*) AS count
           FROM narrative_projections
           WHERE novel_id = ?
           GROUP BY projection_type
           ORDER BY projection_type""",
        (novel_id,),
    )
    recent_events = fetch_all(
        """SELECT id, chapter_number, scene_id, event_type, subject_entity_id,
                  object_entity_id, target_entity_id, confidence, source, evidence_id
           FROM narrative_events
           WHERE novel_id = ?
           ORDER BY chapter_number DESC, created_at DESC, id DESC
           LIMIT ?""",
        (novel_id, recent_limit),
    )
    recent_projections = fetch_all(
        """SELECT id, projection_type, entity_id, chapter_number, state_json, source_event_ids
           FROM narrative_projections
           WHERE novel_id = ?
           ORDER BY built_at DESC, id DESC
           LIMIT ?""",
        (novel_id, recent_limit),
    )
    recent_evidence = fetch_all(
        """SELECT id, chapter_number, scene_id, start_offset, end_offset, evidence_text
           FROM narrative_evidence
           WHERE novel_id = ?
           ORDER BY chapter_number DESC, created_at DESC, id DESC
           LIMIT ?""",
        (novel_id, recent_limit),
    )

    return {
        "exists": True,
        "novel_id": novel_id,
        "title": novel.get("title", ""),
        "content_included": False,
        "summary": {
            "entities": _count("narrative_entities", novel_id),
            "scenes": _count("narrative_scenes", novel_id),
            "evidence": _count("narrative_evidence", novel_id),
            "events": _count("narrative_events", novel_id),
            "projections": _count("narrative_projections", novel_id),
        },
        "event_counts": {row["event_type"]: int(row["count"] or 0) for row in event_counts},
        "projection_counts": {row["projection_type"]: int(row["count"] or 0) for row in projection_counts},
        "recent_events": [dict(row) for row in recent_events],
        "recent_projections": [
            {
                **{k: v for k, v in row.items() if k not in {"state_json", "source_event_ids"}},
                "state": _safe_json(row.get("state_json"), {}),
                "source_event_ids": _safe_json(row.get("source_event_ids"), []),
            }
            for row in recent_projections
        ],
        "recent_evidence": [
            {
                "id": row["id"],
                "chapter_number": row["chapter_number"],
                "scene_id": row["scene_id"],
                "start_offset": row["start_offset"],
                "end_offset": row["end_offset"],
                "preview": _truncate(row.get("evidence_text") or ""),
            }
            for row in recent_evidence
        ],
    }
