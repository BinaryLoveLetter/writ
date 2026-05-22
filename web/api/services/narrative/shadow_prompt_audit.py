"""Metadata-only shadow prompt audits for Narrative OS Phase D."""

from __future__ import annotations

import hashlib
import json
from statistics import mean
from typing import Any

from web.database import execute_query, fetch_all, fetch_one

from .contracts import NarrativeShadowPromptAudit, NarrativeShadowPromptAuditTrend
from .go_no_go import build_go_no_go_snapshot
from .prompt_preview import build_prompt_assembly_preview
from .shadow_compare import build_context_shadow_report


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def _ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(float(numerator) / float(denominator), 3)


def _item(code: str, label: str, passed: bool, detail: str, metrics: dict | None = None) -> dict:
    return {
        "code": code,
        "label": label,
        "passed": bool(passed),
        "detail": detail,
        "metrics": metrics or {},
    }


async def build_shadow_prompt_audit(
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
    persist: bool = False,
) -> NarrativeShadowPromptAudit:
    """Build an isolated shadow prompt audit without assembling full prompt text."""
    context_shadow = await build_context_shadow_report(
        novel_id,
        chapter_number=chapter_number,
        evidence_limit=evidence_limit,
    )
    preview = build_prompt_assembly_preview(
        novel_id,
        chapter_number=context_shadow.target_chapter,
        evidence_limit=evidence_limit,
        readiness_limit=readiness_limit,
        min_audits=min_audits,
        min_chapters=min_chapters,
        min_avg_coverage=min_avg_coverage,
        min_min_coverage=min_min_coverage,
        max_total_warnings=max_total_warnings,
        max_token_ratio=max_token_ratio,
    )
    go_no_go = build_go_no_go_snapshot(
        novel_id,
        persist=False,
        limit=readiness_limit,
        min_audits=min_audits,
        min_chapters=min_chapters,
        min_avg_coverage=min_avg_coverage,
        min_min_coverage=min_min_coverage,
        max_total_warnings=max_total_warnings,
        max_token_ratio=max_token_ratio,
    )

    legacy_tokens = int(context_shadow.comparison.get("legacy_estimated_tokens") or 0)
    prompt_tokens = int(preview.summary.get("estimated_total_tokens") or 0)
    token_ratio = _ratio(prompt_tokens, legacy_tokens)
    section_count = int(preview.summary.get("section_count") or 0)
    evidence_ref_count = int(preview.summary.get("evidence_ref_count") or 0)
    blockers = list(preview.blockers) + [item for item in go_no_go.checklist if not item.get("passed")]
    warnings = list(preview.warnings)
    for warning in context_shadow.warnings:
        warnings.append({"code": "context_shadow.warning", "message": warning})

    safe_guards = (
        not context_shadow.content_included
        and not context_shadow.llm_calls
        and not context_shadow.default_generation_prompt_changed
        and not preview.content_included
        and not preview.llm_calls
        and not preview.default_generation_prompt_changed
        and not preview.enabled_for_generation
        and not go_no_go.content_included
        and not go_no_go.llm_calls
        and not go_no_go.default_generation_prompt_changed
        and not go_no_go.enabled_for_generation
    )
    checklist = [
        _item(
            "release_review_go_no_go",
            "Release-review go/no-go",
            go_no_go.ready,
            go_no_go.decision,
            {"failed_check_count": int(go_no_go.summary.get("failed_check_count") or 0)},
        ),
        _item(
            "prompt_preview",
            "Shadow prompt preview",
            preview.summary.get("status") == "preview_only" and section_count > 0,
            f"{section_count} sections / {prompt_tokens} tokens",
            {"status": preview.summary.get("status"), "section_count": section_count, "estimated_total_tokens": prompt_tokens},
        ),
        _item(
            "token_budget",
            "Token budget ratio",
            token_ratio <= max_token_ratio if legacy_tokens else prompt_tokens > 0,
            f"{token_ratio}/{max_token_ratio}",
            {"legacy_estimated_tokens": legacy_tokens, "prompt_estimated_total_tokens": prompt_tokens, "token_ratio": token_ratio},
        ),
        _item(
            "evidence_refs",
            "Evidence references",
            evidence_ref_count > 0,
            f"{evidence_ref_count} refs",
            {"evidence_ref_count": evidence_ref_count},
        ),
        _item(
            "warnings",
            "Warning budget",
            len(warnings) <= max_total_warnings,
            f"{len(warnings)}/{max_total_warnings} warnings",
            {"warning_count": len(warnings), "max_total_warnings": max_total_warnings},
        ),
        _item(
            "guards",
            "Safety guards",
            safe_guards,
            "no content, no LLM, default prompt unchanged, generation disabled",
            {
                "content_included": False,
                "llm_calls": False,
                "default_generation_prompt_changed": False,
                "enabled_for_generation": False,
            },
        ),
    ]
    ready = all(item["passed"] for item in checklist)
    decision = "ready_for_human_shadow_prompt_review" if ready else "no_go"
    thresholds = {
        "min_audits": int(min_audits),
        "min_chapters": int(min_chapters),
        "min_avg_coverage": float(min_avg_coverage),
        "min_min_coverage": float(min_min_coverage),
        "max_total_warnings": int(max_total_warnings),
        "max_token_ratio": float(max_token_ratio),
    }
    summary = {
        "context_shadow_audit_id": context_shadow.audit_id,
        "target_chapter": context_shadow.target_chapter,
        "legacy_estimated_tokens": legacy_tokens,
        "prompt_estimated_total_tokens": prompt_tokens,
        "token_ratio": token_ratio,
        "section_count": section_count,
        "evidence_ref_count": evidence_ref_count,
        "warning_count": len(warnings),
        "blocker_count": len(blockers),
        "failed_check_count": sum(1 for item in checklist if not item["passed"]),
        "prompt_status": preview.summary.get("status") or "",
        "go_no_go_decision": go_no_go.decision,
    }
    audit = NarrativeShadowPromptAudit(
        id=_audit_id(novel_id, context_shadow.target_chapter, decision, checklist, summary, thresholds),
        novel_id=novel_id,
        target_chapter=context_shadow.target_chapter,
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        enabled_for_generation=False,
        ready=ready,
        decision=decision,
        checklist=checklist,
        summary=summary,
        thresholds=thresholds,
        warnings=warnings,
        blockers=blockers,
    )
    if persist:
        _persist_audit(audit)
    return audit


