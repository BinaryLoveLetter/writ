"""Configuration preflight for Writ.

The check reports whether required settings are present without printing secret
values. The default profile is for local self-use; the production profile keeps
the stricter public/shared deployment gate. It intentionally does not call
external services.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping


PASS = "pass"
WARN = "warn"
BLOCKER = "blocker"
INFO = "info"
SELF_USE_PROFILE = "self-use"
PRODUCTION_PROFILE = "production"

KNOWN_PROVIDERS = {
    "openai",
    "anthropic",
    "azure",
    "deepseek",
    "qwen",
    "google",
    "minimax",
    "custom",
}


@dataclass(frozen=True)
class CheckResult:
    id: str
    status: str
    message: str
    action: str = ""
    safe_detail: str = ""


def run_checks(
    root: Path | None = None,
    env: Mapping[str, str] | None = None,
    *,
    profile: str = SELF_USE_PROFILE,
) -> list[CheckResult]:
    root = (root or Path(__file__).resolve().parents[1]).resolve()
    env = dict(os.environ if env is None else env)
    if profile not in {SELF_USE_PROFILE, PRODUCTION_PROFILE}:
        raise ValueError(f"Unsupported config check profile: {profile}")
    self_use = profile == SELF_USE_PROFILE
    env_file = root / ".env.local"
    env_file_values = _read_env_file(env_file)
    gitignore_patterns = _read_gitignore(root)
    results: list[CheckResult] = []

    def add(id_: str, status: str, message: str, action: str = "", safe_detail: str = "") -> None:
        results.append(CheckResult(id_, status, message, action, safe_detail))

    auth_token = _normalize_value(env.get("AUTH_TOKEN", ""))
    admin_token = _normalize_value(env.get("ADMIN_TOKEN", ""))
    if not auth_token:
        if self_use:
            add(
                "auth.auth_token",
                INFO,
                "AUTH_TOKEN is not configured; local self-use mode allows unauthenticated private use.",
                "Set a strong AUTH_TOKEN only before exposing the backend to a network.",
                "web.main reads AUTH_TOKEN from os.environ.",
            )
        else:
            add(
                "auth.auth_token",
                BLOCKER,
                "AUTH_TOKEN is not configured in the process environment.",
                "Set a strong AUTH_TOKEN before exposing the backend.",
                "web.main reads AUTH_TOKEN from os.environ.",
            )
    elif len(auth_token) < 24:
        add(
            "auth.auth_token_strength",
            INFO if self_use else WARN,
            "AUTH_TOKEN is configured but short for production use.",
            "Use a high-entropy token with at least 24 characters before network exposure.",
            "value hidden",
        )
    else:
        add("auth.auth_token", PASS, "AUTH_TOKEN is configured.", safe_detail="value hidden")
    add(
        "mode.local_dev_note",
        INFO,
        "Self-use mode is for local/private operation. Use --profile production before any public or shared deployment.",
    )

    if not admin_token:
        add(
            "auth.admin_token",
            INFO if self_use else WARN,
            "ADMIN_TOKEN is not configured; database/admin APIs will fall back to AUTH_TOKEN if it is set.",
            "Set ADMIN_TOKEN separately only before shared or production operation.",
        )
    elif auth_token and admin_token == auth_token:
        add(
            "auth.admin_token_distinct",
            INFO if self_use else WARN,
            "ADMIN_TOKEN matches AUTH_TOKEN.",
            "Use a separate high-entropy ADMIN_TOKEN for admin-only operations before shared or production operation.",
            "value hidden",
        )
    else:
        add("auth.admin_token", PASS, "ADMIN_TOKEN is configured separately.", safe_detail="value hidden")

    allowed_origins = _normalize_value(env.get("ALLOWED_ORIGINS", ""))
    if "*" in _split_csv(allowed_origins):
        add(
            "web.cors_wildcard",
            BLOCKER,
            "ALLOWED_ORIGINS contains wildcard '*'.",
            "Replace wildcard CORS with the exact production frontend origin.",
        )
    elif not allowed_origins:
        add(
            "web.cors_origins",
            INFO if self_use else WARN,
            "ALLOWED_ORIGINS is not set; the app will use localhost defaults.",
            "Set ALLOWED_ORIGINS to the deployed frontend origin only when serving cross-origin.",
        )
    elif all(_is_local_origin(origin) for origin in _split_csv(allowed_origins)):
        add(
            "web.cors_local_only",
            INFO if self_use else WARN,
            "ALLOWED_ORIGINS only contains localhost origins.",
            "Add the real frontend origin before remote deployment.",
        )
    else:
        add("web.cors_origins", PASS, "ALLOWED_ORIGINS contains a non-local origin.")

    llm_key, llm_key_source = _setting("LLM_API_KEY", env, env_file_values)
    provider, provider_source = _setting("LLM_PROVIDER", env, env_file_values, default="openai")
    model, model_source = _setting("LLM_MODEL", env, env_file_values)
    base_url, base_url_source = _setting("LLM_BASE_URL", env, env_file_values)

    if not llm_key or _looks_placeholder(llm_key):
        add(
            "llm.api_key",
            BLOCKER,
            "LLM_API_KEY is not configured.",
            "Configure the provider API key outside committed files.",
            f"source={llm_key_source}",
        )
    else:
        add("llm.api_key", PASS, "LLM_API_KEY is configured.", safe_detail=f"source={llm_key_source}; value hidden")

    if provider not in KNOWN_PROVIDERS:
        add(
            "llm.provider",
            WARN,
            f"LLM_PROVIDER '{provider}' is not in the known provider list.",
            "Confirm LiteLLM can route this provider or use provider=custom with a compatible base URL.",
            f"source={provider_source}",
        )
    else:
        add("llm.provider", PASS, f"LLM_PROVIDER is '{provider}'.", safe_detail=f"source={provider_source}")

    if not model:
        add(
            "llm.model",
            BLOCKER,
            "LLM_MODEL is not configured.",
            "Set LLM_MODEL to the production writing model name.",
            f"source={model_source}",
        )
    else:
        add("llm.model", PASS, "LLM_MODEL is configured.", safe_detail=f"source={model_source}; value hidden")

    if base_url and not base_url.startswith(("http://", "https://")):
        add(
            "llm.base_url",
            BLOCKER,
            "LLM_BASE_URL is not a valid HTTP(S) URL.",
            "Set LLM_BASE_URL to a valid provider endpoint or leave it empty for provider defaults.",
            f"source={base_url_source}",
        )
    elif provider == "minimax" and base_url and "minimaxi.com" not in base_url:
        add(
            "llm.minimax_base_url",
            WARN,
            "MiniMax provider is configured with a non-standard base URL.",
            "Confirm the endpoint is OpenAI-compatible and points to the intended MiniMax gateway.",
            f"source={base_url_source}",
        )
    else:
        add("llm.base_url", PASS, "LLM_BASE_URL is acceptable for the selected provider.")

    _check_sensitive_file(root, ".env.local", gitignore_patterns, add)
    _check_ignored_path(root, "data", gitignore_patterns, add, "Local database directory")
    _check_ignored_path(root, ".tmp", gitignore_patterns, add, "Temporary runtime directory")

    dist = root / "web" / "frontend" / "dist"
    missing_frontend = [
        rel for rel in ("index.html", "manifest.webmanifest", "sw.js")
        if not (dist / rel).exists()
    ]
    if missing_frontend:
        add(
            "frontend.build",
            WARN,
            "Frontend production build output is incomplete.",
            "Run `npm run build` from web/frontend before serving the bundled app.",
            "missing=" + ",".join(missing_frontend),
        )
    else:
        add("frontend.build", PASS, "Frontend production build output is present.")

    db_dir_raw = _normalize_value(env.get("DB_DIR", ""))
    db_dir = Path(db_dir_raw) if db_dir_raw else root / "data"
    if not db_dir.is_absolute():
        db_dir = root / db_dir
    if not db_dir_raw:
        add(
            "database.db_dir",
            INFO if self_use else WARN,
            "DB_DIR is not set; the app will use the repository data directory.",
            "Set DB_DIR to a persistent backed-up volume before production or long-running shared use.",
            str(db_dir),
        )
    elif _is_under_path(db_dir, root):
        add(
            "database.db_dir_inside_repo",
            INFO if self_use else WARN,
            "DB_DIR points inside the repository checkout.",
            "Use a persistent backed-up volume outside the git working tree before production or long-running shared use.",
            str(db_dir),
        )
    elif _is_path_writable(db_dir):
        add("database.db_dir", PASS, "DB_DIR points to a writable location.", safe_detail=str(db_dir))
    else:
        add(
            "database.db_dir_writable",
            BLOCKER,
            "DB_DIR does not appear writable.",
            "Create the directory and grant write access to the app process.",
            str(db_dir),
        )

    release_scripts = [
        ("publish_readiness_check.py", "release.publish_readiness_cli", BLOCKER, "Publish-readiness CLI"),
        ("publish_calibration_report.py", "release.calibration_report_cli", WARN, "Publish calibration report CLI"),
        ("phase10_delivery_report.py", "release.phase10_delivery_report", WARN, "Phase 10 delivery report CLI"),
        ("live_minimax_e2e_check.py", "release.live_minimax_drill", WARN, "Live MiniMax drill CLI"),
        ("failure_recovery_drill.py", "release.failure_recovery_drill", WARN, "Offline failure recovery drill CLI"),
        ("smoke_check.py", "release.smoke_check", BLOCKER, "Smoke check CLI"),
    ]
    for filename, check_id, missing_status, label in release_scripts:
        if (root / "scripts" / filename).exists():
            add(check_id, PASS, f"{label} is available.")
        else:
            add(
                check_id,
                missing_status,
                f"{label} is missing.",
                f"Restore scripts/{filename} before production release.",
            )

    if (root / "MANUAL_ACTIONS.md").exists():
        add("release.manual_actions", PASS, "Manual production action list is available.")
    else:
        add(
            "release.manual_actions",
            WARN,
            "Manual production action list is missing.",
            "Restore MANUAL_ACTIONS.md so operator-only steps stay explicit.",
        )

    deployment_docs = [
        ("WEB_DEPLOYMENT_RUNBOOK.md", "release.web_runbook", "Web/API deployment runbook"),
        ("RELEASE_BASELINE.md", "release.release_baseline", "Release baseline snapshot"),
        (".env.production.example", "release.env_template", "Non-secret production environment template"),
        ("Dockerfile", "release.dockerfile", "Docker production image recipe"),
        ("scripts/start_production.py", "release.production_start", "Production start script"),
        ("scripts/production_preflight.py", "release.production_preflight", "Production preflight script"),
        ("deploy/nginx-writ.example.conf", "release.nginx_example", "Reverse proxy/HTTPS example"),
    ]
    for filename, check_id, label in deployment_docs:
        if (root / filename).exists():
            add(check_id, PASS, f"{label} is available.")
        else:
            add(
                check_id,
                WARN,
                f"{label} is missing.",
                f"Restore {filename} before production handoff.",
            )

    return results


def summarize(results: list[CheckResult]) -> dict[str, int | bool]:
    counts = {PASS: 0, WARN: 0, BLOCKER: 0, INFO: 0}
    for item in results:
        counts[item.status] = counts.get(item.status, 0) + 1
    passed = counts[PASS] + counts[INFO]
    return {
        "ok": counts[BLOCKER] == 0,
        "passed": passed,
        "info": passed,
        "warnings": counts[WARN],
        "blockers": counts[BLOCKER],
        "total": len(results),
    }


def format_text(results: list[CheckResult], *, profile: str = SELF_USE_PROFILE) -> str:
    summary = summarize(results)
    status = "PASS" if summary["ok"] else "FAIL"
    lines = [
        f"Config check ({profile}): {status}",
        f"Info: {summary['info']}  Warnings: {summary['warnings']}  Blockers: {summary['blockers']}",
        "",
    ]
    groups = [
        ("Blockers", {BLOCKER}),
        ("Warnings", {WARN}),
        ("Info", {PASS, INFO}),
    ]
    for heading, statuses in groups:
        group = [item for item in results if item.status in statuses]
        if not group:
            continue
        lines.append(f"{heading}:")
        for item in group:
            label = "INFO" if item.status in {PASS, INFO} else item.status.upper()
            lines.append(f"[{label}] {item.id}: {item.message}")
            if item.safe_detail:
                lines.append(f"  detail: {item.safe_detail}")
            if item.action:
                lines.append(f"  action: {item.action}")
        lines.append("")
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def format_json(results: list[CheckResult], *, profile: str = SELF_USE_PROFILE) -> str:
    payload = {
        "summary": summarize(results),
        "profile": profile,
        "checks": [asdict(item) for item in results],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _read_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = _normalize_value(value).strip('"').strip("'")
    return values


def _setting(
    name: str,
    env: Mapping[str, str],
    env_file_values: Mapping[str, str],
    *,
    default: str = "",
    ) -> tuple[str, str]:
    if name in env:
        value = _normalize_value(env[name])
        if value:
            return value, "process environment"
    if name in env_file_values:
        value = _normalize_value(env_file_values[name])
        if value:
            return value, ".env.local"
    return default, "default" if default else "missing"


def _normalize_value(value: str) -> str:
    return (value or "").strip()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _is_local_origin(origin: str) -> bool:
    lowered = origin.lower()
    return "localhost" in lowered or "127.0.0.1" in lowered or lowered.startswith("http://0.0.0.0")


def _looks_placeholder(value: str) -> bool:
    lowered = (value or "").strip().lower()
    return lowered in {"", "none", "null"} or "your_api_key" in lowered or "sk-your" in lowered


def _read_gitignore(root: Path) -> list[str]:
    path = root / ".gitignore"
    if not path.exists():
        return []
    patterns = []
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#"):
            patterns.append(line)
    return patterns


def _is_ignored(rel_path: str, patterns: list[str]) -> bool:
    normalized = rel_path.replace("\\", "/").strip("/")
    for pattern in patterns:
        pat = pattern.replace("\\", "/").strip()
        if not pat:
            continue
        if pat.endswith("/"):
            prefix = pat.strip("/")
            if normalized == prefix or normalized.startswith(prefix + "/"):
                return True
        if "/" not in pat and fnmatch.fnmatch(Path(normalized).name, pat):
            return True
        if fnmatch.fnmatch(normalized, pat.strip("/")):
            return True
    return False


def _git_tracked(root: Path, rel_path: str) -> bool:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--", rel_path],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return False
    return bool(completed.stdout.strip())


def _check_sensitive_file(root: Path, rel_path: str, patterns: list[str], add) -> None:
    path = root / rel_path
    if _git_tracked(root, rel_path):
        add(
            f"secrets.{rel_path}",
            BLOCKER,
            f"{rel_path} is tracked by git.",
            f"Remove {rel_path} from git history/current index and rotate any exposed credentials.",
        )
        return
    if path.exists() and not _is_ignored(rel_path, patterns):
        add(
            f"secrets.{rel_path}",
            BLOCKER,
            f"{rel_path} exists but is not ignored by git.",
            f"Add {rel_path} to .gitignore before storing local credentials there.",
        )
        return
    if path.exists():
        add(f"secrets.{rel_path}", PASS, f"{rel_path} exists locally and is ignored by git.", safe_detail="values hidden")
    else:
        add(f"secrets.{rel_path}", PASS, f"{rel_path} is not present in the repository checkout.")


def _check_ignored_path(root: Path, rel_path: str, patterns: list[str], add, label: str) -> None:
    if _git_tracked(root, rel_path):
        add(
            f"gitignore.{rel_path}",
            BLOCKER,
            f"{label} is tracked by git.",
            f"Remove {rel_path} from git and keep runtime data outside commits.",
        )
    elif not _is_ignored(rel_path, patterns):
        add(
            f"gitignore.{rel_path}",
            WARN,
            f"{label} is not covered by .gitignore.",
            f"Add {rel_path}/ to .gitignore if this path stores runtime or private data.",
        )
    else:
        add(f"gitignore.{rel_path}", PASS, f"{label} is ignored by git.")


def _is_path_writable(path: Path) -> bool:
    current = path if path.exists() else path.parent
    while not current.exists() and current != current.parent:
        current = current.parent
    return os.access(str(current), os.W_OK)


def _is_under_path(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Writ configuration without printing secrets.")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--profile",
        choices=(SELF_USE_PROFILE, PRODUCTION_PROFILE),
        default=SELF_USE_PROFILE,
        help="Use self-use for local/private operation or production for public/shared deployment gates.",
    )
    parser.add_argument("--strict", action="store_true", help="Exit non-zero when warnings are present.")
    args = parser.parse_args(argv)

    results = run_checks(Path(args.root), profile=args.profile)
    if args.format == "json":
        print(format_json(results, profile=args.profile))
    else:
        print(format_text(results, profile=args.profile))

    summary = summarize(results)
    if summary["blockers"]:
        return 1
    if args.strict and summary["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
