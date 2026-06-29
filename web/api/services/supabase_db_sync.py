"""Supabase Storage snapshot sync for the SQLite database.

This keeps the app usable on hosts without a persistent disk. The app still
uses SQLite at runtime, while compressed database snapshots live in Supabase
Storage and can be restored on startup.
"""

from __future__ import annotations

import gzip
import json
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger(__name__)
DEFAULT_CHUNK_SIZE = 40 * 1024 * 1024


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def sync_enabled() -> bool:
    return _truthy(_env_value("SUPABASE_DB_SYNC_ENABLED"))


def _required_env() -> tuple[str, str, str, str]:
    url = _env_value("SUPABASE_URL", "").rstrip("/")
    key = _env_value("SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = _env_value("SUPABASE_DB_BUCKET", "writ-data") or "writ-data"
    object_name = _env_value("SUPABASE_DB_OBJECT", "novel_writer.db.gz") or "novel_writer.db.gz"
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


def _upload_file(url: str, key: str, bucket: str, object_name: str, source: Path, content_type: str) -> None:
    upload_url = _object_url(url, bucket, object_name)
    with source.open("rb") as body:
        response = requests.post(
            upload_url,
            headers={
                **_headers(key, content_type=content_type),
                "x-upsert": "true",
            },
            data=body,
            timeout=(20, 1800),
        )
    if response.status_code >= 400:
        raise requests.HTTPError(
            f"{response.status_code} error uploading {object_name}: {response.text[:500]}",
            response=response,
        )


def _download_file(url: str, key: str, bucket: str, object_name: str, target: Path) -> bool:
    download_url = _object_url(url, bucket, object_name)
    with requests.get(download_url, headers=_headers(key), stream=True, timeout=(20, 1800)) as response:
        if response.status_code >= 400:
            body = response.text[:500]
            if response.status_code == 404 or "not_found" in body or "Object not found" in body:
                return False
            raise requests.HTTPError(
                f"{response.status_code} error downloading {object_name}: {body}",
                response=response,
            )
        with target.open("wb") as out:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    out.write(chunk)
    return True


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
        compressed_size = compressed.stat().st_size

        if compressed_size <= DEFAULT_CHUNK_SIZE:
            _upload_file(url, key, bucket, target_object, compressed, "application/gzip")
            uploaded_parts = 1
        else:
            uploaded_parts = 0
            part_names: list[str] = []
            with compressed.open("rb") as src:
                while True:
                    chunk = src.read(DEFAULT_CHUNK_SIZE)
                    if not chunk:
                        break
                    part_name = f"{target_object}.part{uploaded_parts:04d}"
                    part_path = Path(tmp_dir) / f"part{uploaded_parts:04d}"
                    part_path.write_bytes(chunk)
                    _upload_file(url, key, bucket, part_name, part_path, "application/octet-stream")
                    part_names.append(part_name)
                    uploaded_parts += 1

            manifest = {
                "version": 1,
                "object": target_object,
                "format": "gzip",
                "source_size": source.stat().st_size,
                "compressed_size": compressed_size,
                "chunk_size": DEFAULT_CHUNK_SIZE,
                "parts": part_names,
            }
            manifest_path = Path(tmp_dir) / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            _upload_file(
                url,
                key,
                bucket,
                f"{target_object}.manifest.json",
                manifest_path,
                "application/json",
            )

    logger.info("Uploaded SQLite snapshot to Supabase Storage: bucket=%s object=%s", bucket, target_object)
    return {
        "success": True,
        "bucket": bucket,
        "object": target_object,
        "source_size": source.stat().st_size,
        "uploaded_parts": uploaded_parts,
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
        direct_found = _download_file(url, key, bucket, object_name, compressed)
        if not direct_found:
            manifest_path = Path(tmp_dir) / "manifest.json"
            manifest_found = _download_file(url, key, bucket, f"{object_name}.manifest.json", manifest_path)
            if not manifest_found:
                return {"success": False, "skipped": True, "reason": "snapshot object not found"}

            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            with compressed.open("wb") as out:
                for part_name in manifest.get("parts", []):
                    part_path = Path(tmp_dir) / Path(part_name).name
                    _download_file(url, key, bucket, part_name, part_path)
                    with part_path.open("rb") as part:
                        shutil.copyfileobj(part, out, length=1024 * 1024)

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
