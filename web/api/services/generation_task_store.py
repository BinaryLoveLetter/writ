"""Persistent generation task snapshots.

The store keeps runtime metadata only: task ids, config values, progress
numbers, timestamps and error categories. It must not store API keys, prompts
or chapter manuscript text.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

from web.api.services.novel_generator import GenerationConfig, TaskProgress, _model_to_dict
import web.database as db


SECRET_PATTERNS = [
    re.compile(r"sk-(?:cp|ant|proj)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]


TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
GENERATION_TASK_LEASE_SECONDS = 120


def redact_sensitive_text(value: str) -> str:
    """Redact common API key shapes from runtime metadata."""
    cleaned = value
    for pattern in SECRET_PATTERNS:
        cleaned = pattern.sub("[redacted-secret]", cleaned)
    return cleaned


def sanitize_runtime_metadata(value: Any) -> Any:
    """Recursively sanitize runtime metadata before persistence."""
    if isinstance(value, str):
        return redact_sensitive_text(value)
    if isinstance(value, list):
        return [sanitize_runtime_metadata(item) for item in value]
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if (
                any(token in lowered for token in ("api_key", "apikey", "secret", "password"))
                or ("token" in lowered and isinstance(item, str))
            ):
                sanitized[key] = "[redacted-secret]"
            elif any(token in lowered for token in ("prompt", "content", "manuscript", "payload", "body", "text")):
                sanitized[key] = "[redacted-content]"
            else:
                sanitized[key] = sanitize_runtime_metadata(item)
        return sanitized
    return value


def _json_dumps(value: Any) -> str:
    return json.dumps(sanitize_runtime_metadata(value), ensure_ascii=False)


def _json_loads(value: str | None, fallback: Any) -> Any:
    try:
        parsed = json.loads(value or "")
    except (TypeError, json.JSONDecodeError):
        return fallback
    return parsed


def _dt_to_iso(value: Any) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GenerationTaskStore:
    """SQLite-backed task snapshot store."""

    def ensure_schema(self) -> None:
        db.DB_DIR.mkdir(parents=True, exist_ok=True)
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS generation_tasks (
                id TEXT PRIMARY KEY,
                novel_id TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                config_json TEXT DEFAULT '{}',
                progress_json TEXT DEFAULT '{}',
                current_chapter INTEGER DEFAULT 0,
                total_chapters INTEGER DEFAULT 0,
                completed_chapters TEXT DEFAULT '[]',
                failed_chapters TEXT DEFAULT '[]',
                progress_percent REAL DEFAULT 0,
                error_message TEXT DEFAULT '',
                started_at TEXT,
                last_update_at TEXT,
                completed_at TEXT,
                lease_owner TEXT DEFAULT '',
                lease_expires_at TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
            )"""
        )
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS generation_task_events (
                id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                novel_id TEXT,
                event_type TEXT NOT NULL,
                severity TEXT DEFAULT 'info',
                chapter_number INTEGER,
                message TEXT DEFAULT '',
                payload_json TEXT DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES generation_tasks(id) ON DELETE CASCADE,
                FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE SET NULL
            )"""
        )
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_tasks_novel ON generation_tasks(novel_id)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_tasks_status ON generation_tasks(status)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_tasks_updated ON generation_tasks(updated_at)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_tasks_lease ON generation_tasks(status, lease_expires_at)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_task_events_task ON generation_task_events(task_id, created_at)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_task_events_novel ON generation_task_events(novel_id, created_at)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_generation_task_events_type ON generation_task_events(event_type)")

    def upsert_task_snapshot(
        self,
        task_id: str,
        config: GenerationConfig | dict[str, Any] | None,
        progress: TaskProgress,
    ) -> dict[str, Any]:
        self.ensure_schema()
        config_dict = _model_to_dict(config) if isinstance(config, GenerationConfig) else dict(config or {})
        progress_dict = _model_to_dict(progress)
        novel_id = config_dict.get("novel_id")
        stored_novel_id = novel_id if _novel_exists(novel_id) else None
        status = progress.status.value if hasattr(progress.status, "value") else str(progress.status)
        now = _utc_now()
        db.execute_query(
            """INSERT INTO generation_tasks
               (id, novel_id, status, config_json, progress_json, current_chapter,
                total_chapters, completed_chapters, failed_chapters, progress_percent,
                error_message, started_at, last_update_at, completed_at, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 novel_id = excluded.novel_id,
                 status = excluded.status,
                 config_json = excluded.config_json,
                 progress_json = excluded.progress_json,
                 current_chapter = excluded.current_chapter,
                 total_chapters = excluded.total_chapters,
                 completed_chapters = excluded.completed_chapters,
                 failed_chapters = excluded.failed_chapters,
                 progress_percent = excluded.progress_percent,
                 error_message = excluded.error_message,
                 started_at = COALESCE(generation_tasks.started_at, excluded.started_at),
                 last_update_at = excluded.last_update_at,
                 completed_at = excluded.completed_at,
                 updated_at = excluded.updated_at""",
            (
                task_id,
                stored_novel_id,
                status,
                _json_dumps(config_dict),
                _json_dumps(progress_dict),
                int(progress.current_chapter or 0),
                int(progress.total_chapters or 0),
                _json_dumps(progress.completed_chapters),
                _json_dumps(progress.failed_chapters),
                float(progress.progress_percent or 0),
                redact_sensitive_text(progress.error_message or ""),
                _dt_to_iso(progress.started_at),
                _dt_to_iso(progress.last_update_at) or now,
                _dt_to_iso(progress.completed_at),
                now,
                now,
            ),
        )
        return self.get_task(task_id) or {}

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        self.ensure_schema()
        return self._row_to_record(db.fetch_one("SELECT * FROM generation_tasks WHERE id = ?", (task_id,)))

    def list_tasks(self) -> list[dict[str, Any]]:
        self.ensure_schema()
        rows = db.fetch_all("SELECT * FROM generation_tasks ORDER BY updated_at DESC, created_at DESC")
        return [self._row_to_record(row) for row in rows]

    def record_event(
        self,
        task_id: str,
        event_type: str,
        *,
        novel_id: str | None = None,
        severity: str = "info",
        chapter_number: int | None = None,
        message: str = "",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.ensure_schema()
        event_id = str(uuid4())
        created_at = _utc_now()
        clean_message = redact_sensitive_text(message or "")[:500]
        stored_novel_id = novel_id if _novel_exists(novel_id) else None
        db.execute_query(
            """INSERT INTO generation_task_events
               (id, task_id, novel_id, event_type, severity, chapter_number,
                message, payload_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event_id,
                task_id,
                stored_novel_id,
                event_type,
                severity,
                chapter_number,
                clean_message,
                _json_dumps(payload or {}),
                created_at,
            ),
        )
        return {
            "id": event_id,
            "task_id": task_id,
            "novel_id": stored_novel_id,
            "event_type": event_type,
            "severity": severity,
            "chapter_number": chapter_number,
            "message": clean_message,
            "payload": sanitize_runtime_metadata(payload or {}),
            "created_at": created_at,
        }

    def list_events(self, task_id: str, limit: int = 50) -> list[dict[str, Any]]:
        self.ensure_schema()
        safe_limit = max(1, min(int(limit or 50), 200))
        rows = db.fetch_all(
            """SELECT * FROM generation_task_events
               WHERE task_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (task_id, safe_limit),
        )
        return [self._event_row_to_record(row) for row in rows]

    def list_recent_events(
        self,
        *,
        novel_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        self.ensure_schema()
        safe_limit = max(1, min(int(limit or 100), 200))
        if novel_id:
            rows = db.fetch_all(
                """SELECT * FROM generation_task_events
                   WHERE novel_id = ?
                   ORDER BY created_at DESC
                   LIMIT ?""",
                (novel_id, safe_limit),
            )
        else:
            rows = db.fetch_all(
                """SELECT * FROM generation_task_events
                   ORDER BY created_at DESC
                   LIMIT ?""",
                (safe_limit,),
            )
        return [self._event_row_to_record(row) for row in rows]

    def event_summary(self, task_id: str) -> dict[str, Any]:
        self.ensure_schema()
        rows = db.fetch_all(
            """SELECT severity, COUNT(*) AS count
               FROM generation_task_events
               WHERE task_id = ?
               GROUP BY severity""",
            (task_id,),
        )
        counts = {row["severity"]: int(row["count"] or 0) for row in rows}
        recent = self.list_events(task_id, limit=5)
        phase_review_row = db.fetch_one(
            """SELECT COUNT(*) AS count
               FROM generation_task_events
               WHERE task_id = ? AND event_type = 'phase_review_completed'""",
            (task_id,),
        )
        phase_review_completed_count = int((phase_review_row or {}).get("count") or 0)
        phase_review_latest = None
        if phase_review_completed_count:
            phase_review_latest = next(
                (
                    event
                    for event in self.list_events(task_id, limit=20)
                    if event.get("event_type") == "phase_review_completed"
                ),
                None,
            )
        return {
            "event_count": sum(counts.values()),
            "error_count": counts.get("error", 0),
            "warning_count": counts.get("warning", 0),
            "recent_events": recent,
            "phase_review": {
                "completed": phase_review_completed_count > 0,
                "completed_count": phase_review_completed_count,
                "latest_event": phase_review_latest,
                "content_included": False,
                "llm_calls": False,
            },
        }

    def acquire_task_lease(
        self,
        task_id: str,
        *,
        lease_owner: str,
        ttl_seconds: int = GENERATION_TASK_LEASE_SECONDS,
    ) -> bool:
        """Claim a generation task lease for this process."""

        self.ensure_schema()
        if not lease_owner:
            raise ValueError("lease_owner is required")
        now = _utc_now()
        conn = db.get_connection()
        cursor = conn.execute(
            """UPDATE generation_tasks
               SET lease_owner = ?, lease_expires_at = ?
               WHERE id = ?
                 AND status NOT IN ('completed', 'completed_with_issues', 'failed', 'cancelled')
                 AND (
                   lease_owner = ''
                   OR lease_owner = ?
                   OR lease_expires_at = ''
                   OR lease_expires_at IS NULL
                   OR lease_expires_at <= ?
                 )""",
            (lease_owner, _utc_after(ttl_seconds), task_id, lease_owner, now),
        )
        conn.commit()
        return cursor.rowcount == 1

    def refresh_task_lease(
        self,
        task_id: str,
        *,
        lease_owner: str,
        ttl_seconds: int = GENERATION_TASK_LEASE_SECONDS,
    ) -> bool:
        """Extend a generation task lease owned by this process."""

        self.ensure_schema()
        if not lease_owner:
            raise ValueError("lease_owner is required")
        conn = db.get_connection()
        cursor = conn.execute(
            """UPDATE generation_tasks
               SET lease_expires_at = ?
               WHERE id = ? AND lease_owner = ?""",
            (_utc_after(ttl_seconds), task_id, lease_owner),
        )
        conn.commit()
        return cursor.rowcount == 1

    def release_task_lease(self, task_id: str, *, lease_owner: str) -> bool:
        """Release a generation task lease owned by this process."""

        self.ensure_schema()
        if not lease_owner:
            raise ValueError("lease_owner is required")
        conn = db.get_connection()
        cursor = conn.execute(
            """UPDATE generation_tasks
               SET lease_owner = '', lease_expires_at = ''
               WHERE id = ? AND lease_owner = ?""",
            (task_id, lease_owner),
        )
        conn.commit()
        return cursor.rowcount == 1

    def _row_to_record(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        if not row:
            return None
        config = _json_loads(row.get("config_json"), {})
        progress = _json_loads(row.get("progress_json"), {})
        completed = _json_loads(row.get("completed_chapters"), [])
        failed = _json_loads(row.get("failed_chapters"), [])
        status = row.get("status") or progress.get("status") or "unknown"
        return {
            "task_id": row["id"],
            "novel_id": row.get("novel_id") or config.get("novel_id"),
            "status": status,
            "is_done": status in TERMINAL_STATUSES,
            "can_control": False,
            "persisted": True,
            "recovered_from_db": True,
            "progress_percent": float(row.get("progress_percent") or 0),
            "current_chapter": int(row.get("current_chapter") or 0),
            "total_chapters": int(row.get("total_chapters") or 0),
            "completed_chapters": len(completed) if isinstance(completed, list) else int(completed or 0),
            "failed_chapters": len(failed) if isinstance(failed, list) else int(failed or 0),
            "completed_chapter_numbers": completed if isinstance(completed, list) else [],
            "failed_chapter_numbers": failed if isinstance(failed, list) else [],
            "estimated_time_remaining": progress.get("estimated_time_remaining"),
            "started_at": row.get("started_at"),
            "last_update_at": row.get("last_update_at"),
            "completed_at": row.get("completed_at"),
            "lease": {
                "leased": _is_lease_active(row),
                "expires_at": row.get("lease_expires_at") or "",
            },
            "error_message": row.get("error_message") or None,
            "config": config,
            "updated_at": row.get("updated_at"),
        }

    def _event_row_to_record(self, row: dict[str, Any]) -> dict[str, Any]:
        payload = _json_loads(row.get("payload_json"), {})
        return {
            "id": row["id"],
            "task_id": row.get("task_id"),
            "novel_id": row.get("novel_id"),
            "event_type": row.get("event_type") or "",
            "severity": row.get("severity") or "info",
            "chapter_number": row.get("chapter_number"),
            "message": row.get("message") or "",
            "payload": payload if isinstance(payload, dict) else {},
            "created_at": row.get("created_at") or "",
        }


def _utc_after(seconds: int) -> str:
    safe_seconds = max(1, int(seconds or GENERATION_TASK_LEASE_SECONDS))
    return (datetime.now(timezone.utc) + timedelta(seconds=safe_seconds)).isoformat()


def _is_lease_active(row: dict[str, Any]) -> bool:
    lease_expires_at = _parse_datetime(row.get("lease_expires_at") or "")
    if not lease_expires_at:
        return False
    return lease_expires_at > datetime.now(timezone.utc)


def _parse_datetime(value: str) -> datetime | None:
    if not value:
        return None
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _novel_exists(novel_id: Any) -> bool:
    if not novel_id:
        return False
    try:
        return bool(db.fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)))
    except Exception as e:
        logger.warning("验证小说存在性失败: %s", e)
        return False
