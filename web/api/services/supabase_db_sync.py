"""Supabase Storage snapshot sync for the SQLite database.

This keeps the app usable on hosts without a persistent disk. The app still
uses SQLite at runtime, while compressed database snapshots live in Supabase
Storage and can be restored on startup.
"""

from __future__ import annotations

import gzip
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger(__name__)


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def sync_enabled() -> bool:
    return _truthy(os.environ.get("SUPABASE_DB_SYNC_ENABLED"))


def _required_env() -> tuple[str, str, str, str]:
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    bucket = os.environ.get("SUPABASE_DB_BUCKET") or "writ-data"
    object_name = os.environ.get("SUPABASE_DB_OBJECT") or "novel_writer.db.gz"
    missing = [
        name
        for name, value in (
            ("SUPABASE_URL", url),
            ("SUPABASE_SERVICE_ROLE_KEY", key),
            ("SUPABASE_DB_BUCKET", bucket),
            ("SUPABASE_DB_OBJECT", object_name),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing Supabase DB sync env vars: {', '.join(missing)}")
    return url, key, bucket, object_name.lstrip("/")


def _headers(key: str, *, content_type: Optional[str] = None) -> dict[str, str]:
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def _object_url(url: str, bucket: str, object_name: str) -> str:
    return f"{url}/storage/v1/object/{bucket}/{object_name}"


def _compress_database(source: Path, target_gz: Path) -> None:
    with source.open("rb") as src, gzip.open(target_gz, "wb", compresslevel=6) as dst:
        shutil.copyfileobj(src, dst, length=1024 * 1024)


def _decompress_database(source_gz: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(source_gz, "rb") as src, target.open("wb") as dst:
        shutil.copyfileobj(src, dst, length=1024 * 1024)


def upload_database_snapshot(db_path: str | Path, *, object_name: str | None = None) -> dict:
    """Compress and upload a SQLite database snapshot to Supabase Storage."""
    if not sync_enabled():
        return {"success": False, "skipped": True, "reason": "SUPABASE_DB_SYNC_ENABLED is not enabled"}

    source = Path(db_path)
    if not source.exists():
        raise FileNotFoundError(f"Database file does not exist: {source}")

    url, key, bucket, default_object_name = _required_env()
    target_object = (object_name or default_object_name).lstrip("/")

    with tempfile.TemporaryDirectory() as tmp_dir:
        compressed = Path(tmp_dir) / "novel_writer.db.gz"
        _compress_database(source, compressed)
        upload_url = _object_url(url, bucket, target_object)
        with compressed.open("rb") as body:
            response = requests.post(
                upload_url,
                headers={
                    **_headers(key, content_type="application/gzip"),
                    "x-upsert": "true",
                },
                data=body,
                timeout=(20, 1800),
            )
        response.raise_for_status()

    logger.info("Uploaded SQLite snapshot to Supabase Storage: bucket=%s object=%s", bucket, target_object)
    return {
        "success": True,
        "bucket": bucket,
        "object": target_object,
        "source_size": source.stat().st_size,
    }


def download_database_snapshot(db_path: str | Path, *, overwrite: bool = False) -> dict:
    """Download and restore a compressed SQLite database snapshot."""
    if not sync_enabled():
        return {"success": False, "skipped": True, "reason": "SUPABASE_DB_SYNC_ENABLED is not enabled"}

    target = Path(db_path)
    if target.exists() and not overwrite:
        return {"success": False, "skipped": True, "reason": "database already exists"}

    url, key, bucket, object_name = _required_env()
    download_url = _object_url(url, bucket, object_name)

    with tempfile.TemporaryDirectory() as tmp_dir:
        compressed = Path(tmp_dir) / "novel_writer.db.gz"
        with requests.get(download_url, headers=_headers(key), stream=True, timeout=(20, 1800)) as response:
            if response.status_code == 404:
                return {"success": False, "skipped": True, "reason": "snapshot object not found"}
            response.raise_for_status()
            with compressed.open("wb") as out:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        out.write(chunk)

        temp_target = target.with_suffix(target.suffix + ".restore_tmp")
        _decompress_database(compressed, temp_target)
        temp_target.replace(target)

    logger.info("Restored SQLite snapshot from Supabase Storage: bucket=%s object=%s", bucket, object_name)
    return {
        "success": True,
        "bucket": bucket,
        "object": object_name,
        "target": str(target),
        "target_size": target.stat().st_size,
    }
