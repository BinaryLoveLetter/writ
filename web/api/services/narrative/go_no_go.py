"""Metadata-only go/no-go snapshots for Narrative OS release review."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from web.database import execute_query, fetch_all, fetch_one

from .contracts import NarrativeGoNoGoSnapshot
from .prompt_preview import build_prompt_assembly_preview
from .shadow_audit_store import build_shadow_audit_trend, evaluate_context_pack_readiness


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _safe_json(value: str, fallback: Any):
    try:
        return json.loads(value or "")
    except (json.JSONDecodeError, TypeError):
        return fallback


def _percent(value: float) -> float:
    return round(float(value or 0), 3)


def _threshold(thresholds: dict, key: str, fallback: float) -> float:
    value = thresholds.get(key)
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _item(code: str, label: str, passed: bool, detail: str, metrics: dict | None = None) -> dict:
    return {
        "code": code,
        "label": label,
        "passed": bool(passed),
        "detail": detail,
        "metrics": metrics or {},
    }


def build_go_no_go_snapshot(
    novel_id: str,
    *,
    persist: bool = False,
    limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> NarrativeGoNoGoSnapshot:
    readiness = evaluate_context_pack_readiness(
        novel_id,
        limit=limit,
        min_audits=min_audits,
        min_chapters=min_chapters,
        min_avg_coverage=min_avg_coverage,
        min_min_coverage=min_min_coverage,
        max_total_warnings=max_total_warnings,
        max_token_ratio=max_token_ratio,
    )
    trend = build_shadow_audit_trend(novel_id, limit=limit)
    preview = build_prompt_assembly_preview(
        novel_id,
        readiness_limit=limit,
        min_audits=min_audits,
        min_chapters=min_chapters,
        min_avg_coverage=min_avg_coverage,
        min_min_coverage=min_min_coverage,
        max_total_warnings=max_total_warnings,
        max_token_ratio=max_token_ratio,
    )
    thresholds = dict(readiness.thresholds)
    audit_count = int(trend.audit_count or 0)
    chapter_count = int(trend.chapter_count or 0)
    avg_coverage = _percent(trend.summary.get("avg_evidence_coverage") or 0)
    min_required_audits = int(_threshold(thresholds, "min_audits", 3))
    min_required_chapters = int(_threshold(thresholds, "min_chapters", 3))
    min_required_coverage = _threshold(thresholds, "min_avg_coverage", 0.5)
    prompt_sections = int(preview.summary.get("section_count") or 0)
    prompt_status = preview.summary.get("status") or ""
    safe_guards = (
        not readiness.content_included
        and not trend.content_included
        and not preview.content_included
        and not preview.llm_calls
        and not preview.default_generation_prompt_changed
        and not preview.enabled_for_generation
    )
    checklist = [
        _item(
            "readiness",
            "Context-pack readiness",
            readiness.ready and not readiness.blockers,
            readiness.decision,
            {"blocker_count": len(readiness.blockers), "warning_count": len(readiness.warnings)},
        ),
        _item(
            "audit_count",
            "Audit sample count",
            audit_count >= min_required_audits,
            f"{audit_count}/{min_required_audits} audit",
            {"actual": audit_count, "required": min_required_audits},
        ),
        _item(
            "chapter_count",
            "Chapter coverage",
            chapter_count >= min_required_chapters,
            f"{chapter_count}/{min_required_chapters} chapters",
            {"actual": chapter_count, "required": min_required_chapters},
        ),
        _item(
            "coverage",
            "Average evidence coverage",
            avg_coverage >= min_required_coverage,
            f"{avg_coverage}/{min_required_coverage}",
            {"actual": avg_coverage, "required": min_required_coverage},
        ),
        _item(
            "prompt_preview",
            "Prompt preview metadata",
            prompt_status == "preview_only" and prompt_sections > 0 and not preview.enabled_for_generation,
            f"{prompt_sections} sections / {preview.summary.get('estimated_total_tokens') or 0} tokens",
            {
                "status": prompt_status,
                "section_count": prompt_sections,
                "estimated_total_tokens": int(preview.summary.get("estimated_total_tokens") or 0),
            },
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
    decision = "go_for_shadow_prompt_review" if ready else "no_go"
    summary = {
        "readiness_decision": readiness.decision,
        "audit_count": audit_count,
        "chapter_count": chapter_count,
        "avg_evidence_coverage": avg_coverage,
        "prompt_status": prompt_status,
        "prompt_section_count": prompt_sections,
        "prompt_estimated_total_tokens": int(preview.summary.get("estimated_total_tokens") or 0),
        "failed_check_count": sum(1 for item in checklist if not item["passed"]),
    }
    snapshot_id = _snapshot_id(novel_id, decision, checklist, summary, thresholds)
    snapshot = NarrativeGoNoGoSnapshot(
        id=snapshot_id,
        novel_id=novel_id,
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        enabled_for_generation=False,
        ready=ready,
        decision=decision,
        checklist=checklist,
        summary=summary,
        thresholds=thresholds,
    )
    if persist:
        execute_query(
            """INSERT OR REPLACE INTO narrative_go_no_go_snapshots
               (id, novel_id, decision, ready, checklist_json, summary_json, thresholds_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                snapshot.id,
                snapshot.novel_id,
                snapshot.decision,
                1 if snapshot.ready else 0,
                _json_dump(snapshot.checklist),
                _json_dump(snapshot.summary),
                _json_dump(snapshot.thresholds),
            ),
        )
    return snapshot


