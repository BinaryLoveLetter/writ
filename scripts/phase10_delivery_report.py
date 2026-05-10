"""Build a Phase 10 delivery handoff report.

The report is metadata-only. It can read live drill JSON, deterministic
publish-readiness results, manual review planning data, calibration summaries,
and production config checks, but it never exports manuscript content or
provider secrets.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.production_config_check import (  # noqa: E402
    BLOCKER,
    WARN,
    run_checks,
    summarize,
)
from web.api.services.publish_calibration import (  # noqa: E402
    build_calibration_report,
    build_manual_review_plan,
)
from web.api.services.publish_readiness import evaluate_novel_publish_readiness  # noqa: E402


SAFE_LIVE_KEYS = {
    "dry_run",
    "generated_at",
    "profile",
    "novel_id",
    "task_id",
    "chapters",
    "chapter_length",
    "max_failures",
    "breakpoint_chapters",
    "resume_count",
    "export_formats",
    "readiness_passed",
    "readiness_score",
    "llm_calls",
    "content_included",
}
SAFE_TOKEN_KEYS = {
    "estimated_words",
    "estimated_prompt_tokens",
    "estimated_completion_tokens",
    "estimated_total_tokens",
    "estimated_writing_calls",
    "estimated_monitoring_calls",
}
SAFE_EXPORT_KEYS = {"total_chapters", "total_words", "content_chars", "format"}


def build_delivery_report(
    *,
    novel_id: str | None = None,
    live_report_path: Path | None = None,
    root: Path | None = None,
    include_production_check: bool = True,
    production_env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Build a metadata-only delivery report."""

    root = (root or ROOT).resolve()
    live_trial = _safe_live_trial(live_report_path) if live_report_path else None
    if not novel_id and live_trial:
        novel_id = live_trial.get("novel_id") or None

    publish_gate = _build_publish_gate(novel_id)
    production = _build_production_section(root, production_env) if include_production_check else None
    risks = _build_risks(live_trial, publish_gate, production)
    actions = _build_actions(risks, publish_gate)

    blockers = sum(1 for item in risks if item["level"] == "blocker")
    warnings = sum(1 for item in risks if item["level"] == "warning")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "phase": "Phase 10",
        "content_included": False,
        "llm_calls": False,
        "novel_id": novel_id,
        "live_trial": live_trial,
        "publish_gate": publish_gate,
        "production": production,
        "status": {
            "private_handoff_ready": blockers == 0,
            "public_release_ready": blockers == 0 and warnings == 0,
            "blockers": blockers,
            "warnings": warnings,
        },
        "risks": risks,
        "actions": actions,
    }


def format_delivery_report(report: dict[str, Any]) -> str:
    """Render the delivery report as concise text."""

    status = report.get("status", {})
    lines = [
        "Phase 10 delivery handoff report",
        f"Generated: {report.get('generated_at')}",
        "Content included: no",
        "LLM calls by this report: no",
        f"Private handoff ready: {'yes' if status.get('private_handoff_ready') else 'no'}",
        f"Public release ready: {'yes' if status.get('public_release_ready') else 'no'}",
        f"Blockers: {status.get('blockers', 0)}  Warnings: {status.get('warnings', 0)}",
    ]

    live = report.get("live_trial") or {}
    if live:
        exports = live.get("exports") or {}
        lines.extend(
            [
                "",
                "Live trial:",
                f"- profile: {live.get('profile')}",
                f"- chapters: {live.get('chapters')}  resume_count: {live.get('resume_count')}",
                f"- readiness: {live.get('readiness_score')} passed={live.get('readiness_passed')}",
                f"- content_included: {live.get('content_included')}",
                f"- exports: {', '.join(sorted(exports)) if exports else 'none'}",
            ]
        )

    publish = report.get("publish_gate") or {}
    if publish:
        readiness = publish.get("readiness") or {}
        manual = publish.get("manual_review") or {}
        calibration = publish.get("calibration") or {}
        summary = readiness.get("summary") or {}
        lines.extend(
            [
                "",
                "Publish gate:",
                f"- novel: {readiness.get('novel_title') or publish.get('novel_id')}",
                f"- score: {readiness.get('score')} passed={readiness.get('passed')}",
                f"- blockers: {summary.get('blockers', 0)} warnings: {summary.get('warnings', 0)}",
                f"- manual samples: {(manual.get('summary') or {}).get('sample_count', 0)}",
                f"- calibration records: {calibration.get('total_records', 0)}",
            ]
        )

    production = report.get("production")
    if production:
        summary = production.get("summary") or {}
        lines.extend(
            [
                "",
                "Production preflight:",
                f"- blockers: {summary.get('blockers', 0)} warnings: {summary.get('warnings', 0)} total: {summary.get('total', 0)}",
            ]
        )

    risks = report.get("risks") or []
    if risks:
        lines.extend(["", "Risks:"])
        for item in risks:
            lines.append(f"- [{item['level']}] {item['code']}: {item['message']}")
            if item.get("action"):
                lines.append(f"  action: {item['action']}")

    actions = report.get("actions") or []
    if actions:
        lines.extend(["", "Actions:"])
        for item in actions:
            lines.append(f"- {item}")
    return "\n".join(lines)


