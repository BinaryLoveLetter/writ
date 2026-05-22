"""Bounded chapter-range drills for Narrative OS shadow audits."""

from __future__ import annotations

from statistics import mean

from web.database import fetch_one

from .contracts import NarrativeContextShadowDrill
from .shadow_compare import build_context_shadow_report

MAX_DRILL_CHAPTERS = 20


def _existing_max_chapter(novel_id: str) -> int:
    chapter_row = fetch_one(
        "SELECT MAX(chapter_number) AS max_chapter FROM chapters WHERE novel_id = ?",
        (novel_id,),
    )
    scene_row = fetch_one(
        "SELECT MAX(chapter_number) AS max_chapter FROM narrative_scenes WHERE novel_id = ?",
        (novel_id,),
    )
    return max(
        int(chapter_row.get("max_chapter") or 0) if chapter_row else 0,
        int(scene_row.get("max_chapter") or 0) if scene_row else 0,
    )


def _bounded_range(novel_id: str, start_chapter: int | None, end_chapter: int | None) -> tuple[int, int, list[str]]:
    warnings: list[str] = []
    max_chapter = _existing_max_chapter(novel_id)
    if max_chapter <= 0:
        return 1, 1, ["No saved chapters are available for a shadow drill."]

    start = max(1, int(start_chapter or 1))
    end = int(end_chapter or max_chapter)
    end = min(max(end, start), max_chapter + 1)
    requested_count = end - start + 1
    if requested_count > MAX_DRILL_CHAPTERS:
        end = start + MAX_DRILL_CHAPTERS - 1
        warnings.append(f"Shadow drill range capped at {MAX_DRILL_CHAPTERS} chapters.")
    return start, end, warnings


def _summarize(reports: list) -> dict:
    if not reports:
        return {
            "chapters": 0,
            "avg_legacy_estimated_tokens": 0,
            "avg_narrative_estimated_preview_tokens": 0,
            "avg_evidence_coverage": 0,
            "min_evidence_coverage": 0,
            "max_evidence_coverage": 0,
            "total_warning_count": 0,
            "audit_ids": [],
        }

    legacy_tokens = [int(report.comparison.get("legacy_estimated_tokens") or 0) for report in reports]
    narrative_tokens = [
        int(report.comparison.get("narrative_estimated_preview_tokens") or 0)
        for report in reports
    ]
    coverages = [float(report.comparison.get("narrative_evidence_coverage") or 0) for report in reports]
    return {
        "chapters": len(reports),
        "avg_legacy_estimated_tokens": round(mean(legacy_tokens), 2),
        "avg_narrative_estimated_preview_tokens": round(mean(narrative_tokens), 2),
        "avg_evidence_coverage": round(mean(coverages), 3),
        "min_evidence_coverage": round(min(coverages), 3),
        "max_evidence_coverage": round(max(coverages), 3),
        "total_warning_count": sum(len(report.warnings) for report in reports),
        "audit_ids": [report.audit_id for report in reports if report.audit_id],
    }


async def run_context_shadow_drill(
    novel_id: str,
    *,
    start_chapter: int | None = None,
    end_chapter: int | None = None,
    evidence_limit: int = 8,
) -> NarrativeContextShadowDrill:
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    start, end, warnings = _bounded_range(novel_id, start_chapter, end_chapter)
    reports = []
    if "No saved chapters are available for a shadow drill." not in warnings:
        for chapter_number in range(start, end + 1):
            reports.append(
                await build_context_shadow_report(
                    novel_id,
                    chapter_number=chapter_number,
                    evidence_limit=evidence_limit,
                )
            )

    return NarrativeContextShadowDrill(
        novel_id=novel_id,
        start_chapter=start,
        end_chapter=end,
        chapter_count=len(reports),
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        reports=reports,
        summary=_summarize(reports),
        warnings=warnings,
    )
