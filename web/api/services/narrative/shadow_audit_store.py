"""Persistence for metadata-only Narrative OS shadow context audits."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from web.database import execute_query, fetch_all

from .contracts import NarrativeContextShadowAudit, NarrativeContextShadowReport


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
