"""Production configuration preflight for Writ.

The check reports whether required production settings are present without
printing secret values. It intentionally does not call external services.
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


def run_checks(root: Path | None = None, env: Mapping[str, str] | None = None) -> list[CheckResult]:
    root = (root or Path(__file__).resolve().parents[1]).resolve()
    env = dict(os.environ if env is None else env)
    env_file = root / ".env.local"
    env_file_values = _read_env_file(env_file)
    gitignore_patterns = _read_gitignore(root)
    results: list[CheckResult] = []

    def add(id_: str, status: str, message: str, action: str = "", safe_detail: str = "") -> None:
        results.append(CheckResult(id_, status, message, action, safe_detail))

    auth_token = env.get("AUTH_TOKEN", "")
    admin_token = env.get("ADMIN_TOKEN", "")
    if not auth_token:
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
            WARN,
            "AUTH_TOKEN is configured but short for production use.",
            "Use a high-entropy token with at least 24 characters.",
            "value hidden",
        )
    else:
        add("auth.auth_token", PASS, "AUTH_TOKEN is configured.", safe_detail="value hidden")

    if not admin_token:
        add(
            "auth.admin_token",
            WARN,
            "ADMIN_TOKEN is not configured; database/admin APIs will fall back to AUTH_TOKEN if it is set.",
            "Set ADMIN_TOKEN separately for database and config operations.",
        )
    elif auth_token and admin_token == auth_token:
        add(
            "auth.admin_token_distinct",
            WARN,
            "ADMIN_TOKEN matches AUTH_TOKEN.",
            "Use a separate high-entropy ADMIN_TOKEN for admin-only operations.",
            "value hidden",
        )
    else:
        add("auth.admin_token", PASS, "ADMIN_TOKEN is configured separately.", safe_detail="value hidden")

    allowed_origins = env.get("ALLOWED_ORIGINS", "")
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
            WARN,
            "ALLOWED_ORIGINS is not set; the app will use localhost defaults.",
            "Set ALLOWED_ORIGINS to the deployed frontend origin when serving cross-origin.",
        )
    elif all(_is_local_origin(origin) for origin in _split_csv(allowed_origins)):
        add(
            "web.cors_local_only",
            WARN,
            "ALLOWED_ORIGINS only contains localhost origins.",
            "Add the real production frontend origin before remote deployment.",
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

    db_dir_raw = env.get("DB_DIR", "")
    db_dir = Path(db_dir_raw) if db_dir_raw else root / "data"
    if not db_dir.is_absolute():
        db_dir = root / db_dir
    if not db_dir_raw:
        add(
            "database.db_dir",
            WARN,
            "DB_DIR is not set; production will use the repository data directory.",
            "Set DB_DIR to a persistent backed-up volume in production.",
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

    if (root / "scripts" / "publish_readiness_check.py").exists():
        add("release.publish_readiness_cli", PASS, "Publish-readiness CLI is available.")
    else:
        add(
            "release.publish_readiness_cli",
            BLOCKER,
            "Publish-readiness CLI is missing.",
            "Restore scripts/publish_readiness_check.py before production release.",
        )

    return results


def summarize(results: list[CheckResult]) -> dict[str, int | bool]:
    counts = {PASS: 0, WARN: 0, BLOCKER: 0}
    for item in results:
        counts[item.status] = counts.get(item.status, 0) + 1
    return {
        "ok": counts[BLOCKER] == 0,
        "passed": counts[PASS],
        "warnings": counts[WARN],
        "blockers": counts[BLOCKER],
        "total": len(results),
    }


def format_text(results: list[CheckResult]) -> str:
    summary = summarize(results)
    status = "PASS" if summary["ok"] else "FAIL"
    lines = [
        f"Production config check: {status}",
        f"Passed: {summary['passed']}  Warnings: {summary['warnings']}  Blockers: {summary['blockers']}",
        "",
    ]
    for item in results:
        lines.append(f"[{item.status.upper()}] {item.id}: {item.message}")
        if item.safe_detail:
            lines.append(f"  detail: {item.safe_detail}")
        if item.action:
            lines.append(f"  action: {item.action}")
    return "\n".join(lines)


def format_json(results: list[CheckResult]) -> str:
    payload = {
        "summary": summarize(results),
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
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _setting(
    name: str,
    env: Mapping[str, str],
    env_file_values: Mapping[str, str],
    *,
    default: str = "",
) -> tuple[str, str]:
    if name in env and env[name]:
        return env[name], "process environment"
    if name in env_file_values and env_file_values[name]:
        return env_file_values[name], ".env.local"
    return default, "default" if default else "missing"


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _is_local_origin(origin: str) -> bool:
    lowered = origin.lower()
    return "localhost" in lowered or "127.0.0.1" in lowered or lowered.startswith("http://0.0.0.0")


def _looks_placeholder(value: str) -> bool:
    lowered = value.lower()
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check production configuration without printing secrets.")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero when warnings are present.")
    args = parser.parse_args(argv)

    results = run_checks(Path(args.root))
    if args.format == "json":
        print(format_json(results))
    else:
        print(format_text(results))

    summary = summarize(results)
    if summary["blockers"]:
        return 1
    if args.strict and summary["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
