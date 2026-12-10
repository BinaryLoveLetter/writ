"""Self-use audit helpers for local optimization checkpoints.

This script is intentionally low-risk:
- It only reads markdown/script files.
- It does not touch secrets or invoke network calls.
- It outputs a reproducible JSON report.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

COMMAND_REQUIRED_FLAGS = {
    "smoke_check.py": {
        "--host": "127.0.0.1",
        "--log-level": "info",
        "--forwarded-allow-ips": "*",
    },
    "production_preflight.py": {
        "--host": "127.0.0.1",
        "--log-level": "info",
        "--forwarded-allow-ips": "*",
    },
}

STRICT_REQUIRED_DOC_COMMANDS = {
    "MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md": ["smoke_check.py", "production_preflight.py"],
    "RELEASE_BASELINE.md": ["smoke_check.py"],
    "SELF_USE_ACCEPTANCE.md": ["smoke_check.py"],
    "SELF_USE_RUNBOOK.md": ["smoke_check.py"],
    "PHASE7_WEB_AUTOMATION_PLAN.md": ["smoke_check.py"],
    "PHASE10_REAL_WORK_TRIAL_PLAN.md": ["production_preflight.py"],
}

DEFAULT_DOC_FILES = [
    "MANUAL_PRODUCTION_DEPLOYMENT_STEPS.md",
    "PRODUCTION_CHECKLIST.md",
    "WEB_DEPLOYMENT_RUNBOOK.md",
    "RUNTIME_CHECKS.md",
    "RELEASE_BASELINE.md",
    "SELF_USE_ACCEPTANCE.md",
    "SELF_USE_RUNBOOK.md",
    "PHASE7_WEB_AUTOMATION_PLAN.md",
    "PHASE10_REAL_WORK_TRIAL_PLAN.md",
]

DEFAULT_SCRIPT_FILES = [
    "scripts/self_use_readiness_check.py",
    "scripts/self_use_trial_plan.py",
    "scripts/self_use_trial_report_check.py",
    "scripts/self_use_trial_report_from_json.py",
    "scripts/production_preflight.py",
    "scripts/smoke_check.py",
    "scripts/production_config_check.py",
]

REQUIRED_PATHS = [
    "scripts",
    "web",
    "web/frontend",
    "tests",
]


@dataclass
class CheckResult:
    name: str
    status: str
    details: str


def _iter_command_lines(content: str, script_name: str) -> list[str]:
    lines = content.splitlines()
    head_pattern = re.compile(
        rf"(?:^|[\s`])(?:\S*[/\\])?python(?:3)?(?:\.exe)?\b[^`\r\n]*{re.escape(script_name)}[^`\r\n]*",
        re.IGNORECASE,
    )
    command_lines = []
    idx = 0
    while idx < len(lines):
        line = lines[idx].strip()
        if not line:
            idx += 1
            continue
        if not head_pattern.search(line):
            idx += 1
            continue

        if line.startswith("- "):
            line = line[2:].strip()
        if line.startswith("`") and line.endswith("`"):
            command_lines.append(line.strip("`").strip())
            idx += 1
            continue

        # Handle commands that are wrapped across multiple markdown lines.
        parts = [line.strip("`").strip()]
        idx += 1
        while idx < len(lines):
            next_line = lines[idx].strip()
            if not next_line:
                break
            if next_line.startswith("`") and next_line.endswith("`") and "--" in next_line:
                parts.append(next_line.strip("`").strip())
                idx += 1
                continue
            if next_line.startswith("- "):
                candidate = next_line[2:].strip()
            else:
                candidate = next_line
            if candidate.startswith("--"):
                parts.append(candidate.strip("`").strip())
                idx += 1
                continue
            break
        command_lines.append(" ".join(parts))
    return command_lines


def _normalize_value(raw: str) -> str:
    return raw.strip().strip("`").strip("\"'").rstrip("`,;:!！?？。)").strip()


def _read_flag_value(line: str, flag: str) -> str | None:
    pattern = re.compile(
        rf"{re.escape(flag)}(?:=|\s+)([^\s`\"']+|\"[^\"]+\"|'[^']+')"
    )
    m = pattern.search(line)
    if not m:
        return None
    return _normalize_value(m.group(1))


def check_required_flags(
    content: str,
    script_name: str,
    file_name: str,
    *,
    require_command: bool = False,
) -> list[CheckResult]:
    command_lines = _iter_command_lines(content, script_name)
    results: list[CheckResult] = []
    required = COMMAND_REQUIRED_FLAGS[script_name]

    if not command_lines:
        status = "FAIL" if require_command else "PASS"
        detail = (
            "strict mode: explicit command example is required"
            if require_command
            else "command not present"
        )
        results.append(CheckResult(f"{file_name}:{script_name}:required_flags", status, detail))
        return results

    matched_default = []
    failed = []
    for line in command_lines:
        missing = []
        for flag, expected in required.items():
            actual = _read_flag_value(line, flag)
            if actual != expected:
                missing.append(f"{flag}={expected}")
        if not missing:
            matched_default.append(line)
        else:
            failed.append(f"{line} | missing {', '.join(missing)}")

    if matched_default:
        return [CheckResult(
            f"{file_name}:{script_name}:required_flags",
            "PASS",
            f"matched command -> {matched_default[0]}",
        )]
    return [CheckResult(
        f"{file_name}:{script_name}:required_flags",
        "FAIL",
        " ".join(failed),
    )]


def check_documents(root: Path, doc_files: list[str], strict: bool = False) -> list[CheckResult]:
    checks: list[CheckResult] = []
    for file in doc_files:
        path = root / file
        if not path.exists():
            checks.append(CheckResult(file, "FAIL", "file missing"))
            continue
        content = path.read_text(encoding="utf-8")
        for script_name in COMMAND_REQUIRED_FLAGS:
            require_command = strict and (
                script_name in STRICT_REQUIRED_DOC_COMMANDS.get(file, [])
            )
            checks.extend(check_required_flags(content, script_name, file, require_command=require_command))
    return checks


def check_paths(root: Path, paths: list[str]) -> list[CheckResult]:
    return [
        CheckResult(
            name.replace("\\", "/"),
            "PASS" if (root / name).exists() else "FAIL",
            "exists" if (root / name).exists() else "missing",
        )
        for name in paths
    ]


def check_scripts(root: Path, scripts: list[str]) -> list[CheckResult]:
    return [
        CheckResult(
            path,
            "PASS" if (root / path).is_file() else "FAIL",
            "present" if (root / path).is_file() else "missing",
        )
        for path in scripts
    ]


def build_report(
    root: Path,
    doc_files: list[str],
    script_files: list[str],
    strict: bool = False,
) -> dict[str, object]:
    doc_results = check_documents(root, doc_files, strict=strict)
    path_results = check_paths(root, REQUIRED_PATHS)
    script_results = check_scripts(root, script_files)
    checks = [asdict(item) for item in (doc_results + path_results + script_results)]
    pass_count = sum(1 for item in checks if item["status"] == "PASS")
    fail_count = sum(1 for item in checks if item["status"] == "FAIL")
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "checks": checks,
        "summary": {
            "pass_count": pass_count,
            "fail_count": fail_count,
            "total": len(checks),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local self-use audit checks.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--docs",
        nargs="*",
        default=DEFAULT_DOC_FILES,
        help="Markdown files to validate command defaults in",
    )
    parser.add_argument(
        "--scripts",
        nargs="*",
        default=DEFAULT_SCRIPT_FILES,
        help="Self-use scripts that should exist",
    )
    parser.add_argument("--json-output", type=Path, default=Path(".tmp") / "self_use_audit_report.json")
    parser.add_argument("--no-json", action="store_true", help="Do not write JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Require command lines in docs mapped as strict targets",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    report = build_report(root, args.docs, args.scripts, strict=args.strict)

    summary = report.get("summary", {})
    pass_count = int(summary.get("pass_count", 0))
    fail_count = int(summary.get("fail_count", 0))
    print(f"[self_use_audit] PASS={pass_count} FAIL={fail_count} total={len(report['checks'])}")
    for item in report["checks"]:
        status = "[PASS]" if item["status"] == "PASS" else "[FAIL]"
        print(f"{status} {item['name']}: {item['details']}")

    if not args.no_json:
        json_path = args.json_output.expanduser()
        if not json_path.parent.exists():
            json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON report saved to: {json_path}")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
