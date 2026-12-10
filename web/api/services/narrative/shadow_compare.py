"""Shadow comparison between legacy context and Narrative OS previews."""

from __future__ import annotations

import json
from typing import Any

from web.api.services.narrative_memory import create_longform_memory
from web.database import fetch_one

from .context_pack import build_narrative_context_preview
from .contracts import NarrativeContextShadowReport
from .shadow_audit_store import save_shadow_audit


def _measure_value(value: Any) -> dict:
    serialized = json.dumps(value, ensure_ascii=False, default=str)
    char_count = len(serialized)
    return {
        "chars": char_count,
        "estimated_tokens": max(1, int(char_count / 1.8)) if char_count else 0,
    }


def _legacy_summary(context: dict[str, Any]) -> dict:
    sections = {}
    total_chars = 0
    total_tokens = 0
    for key, value in context.items():
        measurement = _measure_value(value)
        sections[key] = {
            "present": bool(value),
            **measurement,
        }
        total_chars += measurement["chars"]
        total_tokens += measurement["estimated_tokens"]
    return {
        "section_count": len(context),
        "sections": sections,
        "total_chars": total_chars,
        "estimated_tokens": total_tokens,
    }


def _narrative_summary(preview) -> dict:
    projection_count = len(preview.sections.get("state_projections", []))
    need_count = len(preview.query_plan.needs)
    evidence_count = len(preview.evidence_refs)
    referenced_need_count = sum(1 for need in preview.query_plan.needs if need.evidence_ids)
    coverage = round(referenced_need_count / max(need_count, 1), 3) if need_count else 0.0
    preview_measurement = _measure_value(preview.model_dump())
    return {
        "projection_count": projection_count,
        "retrieval_need_count": need_count,
        "evidence_ref_count": evidence_count,
        "evidence_coverage": coverage,
        "warnings": list(preview.query_plan.warnings),
        "estimated_preview_tokens": preview_measurement["estimated_tokens"],
        "guards": dict(preview.guards),
    }


def _target_chapter(novel_id: str, requested: int | None) -> int:
    if requested and requested > 0:
        return int(requested)
    row = fetch_one(
        "SELECT MAX(chapter_number) AS max_chapter FROM chapters WHERE novel_id = ?",
        (novel_id,),
    )
    return int(row.get("max_chapter") or 0) + 1 if row else 1


async def build_context_shadow_report(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    evidence_limit: int = 8,
) -> NarrativeContextShadowReport:
    """Build metadata-only diagnostics for comparing old and new context paths."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    target_chapter = _target_chapter(novel_id, chapter_number)
    memory = create_longform_memory(novel_id)
    legacy_context = await memory.build_generation_context(
        target_chapter,
        include_vector_recall=False,
    )
    narrative_preview = build_narrative_context_preview(
        novel_id,
        chapter_number=target_chapter,
        evidence_limit=evidence_limit,
    )

    legacy = _legacy_summary(legacy_context)
    narrative = _narrative_summary(narrative_preview)
    warnings = list(narrative.get("warnings") or [])
    if narrative["evidence_ref_count"] == 0:
        warnings.append("Narrative OS preview has no evidence refs for the target chapter.")

    comparison = {
        "legacy_estimated_tokens": legacy["estimated_tokens"],
        "narrative_estimated_preview_tokens": narrative["estimated_preview_tokens"],
        "narrative_evidence_coverage": narrative["evidence_coverage"],
        "narrative_has_projection_state": narrative["projection_count"] > 0,
        "legacy_section_count": legacy["section_count"],
    }
    report = NarrativeContextShadowReport(
        novel_id=novel_id,
        target_chapter=target_chapter,
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        legacy=legacy,
        narrative=narrative,
        comparison=comparison,
        warnings=warnings,
    )
    report.audit_id = save_shadow_audit(report)
    return report
