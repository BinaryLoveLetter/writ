"""Create a metadata-only plan for a self-use live writing trial.

This script does not call the backend or any LLM provider. It prepares a
reviewable command plan for the existing live drill so the real provider call
is deliberate and budget-gated.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.live_minimax_e2e_check import (  # noqa: E402
    DRILL_PROFILES,
    estimate_token_budget,
    parse_export_formats,
    parse_int_csv,
    resolve_breakpoints,
    validate_cost_guards,
)


@dataclass(frozen=True)
class SelfUseTrialPlan:
    root_url: str
    profile: str
    chapters: int
    chapter_length: int
    breakpoint_chapters: list[int]
    export_formats: list[str]
    report_output: Path
    max_chapters: int
    max_estimated_tokens: int
    max_failures: int
    chapter_timeout_seconds: int
    token_budget: dict[str, int]


def build_plan(
    *,
    root_url: str = "http://127.0.0.1:8000",
    profile: str = "small",
    chapters: int | None = None,
    chapter_length: int | None = None,
    breakpoint_count: int | None = None,
    breakpoint_chapters: list[int] | None = None,
    export_formats: list[str] | None = None,
    report_output: Path | None = None,
    max_chapters: int = 5,
    max_estimated_tokens: int = 30000,
    max_failures: int = 1,
    chapter_timeout_seconds: int = 600,
    allow_large: bool = False,
) -> SelfUseTrialPlan:
    if profile not in DRILL_PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    if chapter_timeout_seconds < 60 or chapter_timeout_seconds > 3600:
        raise ValueError("chapter_timeout_seconds must be between 60 and 3600.")

    defaults = DRILL_PROFILES[profile]
    resolved_chapters = chapters if chapters is not None else defaults["chapters"]
    resolved_chapter_length = (
        chapter_length if chapter_length is not None else defaults["chapter_length"]
    )
    resolved_breakpoint_count = (
        breakpoint_count
        if breakpoint_count is not None
        else int(defaults["breakpoint_count"])
    )
    resolved_breakpoints = resolve_breakpoints(
        resolved_chapters,
        resolved_breakpoint_count,
        breakpoint_chapters,
    )
    resolved_formats = export_formats or ["json", "txt"]
    token_budget = estimate_token_budget(resolved_chapters, resolved_chapter_length)
    validate_cost_guards(
        chapters=resolved_chapters,
        estimated_tokens=token_budget["estimated_total_tokens"],
        max_chapters=max_chapters,
        max_estimated_tokens=max_estimated_tokens,
        allow_large=allow_large,
    )

    if report_output is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_output = ROOT / ".tmp" / f"self-use-live-trial-{stamp}.json"

    return SelfUseTrialPlan(
        root_url=root_url,
        profile=profile,
        chapters=resolved_chapters,
        chapter_length=resolved_chapter_length,
        breakpoint_chapters=resolved_breakpoints,
        export_formats=resolved_formats,
        report_output=report_output,
        max_chapters=max_chapters,
        max_estimated_tokens=max_estimated_tokens,
        max_failures=max_failures,
        chapter_timeout_seconds=chapter_timeout_seconds,
        token_budget=token_budget,
    )


def command_for_plan(plan: SelfUseTrialPlan, *, dry_run: bool) -> str:
    args = [
        ".venv\\Scripts\\python.exe",
        "scripts\\live_minimax_e2e_check.py",
        "--root-url",
        plan.root_url,
        "--profile",
        plan.profile,
        "--chapters",
        str(plan.chapters),
        "--chapter-length",
        str(plan.chapter_length),
        "--breakpoint-chapters",
        ",".join(str(item) for item in plan.breakpoint_chapters),
        "--export-formats",
        ",".join(plan.export_formats),
        "--report-output",
        str(plan.report_output),
        "--max-chapters",
        str(plan.max_chapters),
        "--max-estimated-tokens",
        str(plan.max_estimated_tokens),
        "--max-failures",
        str(plan.max_failures),
        "--chapter-timeout-seconds",
        str(plan.chapter_timeout_seconds),
    ]
    if dry_run:
        args.append("--dry-run")
    return " ".join(_quote_arg(arg) for arg in args)


def render_plan(plan: SelfUseTrialPlan) -> str:
    dry_run_command = command_for_plan(plan, dry_run=True)
    live_command = command_for_plan(plan, dry_run=False)
    checker_command = (
        ".venv\\Scripts\\python.exe scripts\\self_use_trial_report_check.py "
        "SELF_USE_TRIAL_REPORT_TEMPLATE.md"
    )
    return "\n".join(
        [
            "# 自用真实写作小样本执行计划",
            "",
            "本计划不调用真实 LLM。复制真实执行命令前，先确认本地 API Key、模型、余额和预算。",
            "",
            "## 配置",
            "",
            f"- 后端地址: `{plan.root_url}`",
            f"- profile: `{plan.profile}`",
            f"- 目标章节数: `{plan.chapters}`",
            f"- 目标单章字数: `{plan.chapter_length}`",
            f"- 断点章节: `{','.join(str(item) for item in plan.breakpoint_chapters) or '无'}`",
            f"- 导出格式: `{','.join(plan.export_formats)}`",
            f"- JSON 报告路径: `{plan.report_output}`",
            f"- 单章超时: `{plan.chapter_timeout_seconds}` 秒",
            f"- 最大失败章节数: `{plan.max_failures}`",
            "",
            "## 预算估算",
            "",
            f"- 预计字数: `{plan.token_budget['estimated_words']}`",
            f"- 预计 prompt tokens: `{plan.token_budget['estimated_prompt_tokens']}`",
            f"- 预计 completion tokens: `{plan.token_budget['estimated_completion_tokens']}`",
            f"- 预计 total tokens: `{plan.token_budget['estimated_total_tokens']}`",
            f"- 预计写作调用: `{plan.token_budget['estimated_writing_calls']}`",
            f"- 预计监控调用: `{plan.token_budget['estimated_monitoring_calls']}`",
            "",
            "## 先跑 dry-run",
            "",
            "```powershell",
            dry_run_command,
            "```",
            "",
            "## 确认后再跑真实调用",
            "",
            "```powershell",
            live_command,
            "```",
            "",
            "## 报告入库前检查",
            "",
            "```powershell",
            checker_command,
            "```",
            "",
            "## 记录规则",
            "",
            "- 只把结果转写到 `SELF_USE_TRIAL_REPORT_TEMPLATE.md` 的 metadata 字段。",
            "- 不粘贴章节正文、prompt、真实 API Key、token、cookie 或私有路径。",
            "- 如果出现 P0/P1 问题，先修问题再扩大章节数。",
            "",
        ]
    )


def _quote_arg(value: str) -> str:
    if not value:
        return '""'
    if any(char.isspace() for char in value):
        return f'"{value}"'
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create a safe self-use live writing trial plan."
    )
    parser.add_argument("--root-url", default="http://127.0.0.1:8000")
    parser.add_argument("--profile", choices=sorted(DRILL_PROFILES), default="small")
    parser.add_argument("--chapters", type=int)
    parser.add_argument("--chapter-length", type=int)
    parser.add_argument("--breakpoint-count", type=int)
    parser.add_argument("--breakpoint-chapters", default="")
    parser.add_argument("--export-formats", default="json,txt")
    parser.add_argument("--report-output", type=Path)
    parser.add_argument("--max-chapters", type=int, default=5)
    parser.add_argument("--max-estimated-tokens", type=int, default=30000)
    parser.add_argument("--max-failures", type=int, default=1)
    parser.add_argument("--chapter-timeout-seconds", type=int, default=600)
    parser.add_argument("--allow-large", action="store_true")
    parser.add_argument("--output", type=Path, help="Optional Markdown plan output path.")
    args = parser.parse_args(argv)

    plan = build_plan(
        root_url=args.root_url,
        profile=args.profile,
        chapters=args.chapters,
        chapter_length=args.chapter_length,
        breakpoint_count=args.breakpoint_count,
        breakpoint_chapters=parse_int_csv(args.breakpoint_chapters),
        export_formats=parse_export_formats(args.export_formats),
        report_output=args.report_output,
        max_chapters=args.max_chapters,
        max_estimated_tokens=args.max_estimated_tokens,
        max_failures=args.max_failures,
        chapter_timeout_seconds=args.chapter_timeout_seconds,
        allow_large=args.allow_large,
    )
    rendered = render_plan(plan)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Plan written: {args.output}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
