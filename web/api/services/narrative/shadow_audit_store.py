"""Persistence for metadata-only Narrative OS shadow context audits."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from statistics import mean

from web.database import execute_query, fetch_all, fetch_one

from .contracts import (
    NarrativeContextPackReadiness,
    NarrativeContextShadowAudit,
    NarrativeContextShadowReport,
    NarrativeContextShadowTrend,
)


def _audit_id(report: NarrativeContextShadowReport) -> str:
    raw = json.dumps(
        {
            "novel_id": report.novel_id,
            "target_chapter": report.target_chapter,
            "comparison": report.comparison,
            "narrative": report.narrative,
            "warnings": report.warnings,
        },
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")
    return f"ncsa_{hashlib.sha1(raw).hexdigest()[:24]}"


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def save_shadow_audit(report: NarrativeContextShadowReport) -> str:
    audit_id = report.audit_id or _audit_id(report)
    legacy = report.legacy or {}
    narrative = report.narrative or {}
    comparison = report.comparison or {}
    execute_query(
        """INSERT OR REPLACE INTO narrative_context_shadow_audits
           (id, novel_id, target_chapter, legacy_estimated_tokens, legacy_section_count,
            narrative_estimated_preview_tokens, narrative_projection_count,
            narrative_retrieval_need_count, narrative_evidence_ref_count,
            narrative_evidence_coverage, warning_count, report_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            audit_id,
            report.novel_id,
            report.target_chapter,
            int(comparison.get("legacy_estimated_tokens") or legacy.get("estimated_tokens") or 0),
            int(comparison.get("legacy_section_count") or legacy.get("section_count") or 0),
            int(comparison.get("narrative_estimated_preview_tokens") or narrative.get("estimated_preview_tokens") or 0),
            int(narrative.get("projection_count") or 0),
            int(narrative.get("retrieval_need_count") or 0),
            int(narrative.get("evidence_ref_count") or 0),
            float(comparison.get("narrative_evidence_coverage") or narrative.get("evidence_coverage") or 0),
            len(report.warnings),
            _json_dump(report.model_dump(exclude={"audit_id"})),
        ),
    )
    return audit_id


def list_shadow_audits(novel_id: str, *, limit: int = 20) -> list[NarrativeContextShadowAudit]:
    bounded_limit = max(1, min(int(limit or 20), 100))
    rows = fetch_all(
        """SELECT *
           FROM narrative_context_shadow_audits
           WHERE novel_id = ?
           ORDER BY created_at DESC, id DESC
           LIMIT ?""",
        (novel_id, bounded_limit),
    )
    return [
        NarrativeContextShadowAudit(
            id=row.get("id") or "",
            novel_id=row.get("novel_id") or "",
            target_chapter=int(row.get("target_chapter") or 0),
            legacy_estimated_tokens=int(row.get("legacy_estimated_tokens") or 0),
            legacy_section_count=int(row.get("legacy_section_count") or 0),
            narrative_estimated_preview_tokens=int(row.get("narrative_estimated_preview_tokens") or 0),
            narrative_projection_count=int(row.get("narrative_projection_count") or 0),
            narrative_retrieval_need_count=int(row.get("narrative_retrieval_need_count") or 0),
            narrative_evidence_ref_count=int(row.get("narrative_evidence_ref_count") or 0),
            narrative_evidence_coverage=float(row.get("narrative_evidence_coverage") or 0),
            warning_count=int(row.get("warning_count") or 0),
            report=_safe_json(row.get("report_json"), {}),
            created_at=row.get("created_at") or "",
        )
        for row in rows
    ]


def _trend_direction(values: list[float]) -> str:
    if len(values) < 2:
        return "flat"
    first = values[0]
    last = values[-1]
    if last > first:
        return "up"
    if last < first:
        return "down"
    return "flat"


