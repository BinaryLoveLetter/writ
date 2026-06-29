#!/usr/bin/env python3
"""Validate local entry command matrix consistency across scripts and docs."""

from __future__ import annotations

import argparse
import json
import re
import datetime
from dataclasses import asdict, dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


DOC_TARGETS = [
    ROOT / "README.md",
    ROOT / "MANUAL_ACTIONS.md",
    ROOT / "SELF_USE_RUNBOOK.md",
    ROOT / "SELF_USE_ACCEPTANCE.md",
]

HELP_TOKENS = ("--help", "-h", "/?")

ENTRY_TARGETS = [
    {"name": "start_web", "path": ROOT / "start_web.bat", "kind": "batch"},
    {"name": "start_gui", "path": ROOT / "start_gui.bat", "kind": "batch"},
    {"name": "build_exe", "path": ROOT / "build_exe.bat", "kind": "batch"},
    {"name": "install.bat", "path": ROOT / "install.bat", "kind": "batch"},
    {"name": "install.sh", "path": ROOT / "install.sh", "kind": "shell"},
    {"name": "import_novels", "path": ROOT / "import_novels.bat", "kind": "batch"},
    {"name": "tmp_mini3", "path": ROOT / "tmp_mini3.bat", "kind": "batch"},
    {
        "name": "self_use_smoke_check.bat",
        "path": ROOT / "scripts" / "self_use_smoke_check.bat",
        "kind": "batch",
    },
    {
        "name": "self_use_smoke_check.sh",
        "path": ROOT / "scripts" / "self_use_smoke_check.sh",
        "kind": "shell",
    },
    {
        "name": "self_use_verification.bat",
        "path": ROOT / "scripts" / "self_use_verification.bat",
        "kind": "batch",
    },
    {
        "name": "self_use_verification.sh",
        "path": ROOT / "scripts" / "self_use_verification.sh",
        "kind": "shell",
    },
    {
        "name": "self_use_readiness_check.py",
        "path": ROOT / "scripts" / "self_use_readiness_check.py",
        "kind": "python",
    },
    {
        "name": "self_use_audit.py",
        "path": ROOT / "scripts" / "self_use_audit.py",
        "kind": "python",
    },
    {
        "name": "self_use_verification.py",
        "path": ROOT / "scripts" / "self_use_verification.py",
        "kind": "python",
    },
]


DOC_VERIFICATION_COMMAND_SCENARIOS: list[dict[str, object]] = [
    {
        "name": "default",
        "command_groups": [
            ["python scripts/self_use_verification.py"],
            ["scripts/self_use_verification.bat", "./scripts/self_use_verification.bat"],
            ["scripts/self_use_verification.sh", "./scripts/self_use_verification.sh"],
        ],
    },
    {
        "name": "quick",
        "command_groups": [
            ["python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check"],
            [
                "scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check",
                "./scripts/self_use_verification.bat --skip-strict --skip-audit-strict --skip-trial-report-check",
            ],
            [
                "scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check",
                "./scripts/self_use_verification.sh --skip-strict --skip-audit-strict --skip-trial-report-check",
            ],
        ],
    },
    {
        "name": "review",
        "command_groups": [
            [
                "python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure"
            ],
            [
                "scripts/self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
                "./scripts/self_use_verification.bat --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
            ],
            [
                "scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
                "./scripts/self_use_verification.sh --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
            ],
        ],
    },
]

README_VERIFICATION_COMMAND_SCENARIOS: list[dict[str, object]] = [
    {
        "name": "default",
        "command_groups": [
            ["python scripts/self_use_verification.py", "python scripts\\self_use_verification.py"],
        ],
    },
    {
        "name": "quick",
        "command_groups": [
            [
                "python scripts/self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check",
                "python scripts\\self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check",
            ]
        ],
    },
    {
        "name": "review",
        "command_groups": [
            [
                "python scripts/self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
                "python scripts\\self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure",
            ]
        ],
    },
]