def _safe_live_trial(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    safe = {key: raw.get(key) for key in SAFE_LIVE_KEYS if key in raw}
    token_budget = raw.get("token_budget")
    if isinstance(token_budget, dict):
        safe["token_budget"] = {key: token_budget.get(key) for key in SAFE_TOKEN_KEYS if key in token_budget}
    exports = raw.get("exports")
    if isinstance(exports, dict):
        safe["exports"] = {
            str(name): {key: value.get(key) for key in SAFE_EXPORT_KEYS if key in value}
            for name, value in exports.items()
            if isinstance(value, dict)
        }
    return safe


def _build_publish_gate(novel_id: str | None) -> dict[str, Any] | None:
    if not novel_id:
        return None

    readiness = evaluate_novel_publish_readiness(novel_id)
    if any(issue.get("code") == "novel.not_found" for issue in readiness.get("issues", [])):
        return {
            "novel_id": novel_id,
            "found": False,
            "readiness": _safe_readiness(readiness),
            "manual_review": None,
            "calibration": None,
        }

    manual_review = build_manual_review_plan(novel_id, readiness)
    calibration = build_calibration_report(novel_id)
    return {
        "novel_id": novel_id,
        "found": True,
        "readiness": _safe_readiness(readiness),
        "manual_review": _safe_manual_review(manual_review),
        "calibration": _safe_calibration(calibration),
    }


def _safe_readiness(readiness: dict[str, Any]) -> dict[str, Any]:
    return {
        "passed": bool(readiness.get("passed")),
        "score": readiness.get("score", 0),
        "novel_id": readiness.get("novel_id"),
        "novel_title": readiness.get("novel_title") or "",
        "summary": readiness.get("summary") or {},
        "issues": [
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "chapter_number": issue.get("chapter_number"),
                "message": issue.get("message", ""),
                "suggestion": issue.get("suggestion", ""),
            }
            for issue in readiness.get("issues", []) or []
        ],
    }


def _safe_manual_review(plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "llm_calls": False,
        "content_included": False,
        "recommended_verdict": plan.get("recommended_verdict"),
        "recommended_tags": plan.get("recommended_tags") or [],
        "summary": plan.get("summary") or {},
        "sample_chapters": [
            {
                "chapter_number": item.get("chapter_number"),
                "title": item.get("title") or "",
                "word_count": item.get("word_count") or 0,
                "reasons": item.get("reasons") or [],
            }
            for item in plan.get("sample_chapters", []) or []
        ],
    }


def _safe_calibration(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "generated_at": report.get("generated_at"),
        "novel_id": report.get("novel_id"),
        "total_records": report.get("total_records", 0),
        "verdict_counts": report.get("verdict_counts") or {},
        "tag_counts": report.get("tag_counts") or {},
        "agreement": report.get("agreement") or {},
        "score_delta_avg": report.get("score_delta_avg", 0),
        "threshold_advice": report.get("threshold_advice") or [],
        "content_included": False,
    }


def _build_production_section(root: Path, env: Mapping[str, str] | None) -> dict[str, Any]:
    checks = run_checks(root, env=env)
    return {
        "summary": summarize(checks),
        "checks": [
            {
                "id": item.id,
                "status": item.status,
                "message": item.message,
                "action": item.action,
                "safe_detail": item.safe_detail,
            }
            for item in checks
        ],
    }


