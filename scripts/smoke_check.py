"""Local smoke check for the Writ web app.

This check intentionally avoids real LLM calls. It verifies the repeatable
runtime baseline: backend boot, health endpoints, and frontend build output.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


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
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read().decode("utf-8")
        return json.loads(body)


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


def run_smoke(host: str, port: int, wait_seconds: int) -> int:
    base_url = f"http://{host}:{port}"
    python = _python_executable()
    env = os.environ.copy()
    env.setdefault("HOST", host)
    env.setdefault("PORT", str(port))

    log_dir = ROOT / ".tmp"
    log_dir.mkdir(parents=True, exist_ok=True)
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
            [python, "-m", "uvicorn", "web.main:app", "--host", host, "--port", str(port)],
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the local Writ smoke check.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--wait-seconds", type=int, default=60)
    args = parser.parse_args()
    return run_smoke(args.host, args.port, args.wait_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
