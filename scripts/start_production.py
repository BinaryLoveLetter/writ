"""Production entrypoint for the Writ Web/API app."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

KNOWN_LOG_LEVELS = {"critical", "error", "warning", "info", "debug", "trace", "notset"}


def _env_value(name: str, default: str) -> str:
    value = os.environ.get(name)
    if value is None:
        return default
    value = value.strip()
    return value or default


def _env_int(name: str, default: int, min_value: int = 1, max_value: int = 65535) -> int:
    value = _env_value(name, str(default))
    try:
        parsed = int(value)
    except ValueError:
        return default

    if parsed < min_value:
        return min_value
    if parsed > max_value:
        return max_value
    return parsed


def _normalize_host(host: str) -> str:
    if host is None:
        raise ValueError("host is required")
    value = str(host).strip()
    if not value:
        raise ValueError("host cannot be empty")
    if any(char.isspace() for char in value):
        raise ValueError(f"invalid host containing whitespace: {host!r}")
    return value


def _normalize_port(port: int | str, default: int = 8000) -> int:
    if port is None:
        raise ValueError(f"port is required, using {default} failed")
    try:
        value = int(port)
    except (TypeError, ValueError):
        raise ValueError(f"invalid port: {port!r}")

    if value < 1 or value > 65535:
        raise ValueError(f"port out of range [1, 65535]: {value}")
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


def prepare_runtime_dirs() -> None:
    db_dir = Path(_env_value("DB_DIR", str(ROOT / "data")))
    log_dir = Path(_env_value("LOG_DIR", str(ROOT / "logs")))
    db_dir.mkdir(parents=True, exist_ok=True)
    (db_dir / "backups").mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)


def main() -> int:
    prepare_runtime_dirs()
    try:
        host = _normalize_host(_env_value("HOST", "0.0.0.0"))
        port = _normalize_port(_env_value("PORT", "8000"))
        log_level = _normalize_log_level(_env_value("LOG_LEVEL", "info"))
        forwarded_allow_ips = _normalize_forwarded_allow_ips(_env_value("FORWARDED_ALLOW_IPS", "*"))
    except ValueError as exc:
        print(f"Invalid start_production configuration: {exc}", file=sys.stderr)
        return 2

    uvicorn.run(
        "web.main:app",
        host=host,
        port=port,
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips=forwarded_allow_ips,
        log_level=log_level,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