def build_shadow_audit_trend(novel_id: str, *, limit: int = 50) -> NarrativeContextShadowTrend:
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    bounded_limit = max(1, min(int(limit or 50), 200))
    rows = fetch_all(
        """SELECT *
           FROM narrative_context_shadow_audits
           WHERE novel_id = ?
           ORDER BY created_at ASC, id ASC
           LIMIT ?""",
        (novel_id, bounded_limit),
    )
    audits = [
        NarrativeContextShadowAudit(
            id=row.get("id") or "",
            novel_id=row.get("novel_id") or "",
            target_chapter=int(row.get("target_chapter") or 0),
            legacy_estimated_tokens=int(row.get("legacy_estimated_tokens") or 0),
            legacy_section_count=int(row.get("legacy_section_count") or 0),
            narrative_estimated_preview_tokens=int(row.get("narrative_estimated_preview_tokens") or 0),
            narrative_projection_count=int(row.get("narrative_projection_count") or 0),
            narrative_retrieval_need_count=int(row.get("narrative_retrieval_need_count") or 0),
            narrative_evidence_ref_count=int(row.get("narrative_evidence_ref_count") or 0),
            narrative_evidence_coverage=float(row.get("narrative_evidence_coverage") or 0),
            warning_count=int(row.get("warning_count") or 0),
            report=_safe_json(row.get("report_json"), {}),
            created_at=row.get("created_at") or "",
        )
        for row in rows
    ]
    warnings: list[str] = []
    if not audits:
        warnings.append("No shadow audits are available for trend analysis.")
        return NarrativeContextShadowTrend(
            novel_id=novel_id,
            content_included=False,
            audit_count=0,
            chapter_count=0,
            summary={
                "avg_legacy_estimated_tokens": 0,
                "avg_narrative_estimated_preview_tokens": 0,
                "avg_evidence_coverage": 0,
                "total_warnings": 0,
            },
            chapters=[],
            recent_audits=[],
            warnings=warnings,
        )

    by_chapter: dict[int, list[NarrativeContextShadowAudit]] = {}
    for audit in audits:
        by_chapter.setdefault(audit.target_chapter, []).append(audit)

    chapter_rows = []
    for chapter_number in sorted(by_chapter):
        chapter_audits = by_chapter[chapter_number]
        coverages = [audit.narrative_evidence_coverage for audit in chapter_audits]
        legacy_tokens = [audit.legacy_estimated_tokens for audit in chapter_audits]
        narrative_tokens = [audit.narrative_estimated_preview_tokens for audit in chapter_audits]
        chapter_rows.append(
            {
                "chapter_number": chapter_number,
                "audit_count": len(chapter_audits),
                "latest_audit_id": chapter_audits[-1].id,
                "avg_evidence_coverage": round(mean(coverages), 3),
                "latest_evidence_coverage": round(coverages[-1], 3),
                "avg_legacy_estimated_tokens": round(mean(legacy_tokens), 2),
                "avg_narrative_estimated_preview_tokens": round(mean(narrative_tokens), 2),
                "total_warning_count": sum(audit.warning_count for audit in chapter_audits),
            }
        )

    all_coverages = [audit.narrative_evidence_coverage for audit in audits]
    all_legacy_tokens = [audit.legacy_estimated_tokens for audit in audits]
    all_narrative_tokens = [audit.narrative_estimated_preview_tokens for audit in audits]
    summary = {
        "avg_legacy_estimated_tokens": round(mean(all_legacy_tokens), 2),
        "avg_narrative_estimated_preview_tokens": round(mean(all_narrative_tokens), 2),
        "avg_evidence_coverage": round(mean(all_coverages), 3),
        "min_evidence_coverage": round(min(all_coverages), 3),
        "max_evidence_coverage": round(max(all_coverages), 3),
        "coverage_trend": _trend_direction(all_coverages),
        "legacy_token_trend": _trend_direction([float(value) for value in all_legacy_tokens]),
        "narrative_token_trend": _trend_direction([float(value) for value in all_narrative_tokens]),
        "total_warnings": sum(audit.warning_count for audit in audits),
    }
    recent = list(reversed(audits[-10:]))
    return NarrativeContextShadowTrend(
        novel_id=novel_id,
        content_included=False,
        audit_count=len(audits),
        chapter_count=len(by_chapter),
        summary=summary,
        chapters=chapter_rows,
        recent_audits=recent,
        warnings=warnings,
    )


