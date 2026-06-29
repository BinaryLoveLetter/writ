"""Validate self-use trial reports before they are kept in the repository.

The checker is intentionally conservative: it validates metadata-only report
shape and rejects key-shaped secrets or manuscript-evidence fields. It never
reads local API key files, databases, exports, or screenshots.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


REQUIRED_HEADINGS = [
    "## 基本信息",
    "## 运行前检查",
    "## 小样本配置",
    "## 执行结果",
    "## 问题清单",
    "## 收工安全检查",
]

SENSITIVE_TEXT_RE = re.compile(
    r"(?<![A-Za-z0-9_])("
    r"sk-[A-Za-z0-9_-]{20,}|"
    r"AIza[0-9A-Za-z_-]{20,}|"
    r"xox[baprs]-[0-9A-Za-z-]{10,}|"
    r"ghp_[0-9A-Za-z]{20,}|"
    r"github_pat_[0-9A-Za-z_]{20,}|"
    r"Bearer\s+[A-Za-z0-9._-]{20,}"
    r")",
    re.IGNORECASE,
)

FORBIDDEN_FIELD_RE = re.compile(
    r"\b(evidence_text|chapter_content|manuscript_content|prompt_text|"
    r"raw_prompt|raw_response|api_key_value|auth_token_value)\b",
    re.IGNORECASE,
)

CONTENT_INCLUDED_TRUE_RE = re.compile(
    r"(\|\s*正文是否写入本报告\s*\|\s*true\s*\|"
    r"|\|\s*content_included\s*\|\s*true\s*\|"
    r"|正文是否写入本报告\s*[:：]\s*true"
    r"|content_included\s*[:：=]\s*true)",
    re.IGNORECASE,
)

PRIVATE_FILE_RE = re.compile(
    r"(\.env\.local\s*[:=]\s*\S+|"
    r"novel_writer\.(db|sqlite3?)\s*[:=]\s*\S+|"
    r"\b(data|backups|exports|downloads)[/\\][^\s|]+)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ReportIssue:
    code: str
    message: str


def check_report_text(text: str) -> list[ReportIssue]:
    """Return metadata-only validation issues for a rendered report."""

    issues: list[ReportIssue] = []

    for heading in REQUIRED_HEADINGS:
        if heading not in text:
            issues.append(
                ReportIssue(
                    "missing_heading",
                    f"缺少必需章节：{heading}",
                )
            )

    if SENSITIVE_TEXT_RE.search(text):
        issues.append(
            ReportIssue(
                "sensitive_text",
                "报告中存在密钥或 Bearer token 形态文本。",
            )
        )

    if FORBIDDEN_FIELD_RE.search(text):
        issues.append(
            ReportIssue(
                "forbidden_field",
                "报告中存在正文证据、prompt 或原始响应字段名。",
            )
        )

    if CONTENT_INCLUDED_TRUE_RE.search(text):
        issues.append(
            ReportIssue(
                "content_included_true",
                "报告标记正文已写入，必须保持 metadata-only。",
            )
        )

    if PRIVATE_FILE_RE.search(text):
        issues.append(
            ReportIssue(
                "private_file_path",
                "报告疑似包含本地密钥、数据库、备份、导出或下载文件路径。",
            )
        )

    return issues


def check_report_file(path: Path) -> list[ReportIssue]:
    """Validate a report file path and content."""

    issues: list[ReportIssue] = []
    if not path.exists():
        return [ReportIssue("missing_file", f"报告文件不存在：{path}")]
    if not path.is_file():
        return [ReportIssue("not_file", f"目标不是文件：{path}")]
    if path.suffix.lower() not in {".md", ".markdown"}:
        issues.append(
            ReportIssue(
                "unexpected_extension",
                "自用验收报告应使用 Markdown 文件，便于人工复核。",
            )
        )

    text = path.read_text(encoding="utf-8")
    issues.extend(check_report_text(text))
    return issues


def format_issues(path: Path, issues: list[ReportIssue]) -> str:
    if not issues:
        return f"PASS {path}: metadata-only report check passed."
    lines = [f"FAIL {path}: metadata-only report check failed."]
    for issue in issues:
        lines.append(f"- {issue.code}: {issue.message}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check self-use trial reports for metadata-only safety."
    )
    parser.add_argument("report", type=Path, help="Markdown report path")
    args = parser.parse_args(argv)

    issues = check_report_file(args.report)
    print(format_issues(args.report, issues))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
