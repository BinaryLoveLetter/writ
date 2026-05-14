"""批量生成任务持久化存储。

仅保存运行时元数据：batch_id、配置值、进度数字、时间戳和错误类别。
禁止存储 API key、prompt 或章节正文文本。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)

from web.api.services.generation_task_store import (
    _json_dumps,
    _json_loads,
    _utc_now,
    sanitize_runtime_metadata,
    redact_sensitive_text,
)

BATCH_STATUSES = {
    "pending", "running", "paused", "cancelling",
    "cancelled", "completed", "completed_with_issues", "failed",
}
BATCH_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}
ITEM_STATUSES = {
    "pending", "running", "paused", "completed",
    "completed_with_issues", "failed", "cancelled",
}
ITEM_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}


class GenerationBatchStore:
    """SQLite 批量任务快照存储。"""

    def ensure_schema(self) -> None:
        import web.database as db
        db.DB_DIR.mkdir(parents=True, exist_ok=True)
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS generation_batches (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                total_items INTEGER DEFAULT 0,
                completed_items INTEGER DEFAULT 0,
                failed_items INTEGER DEFAULT 0,
                running_items INTEGER DEFAULT 0,
                concurrency INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                started_at TEXT,
                completed_at TEXT,
                metadata_json TEXT DEFAULT '{}',
                error_summary TEXT DEFAULT ''
            )"""
        )
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS generation_batch_items (
                id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL,
                novel_id TEXT NOT NULL,
                task_id TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                order_index INTEGER DEFAULT 0,
                config_json TEXT DEFAULT '{}',
                completed_chapters TEXT DEFAULT '[]',
                failed_chapters TEXT DEFAULT '[]',
                publish_readiness_score REAL,
                export_status TEXT DEFAULT '',
                error_summary TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (batch_id) REFERENCES generation_batches(id) ON DELETE CASCADE,
                FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
            )"""
        )
        db.execute_query(
            """CREATE TABLE IF NOT EXISTS generation_batch_events (
                id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL,
                novel_id TEXT,
                task_id TEXT,
                event_type TEXT NOT NULL,
                severity TEXT DEFAULT 'info',
                message TEXT DEFAULT '',
                payload_json TEXT DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (batch_id) REFERENCES generation_batches(id) ON DELETE CASCADE
            )"""
        )
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_gen_batches_status ON generation_batches(status)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_gen_batch_items_batch ON generation_batch_items(batch_id)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_gen_batch_items_status ON generation_batch_items(batch_id, status)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_gen_batch_items_novel ON generation_batch_items(novel_id)")
        db.execute_query("CREATE INDEX IF NOT EXISTS idx_gen_batch_events_batch ON generation_batch_events(batch_id, created_at)")

    def create_batch(
        self,
        name: str = "",
        *,
        concurrency: int = 1,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.ensure_schema()
        import web.database as db
        batch_id = str(uuid4())
        now = _utc_now()
        safe_concurrency = max(1, min(int(concurrency or 1), 2))
        db.execute_query(
            """INSERT INTO generation_batches
               (id, name, status, concurrency, total_items, completed_items,
                failed_items, running_items, created_at, updated_at, metadata_json)
               VALUES (?, ?, 'pending', ?, 0, 0, 0, 0, ?, ?, ?)""",
            (
                batch_id,
                str(name or ""),
                safe_concurrency,
                now,
                now,
                _json_dumps(metadata or {}),
            ),
        )
        return self.get_batch(batch_id) or {}

    def get_batch(self, batch_id: str) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        return self._batch_row_to_record(
            db.fetch_one("SELECT * FROM generation_batches WHERE id = ?", (batch_id,))
        )

    def list_batches(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        self.ensure_schema()
        import web.database as db
        safe_limit = max(1, min(int(limit or 50), 200))
        if status:
            if status not in BATCH_STATUSES:
                raise ValueError(f"无效的批次状态: {status}")
            rows = db.fetch_all(
                """SELECT * FROM generation_batches
                   WHERE status = ?
                   ORDER BY updated_at DESC, created_at DESC
                   LIMIT ?""",
                (status, safe_limit),
            )
        else:
            rows = db.fetch_all(
                """SELECT * FROM generation_batches
                   ORDER BY updated_at DESC, created_at DESC
                   LIMIT ?""",
                (safe_limit,),
            )
        return [self._batch_row_to_record(row) for row in rows]

    def delete_batch(self, batch_id: str) -> bool:
        self.ensure_schema()
        import web.database as db
        batch = self.get_batch(batch_id)
        if not batch:
            return False
        if batch["status"] not in BATCH_TERMINAL_STATUSES:
            raise ValueError("只能删除已结束的批次")
        conn = db.get_connection()
        conn.execute("DELETE FROM generation_batch_events WHERE batch_id = ?", (batch_id,))
        conn.execute("DELETE FROM generation_batch_items WHERE batch_id = ?", (batch_id,))
        conn.execute("DELETE FROM generation_batches WHERE id = ?", (batch_id,))
        conn.commit()
        return True

    def cleanup_terminal_batches(self, *, keep_latest: int = 20) -> dict[str, Any]:
        self.ensure_schema()
        import web.database as db
        safe_keep = max(0, min(int(keep_latest or 20), 200))
        placeholders = ",".join("?" for _ in sorted(BATCH_TERMINAL_STATUSES))
        rows = db.fetch_all(
            f"""SELECT id FROM generation_batches
                WHERE status IN ({placeholders})
                ORDER BY updated_at DESC, created_at DESC""",
            tuple(sorted(BATCH_TERMINAL_STATUSES)),
        )
        delete_ids = [row["id"] for row in rows[safe_keep:]]
        for batch_id in delete_ids:
            self.delete_batch(batch_id)
        return {
            "deleted_count": len(delete_ids),
            "kept_latest": safe_keep,
            "deleted_batch_ids": delete_ids,
        }

    def update_batch_status(
        self,
        batch_id: str,
        status: str,
        *,
        error_summary: str = "",
    ) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        if status not in BATCH_STATUSES:
            raise ValueError(f"无效的批次状态: {status}")
        now = _utc_now()
        updates = ["status = ?", "updated_at = ?"]
        params: list[Any] = [status, now]
        if status == "running":
            conn = db.get_connection()
            cursor = conn.execute(
                "UPDATE generation_batches SET started_at = COALESCE(started_at, ?), "
                "status = ?, updated_at = ?, error_summary = ? "
                "WHERE id = ?",
                (now, status, now, redact_sensitive_text(error_summary or ""), batch_id),
            )
            conn.commit()
            return self.get_batch(batch_id)
        if status in BATCH_TERMINAL_STATUSES:
            updates.append("completed_at = ?")
            params.append(now)
        if error_summary:
            updates.append("error_summary = ?")
            params.append(redact_sensitive_text(error_summary or ""))
        params.append(batch_id)
        db.execute_query(
            f"UPDATE generation_batches SET {', '.join(updates)} WHERE id = ?",
            tuple(params),
        )
        return self.get_batch(batch_id)

    def update_batch_counts(
        self,
        batch_id: str,
        *,
        total_items: int | None = None,
        completed_items: int | None = None,
        failed_items: int | None = None,
        running_items: int | None = None,
    ) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        imports = []
        params: list[Any] = []
        if total_items is not None:
            imports.append("total_items = ?")
            params.append(int(total_items))
        if completed_items is not None:
            imports.append("completed_items = ?")
            params.append(int(completed_items))
        if failed_items is not None:
            imports.append("failed_items = ?")
            params.append(int(failed_items))
        if running_items is not None:
            imports.append("running_items = ?")
            params.append(int(running_items))
        if not imports:
            return self.get_batch(batch_id)
        imports.append("updated_at = ?")
        params.append(_utc_now())
        params.append(batch_id)
        db.execute_query(
            f"UPDATE generation_batches SET {', '.join(imports)} WHERE id = ?",
            tuple(params),
        )
        return self.get_batch(batch_id)

    def add_item(
        self,
        batch_id: str,
        novel_id: str,
        *,
        order_index: int = 0,
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        item_id = str(uuid4())
        now = _utc_now()
        db.execute_query(
            """INSERT INTO generation_batch_items
               (id, batch_id, novel_id, status, order_index,
                config_json, created_at, updated_at)
               VALUES (?, ?, ?, 'pending', ?, ?, ?, ?)""",
            (
                item_id,
                batch_id,
                novel_id,
                int(order_index or 0),
                _json_dumps(config or {}),
                now,
                now,
            ),
        )
        self._recalc_batch_totals(batch_id)
        return self.get_item(item_id)

    def get_item(self, item_id: str) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        return self._item_row_to_record(
            db.fetch_one("SELECT * FROM generation_batch_items WHERE id = ?", (item_id,))
        )

    def list_items(self, batch_id: str) -> list[dict[str, Any]]:
        self.ensure_schema()
        import web.database as db
        rows = db.fetch_all(
            "SELECT * FROM generation_batch_items WHERE batch_id = ? ORDER BY order_index ASC",
            (batch_id,),
        )
        return [self._item_row_to_record(row) for row in rows]

    def update_item_status(
        self,
        item_id: str,
        status: str,
        *,
        task_id: str | None = None,
        completed_chapters: list[int] | None = None,
        failed_chapters: list[int] | None = None,
        publish_readiness_score: float | None = None,
        export_status: str | None = None,
        error_summary: str = "",
    ) -> dict[str, Any] | None:
        self.ensure_schema()
        import web.database as db
        if status not in ITEM_STATUSES:
            raise ValueError(f"无效的 item 状态: {status}")
        now = _utc_now()
        imports = ["status = ?", "updated_at = ?"]
        params: list[Any] = [status, now]
        if task_id is not None:
            imports.append("task_id = ?")
            params.append(str(task_id))
        if completed_chapters is not None:
            imports.append("completed_chapters = ?")
            params.append(_json_dumps(completed_chapters))
        if failed_chapters is not None:
            imports.append("failed_chapters = ?")
            params.append(_json_dumps(failed_chapters))
        if publish_readiness_score is not None:
            imports.append("publish_readiness_score = ?")
            params.append(float(publish_readiness_score))
        if export_status is not None:
            imports.append("export_status = ?")
            params.append(str(export_status))
        if error_summary:
            imports.append("error_summary = ?")
            params.append(redact_sensitive_text(error_summary))
        params.append(item_id)
        db.execute_query(
            f"UPDATE generation_batch_items SET {', '.join(imports)} WHERE id = ?",
            tuple(params),
        )
        item = self.get_item(item_id)
        if item:
            self._recalc_batch_totals(item.get("batch_id", ""))
        return item

    def record_event(
        self,
        batch_id: str,
        event_type: str,
        *,
        novel_id: str | None = None,
        task_id: str | None = None,
        severity: str = "info",
        message: str = "",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.ensure_schema()
        import web.database as db
        event_id = str(uuid4())
        created_at = _utc_now()
        clean_message = redact_sensitive_text(message or "")[:500]
        db.execute_query(
            """INSERT INTO generation_batch_events
               (id, batch_id, novel_id, task_id, event_type, severity,
                message, payload_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event_id,
                batch_id,
                novel_id,
                task_id,
                event_type,
                severity,
                clean_message,
                _json_dumps(payload or {}),
                created_at,
            ),
        )
        return {
            "id": event_id,
            "batch_id": batch_id,
            "novel_id": novel_id,
            "task_id": task_id,
            "event_type": event_type,
            "severity": severity,
            "message": clean_message,
            "payload": sanitize_runtime_metadata(payload or {}),
            "created_at": created_at,
        }

    def list_events(
        self,
        batch_id: str,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        self.ensure_schema()
        import web.database as db
        safe_limit = max(1, min(int(limit or 100), 200))
        rows = db.fetch_all(
            """SELECT * FROM generation_batch_events
               WHERE batch_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (batch_id, safe_limit),
        )
        return [self._event_row_to_record(row) for row in rows]

    def _recalc_batch_totals(self, batch_id: str) -> None:
        import web.database as db
        counts = db.fetch_all(
            """SELECT status, COUNT(*) as cnt
               FROM generation_batch_items
               WHERE batch_id = ?
               GROUP BY status""",
            (batch_id,),
        )
        cmap = {row["status"]: int(row["cnt"] or 0) for row in counts}
        total = sum(cmap.values())
        completed = cmap.get("completed", 0) + cmap.get("completed_with_issues", 0)
        failed = cmap.get("failed", 0)
        running = cmap.get("running", 0)
        now = _utc_now()
        db.execute_query(
            """UPDATE generation_batches
               SET total_items = ?, completed_items = ?, failed_items = ?,
                   running_items = ?, updated_at = ?
               WHERE id = ?""",
            (total, completed, failed, running, now, batch_id),
        )

    def _batch_row_to_record(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        if not row:
            return None
        status = row.get("status") or "pending"
        metadata = _json_loads(row.get("metadata_json"), {})
        return {
            "batch_id": row["id"],
            "name": row.get("name") or "",
            "status": status,
            "is_done": status in BATCH_TERMINAL_STATUSES,
            "total_items": int(row.get("total_items") or 0),
            "completed_items": int(row.get("completed_items") or 0),
            "failed_items": int(row.get("failed_items") or 0),
            "running_items": int(row.get("running_items") or 0),
            "concurrency": int(row.get("concurrency") or 1),
            "created_at": row.get("created_at") or "",
            "updated_at": row.get("updated_at") or "",
            "started_at": row.get("started_at"),
            "completed_at": row.get("completed_at"),
            "metadata": metadata,
            "cost_estimate": metadata.get("cost_estimate") if isinstance(metadata, dict) else None,
            "error_summary": row.get("error_summary") or "",
        }

    def _item_row_to_record(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        if not row:
            return None
        completed_raw = _json_loads(row.get("completed_chapters"), [])
        failed_raw = _json_loads(row.get("failed_chapters"), [])
        completed_list = completed_raw if isinstance(completed_raw, list) else []
        failed_list = failed_raw if isinstance(failed_raw, list) else []
        return {
            "item_id": row["id"],
            "batch_id": row.get("batch_id") or "",
            "novel_id": row.get("novel_id") or "",
            "task_id": row.get("task_id") or "",
            "status": row.get("status") or "pending",
            "order_index": int(row.get("order_index") or 0),
            "config": _json_loads(row.get("config_json"), {}),
            "completed_chapters": completed_list,
            "failed_chapters": failed_list,
            "completed_chapter_count": len(completed_list),
            "failed_chapter_count": len(failed_list),
            "publish_readiness_score": row.get("publish_readiness_score"),
            "export_status": row.get("export_status") or "",
            "error_summary": row.get("error_summary") or "",
            "created_at": row.get("created_at") or "",
            "updated_at": row.get("updated_at") or "",
        }

    def _event_row_to_record(self, row: dict[str, Any] | None) -> dict[str, Any]:
        if not row:
            return {}
        payload = _json_loads(row.get("payload_json"), {})
        return {
            "id": row["id"],
            "batch_id": row.get("batch_id") or "",
            "novel_id": row.get("novel_id"),
            "task_id": row.get("task_id"),
            "event_type": row.get("event_type") or "",
            "severity": row.get("severity") or "info",
            "message": row.get("message") or "",
            "payload": payload if isinstance(payload, dict) else {},
            "created_at": row.get("created_at") or "",
        }
