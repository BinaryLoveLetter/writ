"""Metadata-only prompt assembly preview for Narrative OS context packs."""

from __future__ import annotations

from .context_pack import build_narrative_context_preview
from .contracts import NarrativePromptAssemblyPreview
from .shadow_audit_store import evaluate_context_pack_readiness


def _estimate_tokens_from_chars(char_count: int) -> int:
    return max(1, int(char_count / 1.8)) if char_count else 0


def _section(name: str, item_count: int, estimated_chars: int, source: str) -> dict:
    return {
        "name": name,
        "source": source,
        "item_count": item_count,
        "estimated_chars": estimated_chars,
        "estimated_tokens": _estimate_tokens_from_chars(estimated_chars),
        "content_included": False,
    }


def build_prompt_assembly_preview(
    novel_id: str,
    *,
    chapter_number: int | None = None,
    evidence_limit: int = 8,
    readiness_limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> NarrativePromptAssemblyPreview:
    readiness = evaluate_context_pack_readiness(
        novel_id,
        limit=readiness_limit,
        min_audits=min_audits,
        min_chapters=min_chapters,
        min_avg_coverage=min_avg_coverage,
        min_min_coverage=min_min_coverage,
        max_total_warnings=max_total_warnings,
        max_token_ratio=max_token_ratio,
    )
    target_chapter = int(chapter_number or 0)
    sections: list[dict] = []
    blockers = list(readiness.blockers)
    warnings = list(readiness.warnings)
    if not readiness.ready:
        return NarrativePromptAssemblyPreview(
            novel_id=novel_id,
            target_chapter=target_chapter,
            content_included=False,
            llm_calls=False,
            default_generation_prompt_changed=False,
            enabled_for_generation=False,
            readiness=readiness,
            sections=[],
            summary={
                "status": "blocked",
                "estimated_total_tokens": 0,
                "section_count": 0,
                "evidence_ref_count": 0,
            },
            blockers=blockers,
            warnings=warnings,
        )

    context_pack = build_narrative_context_preview(
        novel_id,
        chapter_number=chapter_number,
        evidence_limit=evidence_limit,
    )
    target_chapter = context_pack.target_chapter
    state_projections = context_pack.sections.get("state_projections", [])
    retrieval_needs = context_pack.sections.get("retrieval_needs", [])
    evidence_refs = context_pack.evidence_refs
    sections = [
        _section("chapter_task", 1, 240, "chapter_request"),
        _section("state_projections", len(state_projections), len(state_projections) * 120, "narrative_projections"),
        _section("retrieval_needs", len(retrieval_needs), len(retrieval_needs) * 96, "narrative_query_plan"),
        _section("evidence_refs", len(evidence_refs), len(evidence_refs) * 80, "narrative_evidence_refs"),
        _section("guards", len(context_pack.guards), 180, "narrative_context_pack"),
    ]
    estimated_total_tokens = sum(section["estimated_tokens"] for section in sections)
    return NarrativePromptAssemblyPreview(
        novel_id=novel_id,
        target_chapter=target_chapter,
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        enabled_for_generation=False,
        readiness=readiness,
        sections=sections,
        summary={
            "status": "preview_only",
            "estimated_total_tokens": estimated_total_tokens,
            "section_count": len(sections),
            "evidence_ref_count": len(evidence_refs),
            "retrieval_need_count": len(retrieval_needs),
            "projection_count": len(state_projections),
        },
        blockers=blockers,
        warnings=warnings,
    )