def _build_risks(
    live_trial: dict[str, Any] | None,
    publish_gate: dict[str, Any] | None,
    production: dict[str, Any] | None,
) -> list[dict[str, str]]:
    risks: list[dict[str, str]] = []
    if not live_trial:
        risks.append(_risk("warning", "phase10.live_trial_missing", "No live trial report was attached.", "Run the medium live drill or pass --live-report."))
    else:
        if live_trial.get("content_included") is not False:
            risks.append(_risk("blocker", "phase10.live_report_content", "Live trial report is not marked metadata-only.", "Regenerate the report without manuscript content."))
        if live_trial.get("readiness_passed") is False:
            risks.append(_risk("blocker", "phase10.live_readiness_failed", "Live trial publish gate did not pass.", "Fix publish-readiness blockers before handoff."))
        if int(live_trial.get("resume_count") or 0) < 1:
            risks.append(_risk("warning", "phase10.resume_not_exercised", "Live trial did not exercise resume recovery.", "Run at least one cancel/resume drill before release."))

    if not publish_gate:
        risks.append(_risk("warning", "publish.novel_missing", "No novel id was supplied for publish gate checks.", "Pass --novel-id or include novel_id in the live report."))
    elif not publish_gate.get("found"):
        risks.append(_risk("blocker", "publish.novel_not_found", "The selected novel id does not exist in the current database.", "Use the database that contains the release candidate novel."))
    else:
        readiness = publish_gate.get("readiness") or {}
        summary = readiness.get("summary") or {}
        if not readiness.get("passed"):
            risks.append(_risk("blocker", "publish.readiness_failed", "Publish-readiness gate has blockers.", "Fix blocker issues before export or release."))
        if int(summary.get("warnings") or 0) > 0:
            risks.append(_risk("warning", "publish.readiness_warnings", f"Publish-readiness gate has {summary.get('warnings')} warnings.", "Record manual review/calibration and resolve high-impact warnings."))
        manual_summary = (publish_gate.get("manual_review") or {}).get("summary") or {}
        calibration = publish_gate.get("calibration") or {}
        if manual_summary.get("calibration_required") and int(calibration.get("total_records") or 0) == 0:
            risks.append(_risk("warning", "publish.calibration_missing", "Manual calibration is recommended but no calibration record exists.", "Save a metadata-only calibration record from the Web panel."))

    if production:
        for item in production.get("checks", []):
            if item.get("status") == BLOCKER:
                risks.append(_risk("blocker", item.get("id", "production.blocker"), item.get("message", ""), item.get("action", "")))
            elif item.get("status") == WARN:
                risks.append(_risk("warning", item.get("id", "production.warning"), item.get("message", ""), item.get("action", "")))
    return risks


def _risk(level: str, code: str, message: str, action: str = "") -> dict[str, str]:
    return {"level": level, "code": code, "message": message, "action": action}


def _build_actions(risks: list[dict[str, str]], publish_gate: dict[str, Any] | None) -> list[str]:
    actions = [item["action"] for item in risks if item.get("action")]
    if publish_gate and publish_gate.get("found"):
        actions.append("Run `scripts/publish_readiness_check.py --novel-id <novel_id>` before every gated export.")
        actions.append("Keep screenshots, live reports, and generated exports under `.tmp/` or another ignored path.")
    seen: set[str] = set()
    unique: list[str] = []
    for action in actions:
        if action and action not in seen:
            seen.add(action)
            unique.append(action)
    return unique


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a metadata-only Phase 10 delivery report.")
    parser.add_argument("--novel-id", help="Novel id for publish gate and calibration checks.")
    parser.add_argument("--live-report", type=Path, help="Stats-only live drill JSON report.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--output", type=Path, help="Optional output file.")
    parser.add_argument("--skip-production-check", action="store_true", help="Skip production config checks.")
    parser.add_argument("--no-fail", action="store_true", help="Exit 0 even when blockers are present.")
    args = parser.parse_args(argv)

    report = build_delivery_report(
        novel_id=args.novel_id,
        live_report_path=args.live_report,
        root=args.root,
        include_production_check=not args.skip_production_check,
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.json else format_delivery_report(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    if args.no_fail:
        return 0
    return 0 if report["status"]["private_handoff_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
