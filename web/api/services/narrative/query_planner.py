"""Read-only query planning for Narrative OS Phase C previews."""

from __future__ import annotations

import json
from typing import Any

from web.database import fetch_all, fetch_one

from .contracts import NarrativeQueryNeed, NarrativeQueryPlan


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def _target_chapter(novel_id: str, requested: int | None) -> int:
    if requested and requested > 0:
        return int(requested)
    row = fetch_one(
        "SELECT MAX(chapter_number) AS max_chapter FROM chapters WHERE novel_id = ?",
        (novel_id,),
    )
    return int(row.get("max_chapter") or 0) + 1 if row else 1


def _projection_needs(novel_id: str, target_chapter: int, limit: int) -> list[NarrativeQueryNeed]:
    rows = fetch_all(
        """SELECT p.projection_type, p.entity_id, p.chapter_number, p.state_json,
                  p.source_event_ids, e.canonical_name
           FROM narrative_projections p
           LEFT JOIN narrative_entities e ON e.id = p.entity_id
           WHERE p.novel_id = ? AND p.chapter_number < ?
           ORDER BY p.chapter_number DESC, p.built_at DESC, p.id DESC
           LIMIT ?""",
        (novel_id, target_chapter, limit),
    )
    needs: list[NarrativeQueryNeed] = []
    for row in rows:
        state = _safe_json(row.get("state_json"), {})
        evidence_id = state.get("evidence_id") or ""
        needs.append(
            NarrativeQueryNeed(
                need_type="projection_state",
                entity_id=row.get("entity_id") or "",
                entity_name=row.get("canonical_name") or "",
                projection_type=row.get("projection_type") or "",
                chapter_number=int(row.get("chapter_number") or 0),
                reason="latest_state_before_target",
                evidence_ids=[evidence_id] if evidence_id else [],
            )
        )
    return needs


def _recent_event_needs(novel_id: str, target_chapter: int, limit: int) -> list[NarrativeQueryNeed]:
    rows = fetch_all(
        """SELECT ev.event_type, ev.subject_entity_id, ev.evidence_id, ev.chapter_number,
                  e.canonical_name
           FROM narrative_events ev
           LEFT JOIN narrative_entities e ON e.id = ev.subject_entity_id
           WHERE ev.novel_id = ? AND ev.chapter_number < ?
           ORDER BY ev.chapter_number DESC, ev.created_at DESC, ev.id DESC
           LIMIT ?""",
        (novel_id, target_chapter, limit),
    )
    return [
        NarrativeQueryNeed(
            need_type="recent_event",
            entity_id=row.get("subject_entity_id") or "",
            entity_name=row.get("canonical_name") or "",
            projection_type=row.get("event_type") or "",
            chapter_number=int(row.get("chapter_number") or 0),
            reason="recent_event_before_target",
            evidence_ids=[row.get("evidence_id")] if row.get("evidence_id") else [],
        )
        for row in rows
    ]


def build_narrative_query_plan(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    evidence_limit: int = 8,
) -> NarrativeQueryPlan:
    """Create a deterministic, read-only plan for a future context pack."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    bounded_limit = max(1, min(int(evidence_limit or 8), 20))
    target_chapter = _target_chapter(novel_id, chapter_number)
    recent_window_start = max(1, target_chapter - 5)
    warnings: list[str] = []

    needs = _projection_needs(novel_id, target_chapter, bounded_limit)
    needs.extend(_recent_event_needs(novel_id, target_chapter, bounded_limit))

    if not needs:
        warnings.append("No Narrative OS events or projections are available before the target chapter.")

    deduped: list[NarrativeQueryNeed] = []
    seen = set()
    for need in needs:
        key = (
            need.need_type,
            need.entity_id,
            need.projection_type,
            need.chapter_number,
            tuple(need.evidence_ids),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(need)

    return NarrativeQueryPlan(
        novel_id=novel_id,
        target_chapter=target_chapter,
        content_included=False,
        evidence_limit=bounded_limit,
        recent_window_start=recent_window_start,
        needs=deduped[: bounded_limit * 2],
        warnings=warnings,
    )