def get_latest_shadow_prompt_audit(novel_id: str) -> NarrativeShadowPromptAudit | None:
    rows = fetch_all(
        """SELECT *
           FROM narrative_shadow_prompt_audits
           WHERE novel_id = ?
           ORDER BY created_at DESC, id DESC
           LIMIT 1""",
        (novel_id,),
    )
    if not rows:
        return None
    return _row_to_audit(rows[0])


def list_shadow_prompt_audits(novel_id: str, *, limit: int = 20) -> list[NarrativeShadowPromptAudit]:
    bounded_limit = max(1, min(int(limit or 20), 100))
    rows = fetch_all(
        """SELECT *
           FROM narrative_shadow_prompt_audits
           WHERE novel_id = ?
           ORDER BY created_at DESC, id DESC
           LIMIT ?""",
        (novel_id, bounded_limit),
    )
    return [_row_to_audit(row) for row in rows]


def build_shadow_prompt_audit_trend(novel_id: str, *, limit: int = 50) -> NarrativeShadowPromptAuditTrend:
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")
    audits = list_shadow_prompt_audits(novel_id, limit=limit)
    ratios = [float(audit.summary.get("token_ratio") or 0) for audit in audits]
    warning_counts = [int(audit.summary.get("warning_count") or 0) for audit in audits]
    target_chapters = {audit.target_chapter for audit in audits}
    summary = {
        "ready_count": sum(1 for audit in audits if audit.ready),
        "no_go_count": sum(1 for audit in audits if not audit.ready),
        "avg_token_ratio": round(mean(ratios), 3) if ratios else 0,
        "max_warning_count": max(warning_counts) if warning_counts else 0,
        "latest_decision": audits[0].decision if audits else "",
        "latest_ready": audits[0].ready if audits else False,
    }
    return NarrativeShadowPromptAuditTrend(
        novel_id=novel_id,
        content_included=False,
        audit_count=len(audits),
        chapter_count=len(target_chapters),
        summary=summary,
        recent_audits=audits,
    )


def export_shadow_prompt_audit(audit: NarrativeShadowPromptAudit, *, format: str = "json") -> dict:
    fmt = (format or "json").lower()
    payload = {
        "audit": audit.model_dump(),
        "content_included": False,
        "llm_calls": False,
        "default_generation_prompt_changed": False,
        "enabled_for_generation": False,
    }
    if fmt == "json":
        return {
            "format": "json",
            "filename": f"narrative-shadow-prompt-audit-{audit.novel_id}-{audit.id}.json",
            "content_type": "application/json; charset=utf-8",
            "content": _json_dump(payload),
            "content_included": False,
        }
    if fmt == "md" or fmt == "markdown":
        return {
            "format": "markdown",
            "filename": f"narrative-shadow-prompt-audit-{audit.novel_id}-{audit.id}.md",
            "content_type": "text/markdown; charset=utf-8",
            "content": _audit_markdown(audit),
            "content_included": False,
        }
    raise ValueError("unsupported export format")