DOC_VERIFICATION_BLOCK_REQUIREMENTS: list[dict[str, object]] = [
    {
        "name": "self_use_acceptance_verification_blocks",
        "path": ROOT / "SELF_USE_ACCEPTANCE.md",
        "required_scenarios": DOC_VERIFICATION_COMMAND_SCENARIOS,
        "require_scenario_block_separation": True,
    },
    {
        "name": "self_use_runbook_verification_blocks",
        "path": ROOT / "SELF_USE_RUNBOOK.md",
        "required_scenarios": DOC_VERIFICATION_COMMAND_SCENARIOS,
        "require_scenario_block_separation": True,
    },
    {
        "name": "manual_actions_verification_blocks",
        "path": ROOT / "MANUAL_ACTIONS.md",
        "required_scenarios": DOC_VERIFICATION_COMMAND_SCENARIOS,
        "require_scenario_block_separation": True,
    },
    {
        "name": "readme_verification_blocks",
        "path": ROOT / "README.md",
        "required_scenarios": README_VERIFICATION_COMMAND_SCENARIOS,
        "require_scenario_block_separation": True,
    },
]

DOC_VERIFICATION_FENCE_SCOPE = "doc-block"


@dataclass(frozen=True)
class CheckItem:
    name: str
    path: str
    scope: str
    passed: bool
    message: str


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _normalize_for_match(text: str) -> str:
    return text.lower().replace("\\", "/")


