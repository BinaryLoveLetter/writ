"""Local smoke check for the Writ web app.

This check intentionally avoids real LLM calls. It verifies the repeatable
runtime baseline: backend boot, health endpoints, and frontend build output.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
KNOWN_LOG_LEVELS = {"critical", "error", "warning", "info", "debug", "trace", "notset"}


def _env_value(key: str, default: str) -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    value = str(raw_value).strip()
    return value or default


def _python_executable() -> str:
    candidates = [
        ROOT / ".venv" / "Scripts" / "python.exe",
        ROOT / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def _get_json(url: str, timeout: float = 3.0) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        body = response.read().decode("utf-8")
        return json.loads(body)


def _normalize_host(host: str) -> str:
    if host is None:
        raise ValueError("host is required")
    value = str(host).strip()
    if not value:
        raise ValueError("host cannot be empty")
    if any(char.isspace() for char in value):
        raise ValueError(f"invalid host containing whitespace: {host!r}")
    return value


def _normalize_port(port: int) -> int:
    if port is None:
        raise ValueError("port is required")
    try:
        value = int(port)
    except (TypeError, ValueError):
        raise ValueError(f"invalid port: {port!r}")

    if value < 1 or value > 65535:
        raise ValueError(f"port out of range [1, 65535]: {value}")
    return value


def _normalize_wait_seconds(wait_seconds: int) -> int:
    if wait_seconds is None:
        raise ValueError("wait-seconds is required")
    try:
        value = int(wait_seconds)
    except (TypeError, ValueError):
        raise ValueError(f"invalid wait-seconds: {wait_seconds!r}")
    if value < 1:
        raise ValueError(f"wait-seconds must be >= 1, got {value}")
    return value


def _normalize_log_level(log_level: str) -> str:
    value = str(log_level or "").strip().lower()
    if not value:
        return "info"
    if value not in KNOWN_LOG_LEVELS:
        raise ValueError(f"unsupported log level: {log_level!r}")
    return value


def _normalize_forwarded_allow_ips(value: str, default: str = "*") -> str:
    cleaned = str(value or "").strip()
    if not cleaned:
        return default
    if cleaned == "*":
        return "*"
    parts = [part.strip() for part in cleaned.split(",")]
    parts = [part for part in parts if part]
    if not parts:
        return default
    return ",".join(parts)


def _wait_for_backend(base_url: str, seconds: int) -> tuple[bool, str]:
    last_error = ""
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            payload = _get_json(f"{base_url}/health")
            if payload.get("success") and payload.get("data", {}).get("status") == "healthy":
                return True, ""
            last_error = f"unexpected /health payload: {payload!r}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = str(exc)
        time.sleep(1)
    return False, last_error


def _check_api_root(base_url: str) -> None:
    payload = _get_json(f"{base_url}/api")
    if not payload.get("success"):
        raise RuntimeError(f"/api returned unsuccessful payload: {payload!r}")


def _check_frontend_dist() -> None:
    dist = ROOT / "web" / "frontend" / "dist"
    required = [
        dist / "index.html",
        dist / "manifest.webmanifest",
        dist / "sw.js",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.exists()]
    assets_dir = dist / "assets"
    if not assets_dir.exists() or not any(assets_dir.iterdir()):
        missing.append(str(assets_dir.relative_to(ROOT)))
    if missing:
        raise RuntimeError("frontend build output missing: " + ", ".join(missing))


def run_smoke(
    host: str,
    port: int,
    wait_seconds: int,
    log_level: str = "info",
    forwarded_allow_ips: str = "*",
) -> int:
    host = _normalize_host(host)
    port = _normalize_port(port)
    wait_seconds = _normalize_wait_seconds(wait_seconds)
    log_level = _normalize_log_level(log_level)
    forwarded_allow_ips = _normalize_forwarded_allow_ips(forwarded_allow_ips)

    base_url = f"http://{host}:{port}"
    python = _python_executable()
    env = os.environ.copy()
    env["HOST"] = host
    env["PORT"] = str(port)
    env["LOG_LEVEL"] = log_level
    env["FORWARDED_ALLOW_IPS"] = forwarded_allow_ips

    log_dir = ROOT / ".tmp"
    log_dir.mkdir(parents=True, exist_ok=True)
    uvicorn_command = _build_uvicorn_command(
        python=python,
        host=host,
        port=port,
        log_level=log_level,
        forwarded_allow_ips=forwarded_allow_ips,
    )
    with tempfile.NamedTemporaryFile(
        mode="w+",
        encoding="utf-8",
        errors="replace",
        delete=False,
        dir=str(log_dir),
        prefix="smoke_check_",
        suffix=".log",
    ) as log_file:
        log_path = Path(log_file.name)
        process = subprocess.Popen(
            uvicorn_command,
            cwd=str(ROOT),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )

    try:
        ok, error = _wait_for_backend(base_url, wait_seconds)
        if not ok:
            output = ""
            try:
                output = log_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
            raise RuntimeError(f"backend did not become healthy: {error}\n{output}")

        _check_api_root(base_url)
        _check_frontend_dist()
        print("Smoke check passed:")
        print(f"- Backend healthy: {base_url}/health")
        print(f"- API root healthy: {base_url}/api")
        print("- Frontend build output present: web/frontend/dist")
        return 0
    except Exception as exc:
        print(f"Smoke check failed: {exc}", file=sys.stderr)
        return 1
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        try:
            log_path.unlink(missing_ok=True)
        except OSError:
            pass


def _build_uvicorn_command(
    *,
    python: str,
    host: str,
    port: int,
    log_level: str,
    forwarded_allow_ips: str,
) -> list[str]:
    return [
        python,
        "-m",
        "uvicorn",
        "web.main:app",
        "--host",
        host,
        "--port",
        str(port),
        "--log-level",
        log_level,
        "--proxy-headers",
        f"--forwarded-allow-ips={forwarded_allow_ips}",
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the local Writ smoke check.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--wait-seconds", type=int, default=60)
    parser.add_argument(
        "--log-level",
        default=_env_value("LOG_LEVEL", "info"),
        help="uvicorn log level (env: LOG_LEVEL)",
    )
    parser.add_argument(
        "--forwarded-allow-ips",
        default=_env_value("FORWARDED_ALLOW_IPS", "*"),
        help="uvicorn --forwarded-allow-ips (env: FORWARDED_ALLOW_IPS)",
    )
    args = parser.parse_args()
    try:
        return run_smoke(
            args.host,
            args.port,
            args.wait_seconds,
            args.log_level,
            args.forwarded_allow_ips,
        )
    except ValueError as exc:
        print(f"Invalid argument: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