def evaluate_context_pack_readiness(
    novel_id: str,
    *,
    limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> NarrativeContextPackReadiness:
    trend = build_shadow_audit_trend(novel_id, limit=limit)
    thresholds = {
        "min_audits": max(1, int(min_audits or 3)),
        "min_chapters": max(1, int(min_chapters or 3)),
        "min_avg_coverage": float(min_avg_coverage),
        "min_min_coverage": float(min_min_coverage),
        "max_total_warnings": max(0, int(max_total_warnings)),
        "max_token_ratio": float(max_token_ratio),
    }
    summary = dict(trend.summary)
    legacy_tokens = float(summary.get("avg_legacy_estimated_tokens") or 0)
    narrative_tokens = float(summary.get("avg_narrative_estimated_preview_tokens") or 0)
    token_ratio = round(narrative_tokens / legacy_tokens, 3) if legacy_tokens else 0
    summary["narrative_to_legacy_token_ratio"] = token_ratio

    blockers: list[dict] = []
    warnings: list[dict] = []
    if trend.audit_count < thresholds["min_audits"]:
        blockers.append({
            "code": "audit_count.low",
            "actual": trend.audit_count,
            "required": thresholds["min_audits"],
        })
    if trend.chapter_count < thresholds["min_chapters"]:
        blockers.append({
            "code": "chapter_count.low",
            "actual": trend.chapter_count,
            "required": thresholds["min_chapters"],
        })
    if float(summary.get("avg_evidence_coverage") or 0) < thresholds["min_avg_coverage"]:
        blockers.append({
            "code": "coverage.avg_low",
            "actual": summary.get("avg_evidence_coverage") or 0,
            "required": thresholds["min_avg_coverage"],
        })
    if float(summary.get("min_evidence_coverage") or 0) < thresholds["min_min_coverage"]:
        warnings.append({
            "code": "coverage.min_low",
            "actual": summary.get("min_evidence_coverage") or 0,
            "required": thresholds["min_min_coverage"],
        })
    if int(summary.get("total_warnings") or 0) > thresholds["max_total_warnings"]:
        blockers.append({
            "code": "warnings.too_many",
            "actual": summary.get("total_warnings") or 0,
            "allowed": thresholds["max_total_warnings"],
        })
    if token_ratio and token_ratio > thresholds["max_token_ratio"]:
        warnings.append({
            "code": "token_ratio.high",
            "actual": token_ratio,
            "allowed": thresholds["max_token_ratio"],
        })

    if trend.warnings:
        warnings.extend({"code": "trend.warning", "message": message} for message in trend.warnings)

    ready = not blockers
    next_actions = []
    if blockers:
        next_actions.append({
            "code": "run_shadow_drill",
            "message": "Run more bounded shadow drills or improve Narrative OS evidence coverage before prompt experiments.",
            "target": f"/api/novels/{novel_id}/narrative-context-shadow/drill",
        })
    if warnings:
        next_actions.append({
            "code": "review_shadow_trend",
            "message": "Review low-coverage chapters and warning trends before enabling context-pack shadow prompt tests.",
            "target": f"/api/novels/{novel_id}/narrative-context-shadow/trend",
        })
    if ready and not warnings:
        next_actions.append({
            "code": "prepare_shadow_prompt_experiment",
            "message": "Prepare a disabled-by-default context-pack shadow prompt experiment.",
            "target": f"/api/novels/{novel_id}/narrative-context-shadow/trend",
        })

    return NarrativeContextPackReadiness(
        novel_id=novel_id,
        content_included=False,
        ready=ready,
        decision="ready_for_shadow_prompt_experiment" if ready else "blocked",
        thresholds=thresholds,
        summary=summary,
        blockers=blockers,
        warnings=warnings,
        next_actions=next_actions,
    )
