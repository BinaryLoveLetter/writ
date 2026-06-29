"""Run production-oriented local preflight commands."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PreflightStep:
    name: str
    command: list[str]
    cwd: Path
    env: dict[str, str] | None = None


def build_preflight_steps(
    root: Path = ROOT,
    *,
    port: int = 8800,
    host: str = "127.0.0.1",
    log_level: str = "info",
    forwarded_allow_ips: str = "*",
    skip_frontend: bool = False,
    skip_recovery: bool = False,
    skip_tests: bool = False,
    skip_smoke: bool = False,
) -> list[PreflightStep]:
    python = sys.executable
    steps = [
        PreflightStep("production-config", [python, "scripts/production_config_check.py", "--format", "json"], root),
    ]
    if not skip_tests:
        test_env = os.environ.copy()
        test_env.pop("AUTH_TOKEN", None)
        test_env.pop("ADMIN_TOKEN", None)
        steps.append(
            PreflightStep(
                "backend-tests",
                [
                    python,
                    "-m",
                    "pytest",
                    "-q",
                    "--basetemp=.tmp/pytest_production_preflight",
                    "-p",
                    "no:cacheprovider",
                ],
                root,
                test_env,
            )
        )
    if not skip_recovery:
        steps.append(
            PreflightStep(
                "failure-recovery-drill",
                [
                    python,
                    "scripts/failure_recovery_drill.py",
                    "--output",
                    ".tmp/production_failure_recovery_drill_report.json",
                ],
                root,
            )
        )
    if not skip_frontend:
        steps.append(PreflightStep("frontend-build", [_npm_executable(), "run", "build"], root / "web" / "frontend"))
    if not skip_smoke:
        steps.append(
            PreflightStep(
                "smoke",
                [
                    python,
                    "scripts/smoke_check.py",
                    "--host",
                    host,
                    "--port",
                    str(port),
                    "--wait-seconds",
                    "90",
                    "--log-level",
                    log_level,
                    "--forwarded-allow-ips",
                    forwarded_allow_ips,
                ],
                root,
            )
        )
    return steps


def _npm_executable() -> str:
    if os.name == "nt":
        return shutil.which("npm.cmd") or shutil.which("npm") or "npm.cmd"
    return shutil.which("npm") or "npm"


def run_steps(steps: list[PreflightStep]) -> int:
    for step in steps:
        print(f"[preflight] {step.name}: {' '.join(step.command)}")
        completed = subprocess.run(step.command, cwd=str(step.cwd), check=False, env=step.env)
        if completed.returncode != 0:
            print(f"[preflight] failed: {step.name}", file=sys.stderr)
            return completed.returncode
    print("[preflight] passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Writ production preflight checks.")
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "127.0.0.1"),
        help="Smoke host passed through to scripts/smoke_check.py (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--log-level",
        default=os.environ.get("LOG_LEVEL", "info"),
        help="Smoke log level passed through to scripts/smoke_check.py",
    )
    parser.add_argument(
        "--forwarded-allow-ips",
        default=os.environ.get("FORWARDED_ALLOW_IPS", "*"),
        help="Smoke forwarded allow ips passed through to scripts/smoke_check.py",
    )
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-recovery", action="store_true")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--skip-smoke", action="store_true")
    args = parser.parse_args(argv)
    return run_steps(
        build_preflight_steps(
            ROOT,
            port=args.port,
            host=args.host,
            log_level=args.log_level,
            forwarded_allow_ips=args.forwarded_allow_ips,
            skip_frontend=args.skip_frontend,
            skip_recovery=args.skip_recovery,
            skip_tests=args.skip_tests,
            skip_smoke=args.skip_smoke,
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
