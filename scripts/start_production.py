"""Production entrypoint for the Writ Web/API app."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def prepare_runtime_dirs() -> None:
    db_dir = Path(os.environ.get("DB_DIR", ROOT / "data"))
    log_dir = Path(os.environ.get("LOG_DIR", ROOT / "logs"))
    db_dir.mkdir(parents=True, exist_ok=True)
    (db_dir / "backups").mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)


def main() -> int:
    prepare_runtime_dirs()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(
        "web.main:app",
        host=host,
        port=port,
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips=os.environ.get("FORWARDED_ALLOW_IPS", "*"),
        log_level=os.environ.get("LOG_LEVEL", "info").lower(),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