def list_go_no_go_snapshots(novel_id: str, *, limit: int = 20) -> list[NarrativeGoNoGoSnapshot]:
    bounded_limit = max(1, min(int(limit or 20), 100))
    rows = fetch_all(
        """SELECT *
           FROM narrative_go_no_go_snapshots
           WHERE novel_id = ?
           ORDER BY created_at DESC, id DESC
           LIMIT ?""",
        (novel_id, bounded_limit),
    )
    return [_row_to_snapshot(row) for row in rows]


def get_latest_go_no_go_snapshot(novel_id: str) -> NarrativeGoNoGoSnapshot | None:
    rows = fetch_all(
        """SELECT *
           FROM narrative_go_no_go_snapshots
           WHERE novel_id = ?
           ORDER BY created_at DESC, id DESC
           LIMIT 1""",
        (novel_id,),
    )
    if not rows:
        return None
    return _row_to_snapshot(rows[0])


def export_go_no_go_snapshot(snapshot: NarrativeGoNoGoSnapshot, *, format: str = "json") -> dict:
    fmt = (format or "json").lower()
    payload = {
        "snapshot": snapshot.model_dump(),
        "content_included": False,
        "llm_calls": False,
        "default_generation_prompt_changed": False,
        "enabled_for_generation": False,
    }
    if fmt == "json":
        return {
            "format": "json",
            "filename": f"narrative-go-no-go-{snapshot.novel_id}-{snapshot.id}.json",
            "content_type": "application/json; charset=utf-8",
            "content": _json_dump(payload),
            "content_included": False,
        }
    if fmt == "md" or fmt == "markdown":
        return {
            "format": "markdown",
            "filename": f"narrative-go-no-go-{snapshot.novel_id}-{snapshot.id}.md",
            "content_type": "text/markdown; charset=utf-8",
            "content": _snapshot_markdown(snapshot),
            "content_included": False,
        }
    raise ValueError("unsupported export format")


def _snapshot_id(
    novel_id: str,
    decision: str,
    checklist: list[dict],
    summary: dict,
    thresholds: dict,
) -> str:
    raw = _json_dump(
        {
            "novel_id": novel_id,
            "decision": decision,
            "checklist": checklist,
            "summary": summary,
            "thresholds": thresholds,
        }
    ).encode("utf-8")
    return f"ngng_{hashlib.sha1(raw).hexdigest()[:24]}"


def _snapshot_markdown(snapshot: NarrativeGoNoGoSnapshot) -> str:
    lines = [
        "# Narrative OS Go/No-Go Snapshot",
        "",
        f"- Snapshot ID: `{snapshot.id}`",
        f"- Novel ID: `{snapshot.novel_id}`",
        f"- Decision: `{snapshot.decision}`",
        f"- Ready: `{str(snapshot.ready).lower()}`",
        f"- Created at: `{snapshot.created_at or 'not persisted'}`",
        "- Content included: `false`",
        "- LLM calls: `false`",
        "- Default generation prompt changed: `false`",
        "- Enabled for generation: `false`",
        "",
        "## Summary",
        "",
    ]
    for key, value in sorted(snapshot.summary.items()):
        lines.append(f"- {key}: `{value}`")
    lines.extend(["", "## Checklist", ""])
    for item in snapshot.checklist:
        status = "PASS" if item.get("passed") else "FAIL"
        label = item.get("label") or item.get("code") or "item"
        detail = item.get("detail") or ""
        lines.append(f"- `{status}` {label}: {detail}")
    lines.extend(["", "## Thresholds", ""])
    for key, value in sorted(snapshot.thresholds.items()):
        lines.append(f"- {key}: `{value}`")
    lines.extend([
        "",
        "This report is metadata-only. It does not include manuscript text, full evidence text, prompt text, provider payloads, API keys, tokens, secrets, database files, or logs.",
    ])
    return "\n".join(lines)


def _row_to_snapshot(row: dict) -> NarrativeGoNoGoSnapshot:
    return NarrativeGoNoGoSnapshot(
        id=row.get("id") or "",
        novel_id=row.get("novel_id") or "",
        content_included=False,
        llm_calls=False,
        default_generation_prompt_changed=False,
        enabled_for_generation=False,
        ready=bool(row.get("ready")),
        decision=row.get("decision") or "no_go",
        checklist=_safe_json(row.get("checklist_json"), []),
        summary=_safe_json(row.get("summary_json"), {}),
        thresholds=_safe_json(row.get("thresholds_json"), {}),
        created_at=row.get("created_at") or "",
    )
