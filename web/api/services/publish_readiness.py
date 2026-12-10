"""Offline publish-readiness gate for generated novels.

The checks in this module are deterministic and do not call an LLM. They are
intended for the final local gate before export or manual review.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from web.api.routes.novels import _compute_novel_health_data
from web.api.services.anti_slop import AntiSlopChecker, GENRE_SLOP_OVERRIDES
from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_result_contract import (
    audit_contracts_for_chapters,
    fetch_chapter_result_contracts,
)
from web.api.services.manuscript_integrity_audit import audit_manuscript_integrity
from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
from web.database import fetch_all, fetch_one


BLOCKER = "blocker"
WARNING = "warning"
INFO = "info"


@dataclass(frozen=True)
class ReadinessOptions:
    min_progress_pct: float = 100.0
    min_overall_health: float = 70.0
    min_chapter_word_ratio: float = 0.7
    max_avg_slop_score: float = 8.0
    max_chapter_slop_score: float = 15.0
    require_self_checks: bool = False


def describe_readiness_thresholds(options: ReadinessOptions | None = None) -> dict[str, Any]:
    """Describe the deterministic publish gate thresholds for calibration."""

    options = options or ReadinessOptions()
    defaults = ReadinessOptions()
    return {
        "llm_calls": False,
        "thresholds": [
            _threshold(
                "min_progress_pct",
                options.min_progress_pct,
                defaults.min_progress_pct,
                "percent",
                BLOCKER,
                "progress.incomplete",
                "Minimum manuscript completion percentage required for the gate.",
            ),
            _threshold(
                "min_overall_health",
                options.min_overall_health,
                defaults.min_overall_health,
                "score",
                BLOCKER,
                "health.low_overall",
                "Minimum project health score from the local health dashboard.",
            ),
            _threshold(
                "min_chapter_word_ratio",
                options.min_chapter_word_ratio,
                defaults.min_chapter_word_ratio,
                "ratio",
                BLOCKER,
                "chapter.low_word_count",
                "Minimum chapter length as a ratio of the novel's target chapter length.",
            ),
            _threshold(
                "max_avg_slop_score",
                options.max_avg_slop_score,
                defaults.max_avg_slop_score,
                "score",
                BLOCKER,
                "novel.high_avg_slop_score",
                "Maximum average anti-slop score across written chapters.",
            ),
            _threshold(
                "max_chapter_slop_score",
                options.max_chapter_slop_score,
                defaults.max_chapter_slop_score,
                "score",
                BLOCKER,
                "chapter.high_slop_score",
                "Maximum anti-slop score allowed for a single chapter.",
            ),
            _threshold(
                "require_self_checks",
                options.require_self_checks,
                defaults.require_self_checks,
                "boolean",
                BLOCKER if options.require_self_checks else WARNING,
                "self_checks.incomplete",
                "Whether every written chapter must have saved self-check results.",
            ),
        ],
        "fixed_checks": [
            _fixed_check("novel.not_found", BLOCKER, "Selected novel id must exist."),
            _fixed_check("chapters.none", BLOCKER, "At least one written chapter must exist."),
            _fixed_check("characters.none", BLOCKER, "Character records must exist for consistency checks."),
            _fixed_check("chapters.missing_numbers", BLOCKER, "Required chapter numbers cannot be missing."),
            _fixed_check("chapters.duplicate_numbers", BLOCKER, "Chapter numbers cannot be duplicated."),
            _fixed_check("manuscript.duplicate_title", BLOCKER, "Chapter titles cannot repeat exactly."),
            _fixed_check("manuscript.repeated_title_core", BLOCKER, "Chapter title core words cannot be reused across many chapters."),
            _fixed_check("manuscript.duplicate_content", BLOCKER, "Chapter content cannot be duplicated."),
            _fixed_check("manuscript.repeated_paragraph", BLOCKER, "Paragraphs cannot be reused across chapters."),
            _fixed_check("manuscript.near_duplicate_chapter", BLOCKER, "Adjacent chapters cannot be near-duplicates."),
            _fixed_check("manuscript.low_progress_signal", BLOCKER, "Long chapters must show an event result or state change."),
            _fixed_check("manuscript.repeated_phrase_burst", BLOCKER, "A chapter cannot be dominated by repeated short phrases."),
            _fixed_check("manuscript.low_adjacent_event_novelty", BLOCKER, "Adjacent chapters must add enough new event information."),
            _fixed_check("chapter_contract.missing_core_fields", BLOCKER, "Every written chapter must have goal, conflict, state change, and hook fields."),
            _fixed_check("chapter_contract.missing_secondary_fields", WARNING, "Every written chapter should have new information and cost/consequence fields."),
            _fixed_check("chapter_contract.missing_record", WARNING, "Written chapters should persist a chapter result contract record."),
            _fixed_check("chapter_contract.plan_missing_core_fields", BLOCKER, "Every locked chapter plan must have goal, conflict, state change, and hook fields."),
            _fixed_check("chapter_contract.plan_missing_secondary_fields", WARNING, "Every locked chapter plan should have new information and cost/consequence fields."),
            _fixed_check("chapter_contract.plan_missing_record", WARNING, "Written chapters with outlines should persist a pre-write chapter contract."),
            _fixed_check("chapter_contract.outline_misaligned", BLOCKER, "A chapter result cannot drift far from its saved outline intent."),
            _fixed_check("chapter_contract.outline_weak_alignment", WARNING, "A chapter result should preserve enough specific outline intent terms."),
            _fixed_check("rhythm.low_hook_rate", WARNING, "Hook rate below 60% should be reviewed."),
            _fixed_check("rhythm.low_conflict_rate", WARNING, "Conflict rate below 40% should be reviewed."),
            _fixed_check("outlines.missing_for_written", WARNING, "Written chapters should have outline records."),
            _fixed_check("self_checks.low_score", BLOCKER, "Saved self-check score must meet the novel quality preset."),
            _fixed_check("chapter.audit.*", "mixed", "Rule-based chapter audit findings may block or warn."),
        ],
        "scoring": {
            "base_score": 100,
            "blocker_penalty": 18,
            "warning_penalty": 4,
            "pass_condition": "zero blockers",
        },
        "calibration_notes": [
            "Keep min_progress_pct at 100 for final publish gates; lower it only for partial reviews.",
            "Calibrate thresholds with complete manuscripts and record any changes with the acceptance notes.",
            "Treat this gate as deterministic preflight; final prose quality still needs sample-based review.",
        ],
    }


def evaluate_novel_publish_readiness(
    novel_id: str,
    options: ReadinessOptions | None = None,
) -> dict[str, Any]:
    """Evaluate whether a novel is ready for export/publishing review."""

    options = options or ReadinessOptions()
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        return _result(
            novel_id=novel_id,
            novel_title="",
            passed=False,
            score=0,
            summary={},
            issues=[
                _issue(
                    "novel.not_found",
                    BLOCKER,
                    f"Novel does not exist: {novel_id}",
                    "Create or select an existing novel before running the gate.",
                )
            ],
        )

    chapters = fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    outlines = fetch_all(
        "SELECT * FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    characters = fetch_all(
        "SELECT * FROM characters WHERE novel_id = ? ORDER BY created_at",
        (novel_id,),
    )
    self_checks = fetch_all(
        "SELECT * FROM chapter_self_checks WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    result_contracts = fetch_chapter_result_contracts(novel_id) if chapters else []

    issues: list[dict[str, Any]] = []
    if not chapters:
        issues.append(
            _issue(
                "chapters.none",
                BLOCKER,
                "No written chapters were found.",
                "Generate at least one chapter before checking publish readiness.",
            )
        )

    if not characters:
        issues.append(
            _issue(
                "characters.none",
                BLOCKER,
                "No character records were found.",
                "Create core character records so consistency checks have a source of truth.",
            )
        )

    health = _compute_novel_health_data(novel_id, novel).get("data", {})
    progress = health.get("progress", {})
    rhythm = health.get("rhythm", {})
    target_chapters = int(novel.get("target_chapters") or progress.get("total_target") or len(chapters) or 0)
    written_count = int(progress.get("written_chapters") or len(chapters))
    progress_pct = float(progress.get("progress_pct") or 0)

    if progress_pct < options.min_progress_pct:
        issues.append(
            _issue(
                "progress.incomplete",
                BLOCKER,
                f"Progress is {progress_pct:.1f}%, below required {options.min_progress_pct:.1f}%.",
                "Finish the remaining chapters or lower --min-progress for a partial review.",
            )
        )

    missing_chapters = _missing_chapter_numbers(chapters, target_chapters, options.min_progress_pct)
    if missing_chapters:
        issues.append(
            _issue(
                "chapters.missing_numbers",
                BLOCKER,
                "Chapter numbers are missing: " + ", ".join(str(n) for n in missing_chapters[:20]),
                "Regenerate or manually add the missing chapters before export.",
            )
        )

    duplicate_chapters = _duplicate_chapter_numbers(chapters)
    if duplicate_chapters:
        issues.append(
            _issue(
                "chapters.duplicate_numbers",
                BLOCKER,
                "Duplicate chapter numbers found: " + ", ".join(str(n) for n in duplicate_chapters),
                "Reorder or merge duplicate chapters before export.",
            )
        )

    integrity_report = audit_manuscript_integrity(chapters) if chapters else {
        "summary": {"blocker_count": 0, "warning_count": 0},
        "issues": [],
    }
    for integrity_issue in integrity_report.get("issues", []):
        issues.append(
            _issue(
                str(integrity_issue.get("code") or "manuscript.integrity"),
                str(integrity_issue.get("severity") or BLOCKER),
                str(integrity_issue.get("message") or "Manuscript integrity issue."),
                str(integrity_issue.get("suggestion") or "Review repeated manuscript structure."),
                chapter_number=integrity_issue.get("chapter_number"),
                evidence=str(integrity_issue.get("evidence") or ""),
            )
        )

    contract_report = audit_contracts_for_chapters(chapters, result_contracts, outlines) if chapters else {
        "summary": {"blocker_count": 0, "warning_count": 0},
        "issues": [],
    }
    for contract_issue in contract_report.get("issues", []):
        issues.append(
            _issue(
                str(contract_issue.get("code") or "chapter_contract.audit"),
                str(contract_issue.get("severity") or WARNING),
                str(contract_issue.get("message") or "Chapter result contract issue."),
                str(contract_issue.get("suggestion") or "Review the chapter result contract."),
                chapter_number=contract_issue.get("chapter_number"),
                evidence=contract_issue.get("evidence", ""),
            )
        )

    overall_health = float(health.get("overall_health") or 0)
    if overall_health < options.min_overall_health:
        issues.append(
            _issue(
                "health.low_overall",
                BLOCKER,
                f"Overall health is {overall_health:.1f}, below required {options.min_overall_health:.1f}.",
                "Review health details for word count, rhythm, foreshadowing, and character activity.",
            )
        )

    hook_rate = float(rhythm.get("hook_rate") or 0)
    conflict_rate = float(rhythm.get("conflict_rate") or 0)
    if chapters and hook_rate < 60:
        issues.append(
            _issue(
                "rhythm.low_hook_rate",
                WARNING,
                f"Hook rate is {hook_rate:.1f}%; target is at least 60%.",
                "Strengthen chapter endings with unresolved questions, reversals, or new threats.",
            )
        )
    if chapters and conflict_rate < 40:
        issues.append(
            _issue(
                "rhythm.low_conflict_rate",
                WARNING,
                f"Conflict rate is {conflict_rate:.1f}%; target is at least 40%.",
                "Add concrete opposition, stakes, or reversals to quiet chapters.",
            )
        )

    outline_numbers = {int(o.get("chapter_number") or 0) for o in outlines}
    chapter_numbers = {int(c.get("chapter_number") or 0) for c in chapters}
    missing_outlines = sorted(n for n in chapter_numbers if n > 0 and n not in outline_numbers)
    if missing_outlines:
        issues.append(
            _issue(
                "outlines.missing_for_written",
                WARNING,
                "Written chapters without outlines: " + ", ".join(str(n) for n in missing_outlines[:20]),
                "Add outline records so future regeneration and review have planning context.",
            )
        )

    context = _build_audit_context(novel, characters)
    genre = novel.get("genre") or ""
    target_words = int(novel.get("chapter_length") or 0)
    min_chapter_words = int(target_words * options.min_chapter_word_ratio) if target_words else 0
    slop_scores: list[float] = []
    checker = AntiSlopChecker(genre=genre)

    for chapter in chapters:
        chapter_number = int(chapter.get("chapter_number") or 0)
        content = chapter.get("content") or ""
        word_count = int(chapter.get("word_count") or len(content))

        if not content.strip():
            issues.append(
                _issue(
                    "chapter.empty_content",
                    BLOCKER,
                    f"Chapter {chapter_number} has no content.",
                    "Regenerate or manually write this chapter.",
                    chapter_number=chapter_number,
                )
            )
            continue

        if min_chapter_words and word_count < min_chapter_words:
            issues.append(
                _issue(
                    "chapter.low_word_count",
                    BLOCKER,
                    f"Chapter {chapter_number} has {word_count} words, below required {min_chapter_words}.",
                    "Expand the chapter or lower the target chapter length before export.",
                    chapter_number=chapter_number,
                )
            )

        slop_score = checker.get_slop_score(content)
        slop_scores.append(slop_score)
        if slop_score > options.max_chapter_slop_score:
            issues.append(
                _issue(
                    "chapter.high_slop_score",
                    BLOCKER,
                    f"Chapter {chapter_number} slop score is {slop_score:.1f}, above {options.max_chapter_slop_score:.1f}.",
                    "Run anti-slop revision on this chapter before export.",
                    chapter_number=chapter_number,
                )
            )

        for audit_issue in ChapterGenerationEngine._rule_based_audit(content, context):
            severity = BLOCKER if audit_issue.get("severity") == "critical" else WARNING
            issues.append(
                _issue(
                    f"chapter.audit.{audit_issue.get('type', 'unknown')}",
                    severity,
                    f"Chapter {chapter_number}: {audit_issue.get('description', 'Rule audit issue')}",
                    "Fix the audit finding before publishing." if severity == BLOCKER else "Review this warning during editing.",
                    chapter_number=chapter_number,
                    evidence=audit_issue.get("evidence", ""),
                )
            )

    avg_slop_score = round(sum(slop_scores) / max(len(slop_scores), 1), 1) if slop_scores else 0.0
    if slop_scores and avg_slop_score > options.max_avg_slop_score:
        issues.append(
            _issue(
                "novel.high_avg_slop_score",
                BLOCKER,
                f"Average slop score is {avg_slop_score:.1f}, above {options.max_avg_slop_score:.1f}.",
                "Run anti-slop cleanup across the whole manuscript.",
            )
        )

    _add_self_check_issues(issues, self_checks, written_count, options, novel)

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    score = max(0, min(100, int(round(100 - blocker_count * 18 - warning_count * 4))))
    summary = {
        "target_chapters": target_chapters,
        "written_chapters": written_count,
        "progress_pct": progress_pct,
        "overall_health": overall_health,
        "hook_rate": hook_rate,
        "conflict_rate": conflict_rate,
        "outline_count": len(outlines),
        "character_count": len(characters),
        "self_check_count": len(self_checks),
        "avg_slop_score": avg_slop_score,
        "manuscript_integrity_blockers": int(
            (integrity_report.get("summary") or {}).get("blocker_count") or 0
        ),
        "manuscript_integrity_warnings": int(
            (integrity_report.get("summary") or {}).get("warning_count") or 0
        ),
        "chapter_result_contract_blockers": int(
            (contract_report.get("summary") or {}).get("blocker_count") or 0
        ),
        "chapter_result_contract_warnings": int(
            (contract_report.get("summary") or {}).get("warning_count") or 0
        ),
        "chapter_result_contract_count": len(result_contracts),
        "chapter_plan_contract_count": int(
            (contract_report.get("summary") or {}).get("plan_checked") or 0
        ),
        "chapter_plan_contract_missing": int(
            (contract_report.get("summary") or {}).get("plan_missing_records") or 0
        ),
        "blockers": blocker_count,
        "warnings": warning_count,
    }

    return _result(
        novel_id=novel_id,
        novel_title=novel.get("title") or "",
        passed=blocker_count == 0,
        score=score,
        summary=summary,
        issues=issues,
    )


def format_readiness_report(result: dict[str, Any]) -> str:
    """Return a concise human-readable readiness report."""

    status = "PASS" if result.get("passed") else "FAIL"
    lines = [
        f"Publish readiness: {status}",
        f"Novel: {result.get('novel_title') or result.get('novel_id')}",
        f"Score: {result.get('score', 0)}/100",
        "",
        "Summary:",
    ]
    for key, value in result.get("summary", {}).items():
        lines.append(f"- {key}: {value}")

    issues = result.get("issues", [])
    if not issues:
        lines.append("")
        lines.append("No blocking or warning issues found.")
        return "\n".join(lines)

    lines.append("")
    lines.append("Issues:")
    for issue in issues:
        chapter = f" ch.{issue['chapter_number']}" if issue.get("chapter_number") else ""
        evidence = f" evidence={issue['evidence']}" if issue.get("evidence") else ""
        lines.append(f"- [{issue['severity']}] {issue['code']}{chapter}: {issue['message']}{evidence}")
        lines.append(f"  suggestion: {issue['suggestion']}")
    return "\n".join(lines)


def format_threshold_report(description: dict[str, Any]) -> str:
    """Return a readable threshold guide for the publish-readiness gate."""

    lines = [
        "Publish readiness threshold guide",
        f"LLM calls: {'yes' if description.get('llm_calls') else 'no'}",
        "",
        "Thresholds:",
    ]
    for item in description.get("thresholds", []):
        lines.append(
            f"- {item['name']}: {item['value']} {item['unit']} "
            f"(default {item['default']}, {item['severity']}, {item['issue_code']})"
        )
        lines.append(f"  meaning: {item['meaning']}")

    lines.append("")
    lines.append("Fixed checks:")
    for item in description.get("fixed_checks", []):
        lines.append(f"- [{item['severity']}] {item['issue_code']}: {item['meaning']}")

    scoring = description.get("scoring", {})
    lines.extend(
        [
            "",
            "Scoring:",
            f"- base_score: {scoring.get('base_score')}",
            f"- blocker_penalty: {scoring.get('blocker_penalty')}",
            f"- warning_penalty: {scoring.get('warning_penalty')}",
            f"- pass_condition: {scoring.get('pass_condition')}",
            "",
            "Calibration notes:",
        ]
    )
    for note in description.get("calibration_notes", []):
        lines.append(f"- {note}")
    return "\n".join(lines)


def _add_self_check_issues(
    issues: list[dict[str, Any]],
    self_checks: list[dict[str, Any]],
    written_count: int,
    options: ReadinessOptions,
    novel: dict[str, Any],
) -> None:
    if written_count <= 0:
        return

    coverage = len(self_checks) / written_count * 100
    if options.require_self_checks and coverage < 100:
        issues.append(
            _issue(
                "self_checks.incomplete",
                BLOCKER,
                f"Self-check coverage is {coverage:.1f}%, below required 100%.",
                "Run or save self-check results for every written chapter.",
            )
        )
    elif coverage < 100:
        issues.append(
            _issue(
                "self_checks.incomplete",
                WARNING,
                f"Self-check coverage is {coverage:.1f}%; unchecked chapters remain.",
                "Run self-checks before the final manual review.",
            )
        )

    threshold_name = novel.get("quality_threshold") or "标准模式"
    preset = QUALITY_THRESHOLD_PRESETS.get(threshold_name, QUALITY_THRESHOLD_PRESETS["标准模式"])
    min_quality_score = float(preset["min_overall_score"])

    for row in self_checks:
        raw = row.get("check_result") or ""
        if not raw:
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            issues.append(
                _issue(
                    "self_checks.invalid_json",
                    WARNING,
                    f"Chapter {row.get('chapter_number')} self-check result is not valid JSON.",
                    "Regenerate or repair the self-check record.",
                    chapter_number=row.get("chapter_number"),
                )
            )
            continue

        score = payload.get("overall_score")
        if score is not None and float(score) < min_quality_score:
            issues.append(
                _issue(
                    "self_checks.low_score",
                    BLOCKER,
                    f"Chapter {row.get('chapter_number')} self-check score is {float(score):.1f}, below {min_quality_score:.1f}.",
                    "Revise the chapter and rerun self-check.",
                    chapter_number=row.get("chapter_number"),
                )
            )


def _missing_chapter_numbers(
    chapters: list[dict[str, Any]],
    target_chapters: int,
    min_progress_pct: float,
) -> list[int]:
    if not chapters:
        return []
    existing = {int(ch.get("chapter_number") or 0) for ch in chapters}
    upper_bound = target_chapters if min_progress_pct >= 100 and target_chapters else max(existing)
    return [n for n in range(1, upper_bound + 1) if n not in existing]


def _duplicate_chapter_numbers(chapters: list[dict[str, Any]]) -> list[int]:
    seen: set[int] = set()
    duplicates: set[int] = set()
    for chapter in chapters:
        number = int(chapter.get("chapter_number") or 0)
        if number in seen:
            duplicates.add(number)
        seen.add(number)
    return sorted(n for n in duplicates if n > 0)


def _build_audit_context(novel: dict[str, Any], characters: list[dict[str, Any]]) -> dict[str, Any]:
    normalized_characters = []
    for character in characters:
        item = dict(character)
        role = item.get("role") or ""
        item["is_protagonist"] = role in {"protagonist", "主角"}
        item.setdefault("status", "活跃")
        normalized_characters.append(item)

    genre = novel.get("genre") or ""
    genre_override = GENRE_SLOP_OVERRIDES.get(genre, {})
    return {
        "novel": novel,
        "truth_files": {"character_matrix": {"characters": normalized_characters}},
        "genre_profile": {"taboo": genre_override.get("extra_banned", [])},
        "characters": normalized_characters,
    }


def _result(
    *,
    novel_id: str,
    novel_title: str,
    passed: bool,
    score: int,
    summary: dict[str, Any],
    issues: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "passed": passed,
        "score": score,
        "novel_id": novel_id,
        "novel_title": novel_title,
        "summary": summary,
        "issues": issues,
    }


def _issue(
    code: str,
    severity: str,
    message: str,
    suggestion: str,
    *,
    chapter_number: int | None = None,
    evidence: str = "",
) -> dict[str, Any]:
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "suggestion": suggestion,
        "chapter_number": chapter_number,
        "evidence": evidence,
    }


def _threshold(
    name: str,
    value: Any,
    default: Any,
    unit: str,
    severity: str,
    issue_code: str,
    meaning: str,
) -> dict[str, Any]:
    return {
        "name": name,
        "value": value,
        "default": default,
        "unit": unit,
        "severity": severity,
        "issue_code": issue_code,
        "meaning": meaning,
    }


def _fixed_check(issue_code: str, severity: str, meaning: str) -> dict[str, str]:
    return {
        "issue_code": issue_code,
        "severity": severity,
        "meaning": meaning,
    }
