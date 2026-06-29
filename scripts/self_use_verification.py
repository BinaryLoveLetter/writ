"""Run self-use readiness audit gates with a fixed command sequence."""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_READINESS_REPORT = ROOT / ".tmp" / "self_use_readiness_report.json"


@dataclass(frozen=True)
class VerificationStep:
    name: str
    command: list[str]


def build_verification_steps(
    json_output: Path,
    *,
    include_strict: bool = True,
    include_audit_strict: bool = True,
    include_trial_report_check: bool = True,
    include_help: bool = False,
    include_entry_matrix_check: bool = False,
) -> list[VerificationStep]:
    python = str(sys.executable)
    steps: list[VerificationStep] = [
        VerificationStep(
            "self_use_readiness_check",
            [python, "scripts/self_use_readiness_check.py", "--json-output", str(json_output)],
        ),
        VerificationStep("self_use_readiness_replay", [python, "scripts/self_use_readiness_replay_check.py"]),
        VerificationStep(
            "self_use_audit",
            [python, "scripts/self_use_audit.py", "--json-output", str(json_output.with_name("self_use_audit_report.json"))],
        ),
    ]
    if include_strict:
        steps.extend(
            [
                VerificationStep(
                    "self_use_readiness_check_strict",
                    [
                        python,
                        "scripts/self_use_readiness_check.py",
                        "--strict",
                        "--json-output",
                        str(json_output),
                    ],
                ),
                VerificationStep(
                    "self_use_readiness_replay_strict",
                    [python, "scripts/self_use_readiness_replay_check.py", "--strict"],
                ),
            ]
        )
        if include_audit_strict:
            steps.append(
                VerificationStep(
                    "self_use_audit_strict",
                    [
                        python,
                        "scripts/self_use_audit.py",
                        "--strict",
                        "--json-output",
                        str(json_output.with_name("self_use_audit_report.json")),
                    ],
                )
            )
    if include_trial_report_check:
        steps.append(
            VerificationStep(
                "self_use_trial_report_check",
                [python, "scripts/self_use_trial_report_check.py", "SELF_USE_TRIAL_REPORT_TEMPLATE.md"],
            )
        )
    if include_help:
        steps.append(
            VerificationStep(
                "production_preflight_help",
                [
                    python,
                    "scripts/production_preflight.py",
                    "--host=127.0.0.1",
                    "--log-level=info",
                    "--forwarded-allow-ips=*",
                    "--skip-tests",
                    "--skip-smoke",
                    "--skip-frontend",
                    "--skip-recovery",
                    "--help",
                ],
            )
        )

    if include_entry_matrix_check:
        steps.append(
            VerificationStep(
                "entry_matrix_check",
                [
                    python,
                    "scripts/self_use_entry_matrix_check.py",
                    "--json-output",
                    str(json_output.with_name("self_use_entry_matrix_report.json")),
                ],
            )
        )

    return steps


def run_step(step: VerificationStep, cwd: Path = ROOT) -> int:
    print(f"[self_use_verification] {step.name}: {' '.join(step.command)}")
    completed = subprocess.run(step.command, cwd=str(cwd), check=False)
    return completed.returncode


def run_all(steps: list[VerificationStep], *, stop_on_failure: bool = True) -> tuple[bool, str | None]:
    failed: list[str] = []
    for step in steps:
        rc = run_step(step)
        if rc != 0:
            if stop_on_failure:
                return False, step.name
            print(f"[self_use_verification] FAIL {step.name} (code {rc})")
            failed.append(step.name)
            continue
        print(f"[self_use_verification] PASS {step.name}")
    if stop_on_failure:
        return True, None
    return not failed, (failed[0] if failed else None)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run self-use verification command pipeline.")
    parser.add_argument("--json-output", type=Path, default=DEFAULT_READINESS_REPORT)
    parser.add_argument("--skip-strict", action="store_true", help="Skip strict gate steps.")
    parser.add_argument("--skip-audit-strict", action="store_true", help="Skip strict self_use_audit step.")
    parser.add_argument(
        "--skip-trial-report-check",
        action="store_true",
        help="Skip SELF_USE_TRIAL_REPORT_TEMPLATE.md check step.",
    )
    parser.add_argument(
        "--include-production-preflight-help",
        action="store_true",
        help="Include production_preflight --help compatibility check.",
    )
    parser.add_argument(
        "--include-entry-matrix-check",
        action="store_true",
        help="Include local entry-point matrix consistency check.",
    )
    parser.add_argument(
        "--continue-on-failure",
        action="store_true",
        help="Continue running remaining steps after a command fails and report the first failure.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    steps = build_verification_steps(
        args.json_output,
        include_strict=not args.skip_strict,
        include_audit_strict=not args.skip_audit_strict,
        include_trial_report_check=not args.skip_trial_report_check,
        include_help=args.include_production_preflight_help,
        include_entry_matrix_check=args.include_entry_matrix_check,
    )
    passed, failed_step = run_all(steps, stop_on_failure=not args.continue_on_failure)
    if not passed:
        print(f"[self_use_verification] FAIL {failed_step}")
        return 1
    print("[self_use_verification] PASS all gates")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