def _audit_id(
    novel_id: str,
    target_chapter: int,
    decision: str,
    checklist: list[dict],
    summary: dict,
    thresholds: dict,
) -> str:
    raw = _json_dump(
        {
            "novel_id": novel_id,
            "target_chapter": target_chapter,
            "decision": decision,
            "checklist": checklist,
            "summary": summary,
            "thresholds": thresholds,
        }
    ).encode("utf-8")
    return f"nspa_{hashlib.sha1(raw).hexdigest()[:24]}"


def _persist_audit(audit: NarrativeShadowPromptAudit) -> None:
    report = {
        "id": audit.id,
        "novel_id": audit.novel_id,
        "target_chapter": audit.target_chapter,
        "decision": audit.decision,
        "ready": audit.ready,
        "summary": audit.summary,
        "thresholds": audit.thresholds,
        "checklist": audit.checklist,
        "warnings": audit.warnings,
        "blockers": audit.blockers,
        "content_included": False,
        "llm_calls": False,
        "default_generation_prompt_changed": False,
        "enabled_for_generation": False,
    }
    execute_query(
        """INSERT OR REPLACE INTO narrative_shadow_prompt_audits
           (id, novel_id, target_chapter, decision, ready,
            legacy_estimated_tokens, prompt_estimated_total_tokens, token_ratio,
            section_count, evidence_ref_count, warning_count, blocker_count,
            checklist_json, summary_json, thresholds_json, report_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            audit.id,
            audit.novel_id,
            audit.target_chapter,
            audit.decision,
            1 if audit.ready else 0,
            int(audit.summary.get("legacy_estimated_tokens") or 0),
            int(audit.summary.get("prompt_estimated_total_tokens") or 0),
            float(audit.summary.get("token_ratio") or 0),
            int(audit.summary.get("section_count") or 0),
            int(audit.summary.get("evidence_ref_count") or 0),
            int(audit.summary.get("warning_count") or 0),
            int(audit.summary.get("blocker_count") or 0),
            _json_dump(audit.checklist),
            _json_dump(audit.summary),
            _json_dump(audit.thresholds),
            _json_dump(report),
        ),
    )


def _row_to_audit(row: dict) -> NarrativeShadowPromptAudit:
    report = _safe_json(row.get("report_json"), {})
    return NarrativeShadowPromptAudit(
        id=row.get("id") or "",
        novel_id=row.get("novel_id") or "",
        target_chapter=int(row.get("target_chapter") or 0),
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        enabled_for_generation=False,
        ready=bool(row.get("ready")),
        decision=row.get("decision") or "no_go",
        checklist=_safe_json(row.get("checklist_json"), []),
        summary=_safe_json(row.get("summary_json"), {}),
        thresholds=_safe_json(row.get("thresholds_json"), {}),
        warnings=report.get("warnings") or [],
        blockers=report.get("blockers") or [],
        created_at=row.get("created_at") or "",
    )


def _audit_markdown(audit: NarrativeShadowPromptAudit) -> str:
    lines = [
        "# Narrative OS Shadow Prompt Audit",
        "",
        f"- Audit ID: `{audit.id}`",
        f"- Novel ID: `{audit.novel_id}`",
        f"- Target chapter: `{audit.target_chapter}`",
        f"- Decision: `{audit.decision}`",
        f"- Ready: `{str(audit.ready).lower()}`",
        f"- Created at: `{audit.created_at or 'not persisted'}`",
        "- Content included: `false`",
        "- LLM calls: `false`",
        "- Default generation prompt changed: `false`",
        "- Enabled for generation: `false`",
        "",
        "## Summary",
        "",
    ]
    for key, value in sorted(audit.summary.items()):
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Checklist", ""])
    for item in audit.checklist:
        status = "PASS" if item.get("passed") else "FAIL"
        label = item.get("label") or item.get("code") or "item"
        detail = item.get("detail") or ""
        lines.append(f"- `{status}` {label}: {detail}")
    lines.extend(["", "## Thresholds", ""])
    for key, value in sorted(audit.thresholds.items()):
        lines.append(f"- {key}: `{value}`")
    lines.extend([
        "",
        "This report is metadata-only. It does not include manuscript text, full evidence text, prompt text, provider payloads, API keys, tokens, secrets, database files, or logs.",
    ])
    return "\n".join(lines)
