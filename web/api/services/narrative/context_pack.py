"""Safe Narrative OS context-pack previews."""

from __future__ import annotations

import json
from typing import Any

from web.database import fetch_all

from .contracts import ContextEvidenceRef, NarrativeContextPack
from .query_planner import build_narrative_query_plan


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def _truncate(text: str, limit: int = 180) -> str:
    cleaned = " ".join((text or "").split())
    return cleaned[:limit]


def _load_evidence_refs(novel_id: str, evidence_ids: list[str], limit: int) -> list[ContextEvidenceRef]:
    deduped_ids = [evidence_id for evidence_id in dict.fromkeys(evidence_ids) if evidence_id]
    if not deduped_ids:
        return []
    bounded_ids = deduped_ids[:limit]
    placeholders = ",".join("?" for _ in bounded_ids)
    rows = fetch_all(
        f"""SELECT id, chapter_number, scene_id, start_offset, end_offset, evidence_text
            FROM narrative_evidence
            WHERE novel_id = ? AND id IN ({placeholders})
            ORDER BY chapter_number DESC, created_at DESC, id DESC""",
        (novel_id, *bounded_ids),
    )
    return [
        ContextEvidenceRef(
            evidence_id=row.get("id") or "",
            chapter_number=int(row.get("chapter_number") or 0),
            scene_id=row.get("scene_id") or "",
            start_offset=int(row.get("start_offset") or 0),
            end_offset=int(row.get("end_offset") or 0),
            preview=_truncate(row.get("evidence_text") or ""),
        )
        for row in rows
    ]


def _load_projection_rows(novel_id: str, target_chapter: int, limit: int) -> list[dict]:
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
    return [
        {
            "projection_type": row.get("projection_type") or "",
            "entity_id": row.get("entity_id") or "",
            "entity_name": row.get("canonical_name") or "",
            "chapter_number": int(row.get("chapter_number") or 0),
            "state": _safe_json(row.get("state_json"), {}),
            "source_event_ids": _safe_json(row.get("source_event_ids"), []),
        }
        for row in rows
    ]


def build_narrative_context_preview(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    evidence_limit: int = 8,
) -> NarrativeContextPack:
    """Build a bounded context-pack preview without full manuscript content."""
    plan = build_narrative_query_plan(
        novel_id,
        chapter_number=chapter_number,
        evidence_limit=evidence_limit,
    )
    evidence_ids: list[str] = []
    for need in plan.needs:
        evidence_ids.extend(need.evidence_ids)

    evidence_refs = _load_evidence_refs(novel_id, evidence_ids, plan.evidence_limit)
    projections = _load_projection_rows(novel_id, plan.target_chapter, plan.evidence_limit)

    sections = {
        "state_projections": projections,
        "retrieval_needs": [need.model_dump() for need in plan.needs],
        "evidence_ref_count": len(evidence_refs),
    }
    guards = {
        "content_included": False,
        "full_source_text_included": False,
        "llm_calls": False,
        "default_generation_prompt_changed": False,
        "max_evidence_refs": plan.evidence_limit,
    }
    return NarrativeContextPack(
        novel_id=novel_id,
        target_chapter=plan.target_chapter,
        content_included=False,
        query_plan=plan,
        sections=sections,
        evidence_refs=evidence_refs,
        guards=guards,
    )
