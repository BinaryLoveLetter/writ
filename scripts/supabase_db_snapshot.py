"""Upload or restore the SQLite database snapshot via Supabase Storage.

Required environment variables:
  SUPABASE_DB_SYNC_ENABLED=true
  SUPABASE_URL=https://<project-ref>.supabase.co
  SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
  SUPABASE_DB_BUCKET=writ-data

Optional:
  SUPABASE_DB_OBJECT=novel_writer.db.gz
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from web.api.services.supabase_db_sync import (  # noqa: E402
    download_database_snapshot,
    upload_database_snapshot,
)
from web.database import DB_PATH  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync the local SQLite DB with Supabase Storage.")
    parser.add_argument("action", choices=["upload", "download"], help="Snapshot action to run.")
    parser.add_argument(
        "--db-path",
        default=str(DB_PATH),
        help=f"SQLite database path. Defaults to {DB_PATH}",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow download to replace an existing local database.",
    )
    args = parser.parse_args()

    db_path = Path(args.db_path)
    if args.action == "upload":
        result = upload_database_snapshot(db_path)
    else:
        result = download_database_snapshot(db_path, overwrite=args.overwrite)

    print(result)
    return 0 if result.get("success") or result.get("skipped") else 1


if __name__ == "__main__":
    raise SystemExit(main())