def _extract_fenced_blocks(content: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    in_block = False

    for line in content.splitlines():
        if line.lstrip().startswith("```"):
            if in_block:
                blocks.append("\n".join(current))
                current = []
                in_block = False
            else:
                in_block = True
            continue

        if in_block:
            current.append(line)

    return blocks


def _count_fence_markers(content: str) -> int:
    return sum(1 for line in content.splitlines() if line.lstrip().startswith("```"))


def _contains_any_token_in_blocks(content: str, tokens: list[str]) -> bool:
    normalized = _normalize_for_match(content)
    return any(token in normalized for token in (_normalize_for_match(t) for t in tokens))


def _find_scenario_matching_blocks(
    fenced_blocks: list[str], token_groups: list[list[str]]
) -> list[int]:
    matching_blocks: list[int] = []
    for index, block in enumerate(fenced_blocks):
        for group in token_groups:
            if _contains_any_token_in_blocks(block, group):
                matching_blocks.append(index)
                break
    return matching_blocks


def _all_command_groups_present(fenced_blocks: list[str], token_groups: list[list[str]]) -> bool:
    for group in token_groups:
        if not any(_contains_any_token_in_blocks(block, group) for block in fenced_blocks):
            return False
    return True


def _has_disjoint_block_assignment(matched_blocks: list[tuple[str, list[int]]]) -> bool:
    used: set[int] = set()

    def backtrack(position: int, used_blocks: set[int]) -> bool:
        if position == len(matched_blocks):
            return True
        _, block_candidates = matched_blocks[position]
        for block_index in block_candidates:
            if block_index in used_blocks:
                continue
            used_blocks.add(block_index)
            if backtrack(position + 1, used_blocks):
                return True
            used_blocks.remove(block_index)
        return False

    return backtrack(0, used)


def _describe_shared_blocks(passed_scenarios: list[tuple[str, list[int]]]) -> str:
    overlaps: list[tuple[int, list[str]]] = []
    if len(passed_scenarios) < 2:
        return ""

    by_block: dict[int, list[str]] = {}
    for scenario_name, matched_blocks in passed_scenarios:
        for block_index in matched_blocks:
            by_block.setdefault(block_index, []).append(scenario_name)

    for block_index, scenario_names in sorted(by_block.items()):
        if len(scenario_names) <= 1:
            continue
        overlaps.append((block_index, scenario_names))

    if not overlaps:
        return ""

    return "; ".join(
        [f"block {block}: {', '.join(sorted(names))}" for block, names in overlaps]
    )


def _contains_help_tokens(content: str, tokens: tuple[str, ...] = HELP_TOKENS) -> tuple[bool, list[str]]:
    missing: list[str] = []
    for token in tokens:
        if token not in content:
            missing.append(token)
    return len(missing) == 0, missing


def _has_argparse_parser(content: str) -> bool:
    return re.search(r"\bargparse\.ArgumentParser\(", content) is not None


def _check_entry(entry: dict[str, object]) -> list[CheckItem]:
    path = entry["path"]
    if not isinstance(path, Path):
        raise TypeError(f"invalid path in ENTRY_TARGETS: {entry!r}")

    scope = str(entry["kind"])
    display = str(entry["name"])
    relative = _display_path(path)

    if not path.exists():
        return [
            CheckItem(
                name=display,
                path=relative,
                scope=scope,
                passed=False,
                message="entry file missing",
            )
        ]

    content = path.read_text(encoding="utf-8", errors="ignore")
    if scope in {"batch", "shell"}:
        ok, missing = _contains_help_tokens(content)
        if ok:
            return [
                CheckItem(
                    name=display,
                    path=relative,
                    scope=scope,
                    passed=True,
                    message="help flags found",
                )
            ]
        return [
            CheckItem(
                name=display,
                path=relative,
                scope=scope,
                passed=False,
                message="missing: " + ", ".join(missing),
            )
        ]

    if scope == "python":
        if _has_argparse_parser(content):
            return [
                CheckItem(
                    name=display,
                    path=relative,
                    scope=scope,
                    passed=True,
                    message="argparse parser detected",
                )
            ]
        return [
            CheckItem(
                name=display,
                path=relative,
                scope=scope,
                passed=False,
                message="missing argparse.ArgumentParser",
            )
        ]

    return [
        CheckItem(
            name=display,
            path=relative,
            scope=scope,
            passed=False,
            message="unsupported entry type",
        )
    ]


def _check_docs(entries: list[dict[str, object]], docs: list[Path]) -> list[CheckItem]:
    doc_contents: list[tuple[Path, str]] = []
    for doc in docs:
        if doc.exists():
            doc_contents.append((doc, doc.read_text(encoding="utf-8", errors="ignore")))

    items: list[CheckItem] = []
    for entry in entries:
        rel = _display_path(entry["path"]) if isinstance(entry["path"], Path) else str(entry["path"])
        name = str(entry["name"])
        search_tokens = {
            name,
            rel,
            rel.replace("\\", "/"),
            rel.replace("/", "\\"),
            f"python {name}",
            f"python {rel}",
            f"python {rel.replace('/', '/')}",
        }

        mentioned = any(
            any(token.lower() in content.lower() for token in search_tokens)
            for _, content in doc_contents
        )

        items.append(
            CheckItem(
                name=f"{name}-doc-sync",
                path=rel,
                scope="doc",
                passed=mentioned,
                message="command appears in docs" if mentioned else "missing from docs",
            )
        )
    return items


def _check_verification_blocks(requirements: list[dict[str, object]]) -> list[CheckItem]:
    items: list[CheckItem] = []
    for req in requirements:
        path = req["path"]
        if not isinstance(path, Path):
            raise TypeError(f"invalid path in DOC_VERIFICATION_BLOCK_REQUIREMENTS: {req!r}")

        rel = _display_path(path)
        if not path.exists():
            items.append(
                CheckItem(
                    name=str(req["name"]),
                    path=rel,
                    scope=DOC_VERIFICATION_FENCE_SCOPE,
                    passed=False,
                    message="documentation file missing",
                )
            )
            continue

        content = path.read_text(encoding="utf-8", errors="ignore")
        fence_count = _count_fence_markers(content)
        if fence_count % 2 != 0:
            items.append(
                CheckItem(
                    name=f"{req['name']}_fence_balance",
                    path=rel,
                    scope=DOC_VERIFICATION_FENCE_SCOPE,
                    passed=False,
                    message=f"unbalanced fenced code block count: {fence_count}",
                )
            )
            continue

        fenced_blocks = _extract_fenced_blocks(content)
        enforce_isolation = bool(req.get("require_scenario_block_separation", False))
        scenario_match_sets: list[tuple[str, list[int]]] = []
        scenario_match_sets_for_passed: list[tuple[str, list[int]]] = []

        for scenario in req["required_scenarios"]:
            scenario_name = str(scenario["name"])
            command_groups = list(scenario["command_groups"])
            matched_blocks = _find_scenario_matching_blocks(fenced_blocks, command_groups)
            passed = _all_command_groups_present(fenced_blocks, command_groups)
            scenario_match_sets.append((scenario_name, matched_blocks))
            if passed:
                scenario_match_sets_for_passed.append((scenario_name, matched_blocks))
            items.append(
                CheckItem(
                    name=f"{req['name']}-{scenario_name}",
                    path=rel,
                    scope=DOC_VERIFICATION_FENCE_SCOPE,
                    passed=passed,
                    message=(
                        "verification command blocks are present"
                        if passed
                        else "verification command blocks are incomplete inside fenced blocks"
                    ),
                )
            )

        if enforce_isolation and len(scenario_match_sets_for_passed) > 1:
            if not _has_disjoint_block_assignment(scenario_match_sets_for_passed):
                shared_blocks = _describe_shared_blocks(scenario_match_sets_for_passed)
                detail = (
                    f" (possible shared block overlap: {shared_blocks})"
                    if shared_blocks
                    else ""
                )
                conflict_message = f"verification command blocks should be isolated per scenario{detail}"
                for index, item in enumerate(items):
                    if not item.name.startswith(f"{req['name']}-"):
                        continue
                    if not item.passed:
                        continue
                    updated = CheckItem(
                        name=item.name,
                        path=item.path,
                        scope=item.scope,
                        passed=False,
                        message=conflict_message,
                    )
                    items[index] = updated
                items.append(
                    CheckItem(
                        name=f"{req['name']}_isolation_conflict",
                        path=rel,
                        scope=DOC_VERIFICATION_FENCE_SCOPE,
                        passed=False,
                        message=conflict_message,
                    )
                )

    return items


def run_checks() -> tuple[list[CheckItem], list[CheckItem]]:
    entry_items = [item for entry in ENTRY_TARGETS for item in _check_entry(entry)]
    docs_items = _check_docs(ENTRY_TARGETS, DOC_TARGETS)
    docs_items.extend(_check_verification_blocks(DOC_VERIFICATION_BLOCK_REQUIREMENTS))
    return entry_items, docs_items


def build_summary(entries: list[CheckItem]) -> dict[str, int]:
    return {
        "total": len(entries),
        "passed": sum(item.passed for item in entries),
        "failed": sum(not item.passed for item in entries),
    }


def count_isolation_conflicts(entries: list[CheckItem]) -> int:
    return sum(item.name.endswith("_isolation_conflict") and not item.passed for item in entries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate local entry-point command matrix consistency.")
    parser.add_argument("--json-output", type=Path, default=None, help="Write JSON report to the specified path.")
    args = parser.parse_args(argv)

    entry_checks, doc_checks = run_checks()
    all_checks = entry_checks + doc_checks

    all_passed = all(item.passed for item in all_checks)
    for item in all_checks:
        prefix = "[PASS]" if item.passed else "[FAIL]"
        print(
            f"{prefix} {item.scope:7} {item.path} [{item.name}] -> {item.message}"
        )

    summary = {
        "entry_checks": build_summary(entry_checks),
        "doc_checks": {
            **build_summary(doc_checks),
            "isolation_conflicts": count_isolation_conflicts(doc_checks),
        },
        "entries": [asdict(item) for item in all_checks],
    }

    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "summary": summary,
        }
        args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON report saved to: {args.json_output}")

    print(f"Result: {'PASS' if all_passed else 'FAIL'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
