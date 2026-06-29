"""Orchestrate a guarded self-use live writing trial.

Default mode is dry-run only. Real provider calls require both --execute-live and
--confirm-live-cost so the cost-bearing step is explicit.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.self_use_readiness_check import render_results, run_checks  # noqa: E402
from scripts.self_use_trial_report_check import check_report_file, format_issues  # noqa: E402
from scripts.self_use_trial_report_from_json import load_json_report, write_markdown_report  # noqa: E402


@dataclass(frozen=True)
class TrialConfig:
    root_url: str
    chapters: int
    chapter_length: int
    breakpoint_chapters: str
    export_formats: str
    report_json: Path
    report_markdown: Path
    max_chapters: int
    max_estimated_tokens: int
    max_failures: int
    chapter_timeout_seconds: int
    long_serial_mode: bool
    skip_health_check: bool
    execute_live: bool
    confirm_live_cost: bool


def build_live_command(config: TrialConfig) -> list[str]:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "live_minimax_e2e_check.py"),
        "--root-url",
        config.root_url,
        "--profile",
        "small",
        "--chapters",
        str(config.chapters),
        "--chapter-length",
        str(config.chapter_length),
        "--breakpoint-chapters",
        config.breakpoint_chapters,
        "--export-formats",
        config.export_formats,
        "--report-output",
        str(config.report_json),
        "--max-chapters",
        str(config.max_chapters),
        "--max-estimated-tokens",
        str(config.max_estimated_tokens),
        "--max-failures",
        str(config.max_failures),
        "--chapter-timeout-seconds",
        str(config.chapter_timeout_seconds),
    ]
    if config.long_serial_mode:
        command.append("--long-serial-mode")
    if config.skip_health_check:
        command.append("--skip-health-check")
    if not config.execute_live:
        command.append("--dry-run")
    return command


def validate_live_confirmation(config: TrialConfig) -> None:
    if config.execute_live and not config.confirm_live_cost:
        raise ValueError("真实调用必须同时传入 --confirm-live-cost。")


def run_trial(config: TrialConfig) -> int:
    validate_live_confirmation(config)

    readiness = run_checks(ROOT)
    print(render_results(readiness))
    if not all(item.passed for item in readiness):
        print("自用准备检查未通过，停止执行。", file=sys.stderr)
        return 1

    mode = "LIVE" if config.execute_live else "DRY-RUN"
    print(f"\n# 执行模式: {mode}")
    result = subprocess.run(build_live_command(config), cwd=ROOT, check=False)
    if result.returncode != 0:
        return result.returncode

    data = load_json_report(config.report_json)
    write_markdown_report(data, config.report_markdown)
    issues = check_report_file(config.report_markdown)
    print(format_issues(config.report_markdown, issues))
    return 1 if issues else 0


def parse_args(argv: list[str] | None = None) -> TrialConfig:
    parser = argparse.ArgumentParser(description="Run a guarded self-use live writing trial.")
    parser.add_argument("--root-url", default="http://127.0.0.1:8000")
    parser.add_argument("--chapters", type=int, default=3)
    parser.add_argument("--chapter-length", type=int, default=1000)
    parser.add_argument("--breakpoint-chapters", default="1")
    parser.add_argument("--export-formats", default="json,txt")
    parser.add_argument("--report-json", type=Path, default=ROOT / ".tmp" / "self-use-live-trial.json")
    parser.add_argument("--report-markdown", type=Path, default=ROOT / ".tmp" / "self-use-live-trial.md")
    parser.add_argument("--max-chapters", type=int, default=5)
    parser.add_argument("--max-estimated-tokens", type=int, default=30000)
    parser.add_argument("--max-failures", type=int, default=1)
    parser.add_argument("--chapter-timeout-seconds", type=int, default=600)
    parser.add_argument("--long-serial-mode", action="store_true")
    parser.add_argument("--skip-health-check", action="store_true")
    parser.add_argument("--execute-live", action="store_true")
    parser.add_argument("--confirm-live-cost", action="store_true")
    args = parser.parse_args(argv)
    return TrialConfig(
        root_url=args.root_url,
        chapters=args.chapters,
        chapter_length=args.chapter_length,
        breakpoint_chapters=args.breakpoint_chapters,
        export_formats=args.export_formats,
        report_json=args.report_json,
        report_markdown=args.report_markdown,
        max_chapters=args.max_chapters,
        max_estimated_tokens=args.max_estimated_tokens,
        max_failures=args.max_failures,
        chapter_timeout_seconds=args.chapter_timeout_seconds,
        long_serial_mode=args.long_serial_mode,
        skip_health_check=args.skip_health_check,
        execute_live=args.execute_live,
        confirm_live_cost=args.confirm_live_cost,
    )


def main(argv: list[str] | None = None) -> int:
    try:
        config = parse_args(argv)
        return run_trial(config)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
