"""Run local-only readiness checks before a self-use live writing trial.

The checker never reads API key files, environment variables, databases, exports,
or screenshots. It only validates that the metadata-only trial documents and
guardrail scripts are present and that a dry-run report remains safe.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.live_minimax_e2e_check import main as live_e2e_main
from scripts.self_use_trial_plan import build_plan, command_for_plan, render_plan
from scripts.self_use_audit import DEFAULT_DOC_FILES, DEFAULT_SCRIPT_FILES, build_report
from scripts.self_use_trial_report_check import check_report_file
from scripts.self_use_trial_report_from_json import write_markdown_report


REQUIRED_FILES = [
    "SELF_USE_ACCEPTANCE.md",
    "SELF_USE_RUNBOOK.md",
    "SELF_USE_TRIAL_REPORT_TEMPLATE.md",
    "scripts/self_use_trial_plan.py",
    "scripts/self_use_trial_report_check.py",
    "scripts/self_use_trial_report_from_json.py",
    "scripts/self_use_live_trial.py",
    "scripts/live_minimax_e2e_check.py",
]

IGNORED_SAMPLE_PATHS = [
    ".env",
    ".env.local",
    "data/novel_writer.db",
    "data/novel_writer.db-wal",
    "backups/self-use.db",
    "generation_reports/live.json",
    "exports/real-novel.txt",
    "downloads/real-novel.txt",
    ".tmp/self-use-live-trial.json",
]

DEFAULT_PLAN_CHAPTERS = 3
DEFAULT_PLAN_CHAPTER_LENGTH = 1000
DEFAULT_PLAN_EXPORT_FORMATS = ("json", "txt")
STRICT_REQUIRED_CHECKS = {
    "required_files",
    "report_template",
    "audit_summary",
    "trial_plan",
    "dry_run_report",
    "report_conversion",
    "ignored_paths",
}
STRICT_REQUIRED_CHECKS_COUNT = len(STRICT_REQUIRED_CHECKS)


@dataclass(frozen=True)
class ReadinessCheck:
    name: str
    passed: bool
    detail: str


def _build_default_plan():
    return build_plan(
        chapters=DEFAULT_PLAN_CHAPTERS,
        chapter_length=DEFAULT_PLAN_CHAPTER_LENGTH,
        export_formats=list(DEFAULT_PLAN_EXPORT_FORMATS),
    )


def _contains_fragment(text: str, fragment: str) -> bool:
    return (
        fragment in text
        or fragment.replace("\\", "/") in text
        or fragment.replace("/", "\\") in text
    )


def _build_dry_run_args(plan, report_path: Path) -> list[str]:
    return [
        "--chapters",
        str(plan.chapters),
        "--chapter-length",
        str(plan.chapter_length),
        "--breakpoint-chapters",
        ",".join(str(item) for item in plan.breakpoint_chapters),
        "--export-formats",
        ",".join(plan.export_formats),
        "--report-output",
        str(report_path),
        "--max-chapters",
        str(plan.max_chapters),
        "--max-estimated-tokens",
        str(plan.max_estimated_tokens),
        "--dry-run",
    ]


def _run_dry_run_report(plan, report_path: Path) -> dict:
    argv = _build_dry_run_args(plan, report_path)
    with contextlib.redirect_stdout(io.StringIO()):
        exit_code = live_e2e_main(argv)

    if exit_code != 0:
        raise RuntimeError(f"dry-run exit code {exit_code}")
    if not report_path.is_file():
        raise FileNotFoundError(f"dry-run report was not written: {report_path}")

    try:
        return json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"dry-run report is not valid JSON: {report_path}") from exc


def check_required_files(root: Path) -> ReadinessCheck:
    missing = [path for path in REQUIRED_FILES if not (root / path).is_file()]
    if missing:
        return ReadinessCheck("required_files", False, "missing: " + ", ".join(missing))
    return ReadinessCheck("required_files", True, f"{len(REQUIRED_FILES)} files present")


def check_report_template(root: Path) -> ReadinessCheck:
    template = root / "SELF_USE_TRIAL_REPORT_TEMPLATE.md"
    issues = check_report_file(template)
    if issues:
        codes = ", ".join(issue.code for issue in issues)
        return ReadinessCheck("report_template", False, codes)
    return ReadinessCheck("report_template", True, "metadata-only template passed")


def check_trial_plan() -> ReadinessCheck:
    plan = _build_default_plan()
    rendered = render_plan(plan)
    dry_run_command = command_for_plan(plan, dry_run=True)
    live_command = command_for_plan(plan, dry_run=False)

    required_fragments = [
        "自用真实写作小样本执行计划",
        "预计 total tokens",
        "live_minimax_e2e_check.py",
        "self_use_trial_report_check.py",
    ]
    missing = [fragment for fragment in required_fragments if not _contains_fragment(rendered, fragment)]
    if missing:
        return ReadinessCheck("trial_plan", False, "missing fragments: " + ", ".join(missing))
    if "--dry-run" not in dry_run_command or "--dry-run" in live_command:
        return ReadinessCheck("trial_plan", False, "dry-run/live command separation failed")
    if plan.token_budget["estimated_total_tokens"] > plan.max_estimated_tokens:
        return ReadinessCheck("trial_plan", False, "default token budget exceeds guardrail")
    return ReadinessCheck(
        "trial_plan",
        True,
        f"{plan.chapters} chapters, {plan.token_budget['estimated_total_tokens']} estimated tokens",
    )


def check_dry_run_report(root: Path) -> ReadinessCheck:
    plan = _build_default_plan()
    tmp_parent = root / ".tmp"
    tmp_parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="self_use_readiness_", dir=tmp_parent) as tmp_dir:
        report_path = Path(tmp_dir) / "dry-run.json"
        try:
            data = _run_dry_run_report(plan, report_path)
        except Exception as exc:
            return ReadinessCheck("dry_run_report", False, str(exc))
        if data.get("llm_calls") is not False:
            return ReadinessCheck("dry_run_report", False, "llm_calls is not false")
        if data.get("content_included") is not False:
            return ReadinessCheck("dry_run_report", False, "content_included is not false")
        if data.get("chapters") != plan.chapters:
            return ReadinessCheck("dry_run_report", False, "unexpected chapter count")
    return ReadinessCheck("dry_run_report", True, "dry-run report is metadata-only")


def check_report_conversion(root: Path) -> ReadinessCheck:
    plan = _build_default_plan()
    tmp_parent = root / ".tmp"
    tmp_parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="self_use_report_conversion_", dir=tmp_parent) as tmp_dir:
        json_path = Path(tmp_dir) / "dry-run.json"
        markdown_path = Path(tmp_dir) / "dry-run.md"
        try:
            data = _run_dry_run_report(plan, json_path)
        except Exception as exc:
            return ReadinessCheck("report_conversion", False, str(exc))
        write_markdown_report(data, markdown_path)
        issues = check_report_file(markdown_path)
        if issues:
            codes = ", ".join(issue.code for issue in issues)
            return ReadinessCheck("report_conversion", False, codes)
    return ReadinessCheck("report_conversion", True, "dry-run JSON converts to safe Markdown")


def check_audit_summary(root: Path) -> ReadinessCheck:
    report = build_report(root, DEFAULT_DOC_FILES, DEFAULT_SCRIPT_FILES, strict=True)
    summary = report.get("summary", {})
    fail_count = int(summary.get("fail_count", 1))
    total = int(summary.get("total", 0))
    pass_count = int(summary.get("pass_count", 0))
    if fail_count != 0:
        failures = [f"{item['name']}: {item['details']}" for item in report["checks"] if item["status"] == "FAIL"]
        return ReadinessCheck(
            "audit_summary",
            False,
            f"fail_count={fail_count}/{total} " + "; ".join(failures[:3]),
        )
    return ReadinessCheck("audit_summary", True, f"{pass_count}/{total} checks passed")

def check_ignored_paths(root: Path) -> ReadinessCheck:
    missing: list[str] = []
    for sample_path in IGNORED_SAMPLE_PATHS:
        try:
            result = subprocess.run(
                ["git", "check-ignore", "--quiet", sample_path],
                cwd=root,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            return ReadinessCheck("ignored_paths", False, "git 命令不可用，无法检查 .gitignore 规则")
        if result.returncode != 0:
            missing.append(sample_path)
    if missing:
        return ReadinessCheck("ignored_paths", False, "not ignored: " + ", ".join(missing))
    return ReadinessCheck("ignored_paths", True, f"{len(IGNORED_SAMPLE_PATHS)} sample paths ignored")


def validate_strict_checks(results: list[ReadinessCheck]) -> ReadinessCheck | None:
    if not results:
        return ReadinessCheck("strict", False, "no checks executed")

    status_by_name = {item.name: item for item in results}
    missing = sorted(STRICT_REQUIRED_CHECKS - status_by_name.keys())
    if missing:
        return ReadinessCheck(
            "strict",
            False,
            f"missing strict checks ({STRICT_REQUIRED_CHECKS_COUNT - len(missing)}/{STRICT_REQUIRED_CHECKS_COUNT}): "
            + ", ".join(missing),
        )

    failed = [item for item in STRICT_REQUIRED_CHECKS if not status_by_name[item].passed]
    if failed:
        return ReadinessCheck(
            "strict",
            False,
            f"strict checks failed ({STRICT_REQUIRED_CHECKS_COUNT - len(failed)}/{STRICT_REQUIRED_CHECKS_COUNT}): "
            + ", ".join(sorted(failed)),
        )

    return ReadinessCheck(
        "strict",
        True,
        f"strict checks passed ({STRICT_REQUIRED_CHECKS_COUNT}/{STRICT_REQUIRED_CHECKS_COUNT})",
    )


def run_checks(root: Path = ROOT) -> list[ReadinessCheck]:
    return [
        check_required_files(root),
        check_report_template(root),
        check_audit_summary(root),
        check_trial_plan(),
        check_dry_run_report(root),
        check_report_conversion(root),
        check_ignored_paths(root),
    ]


def render_results(results: list[ReadinessCheck]) -> str:
    lines = ["# 自用真实验收准备检查", ""]
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        lines.append(f"- {status} {result.name}: {result.detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local-only self-use readiness checks.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--json-output",
        type=Path,
        default=None,
    )
    parser.add_argument(
        "--no-json",
        action="store_true",
        help="Do not write JSON readiness report",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Require strict readiness checks to pass.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    results = run_checks(root)
    if args.strict:
        strict_check = validate_strict_checks(results)
        results.append(strict_check)
    if not args.no_json:
        json_path = (args.json_output or (root / ".tmp" / "self_use_readiness_report.json")).expanduser()
        summary = {
            "total": len(results),
            "pass_count": sum(1 for result in results if result.passed),
            "fail_count": sum(1 for result in results if not result.passed),
            "strict_required_checks_count": STRICT_REQUIRED_CHECKS_COUNT,
        }
        if not json_path.parent.exists():
            json_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root),
            "summary": summary,
            "checks": [asdict(result) for result in results],
        }
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(render_results(results))
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
