"""编辑器版本校验与原稿快照，复用既有修订表和回滚入口。"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Mapping
from uuid import uuid4

from web.database import get_connection


class ChapterVersionConflictError(ValueError):
    """当前章节已变化，不能用旧稿覆盖。"""

    def __init__(self, current_content_version: str):
        super().__init__("章节已在其他操作中更新；你的输入已保留，请核对最新章节后再保存。")
        self.detail = {
            "code": "chapter_version_conflict",
            "message": str(self),
            "current_content_version": current_content_version,
        }


def chapter_content_version(chapter: Mapping[str, Any]) -> str:
    """按正文、标题和章节身份生成不透明版本，不依赖秒级时间戳。"""
    fields = ("id", "novel_id", "chapter_number", "title", "content", "word_count")
    values = [chapter.get(field) for field in fields]
    serialized = json.dumps(values, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def create_empty_editor_chapter(
    novel_id: str, title: str, chapter_number: int | None = None,
) -> dict[str, Any]:
    """创建可编辑的空草稿，不把它当成成稿，也绝不清空已存在的章节。"""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT id FROM novels WHERE id = ?", (novel_id,)).fetchone() is None:
            raise LookupError("novel not found")
        if chapter_number is None:
            row = conn.execute(
                "SELECT MAX(chapter_number) FROM chapters WHERE novel_id = ?", (novel_id,),
            ).fetchone()
            chapter_number = int(row[0] or 0) + 1
        existing = conn.execute(
            "SELECT * FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, chapter_number),
        ).fetchone()
        if existing is not None:
            raise ChapterVersionConflictError(chapter_content_version(dict(existing)))
        chapter_id = f"{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}"
        conn.execute(
            """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (chapter_id, novel_id, chapter_number, title, "", 0),
        )
        conn.commit()
    except (sqlite3.Error, LookupError, ValueError, TypeError):
        conn.rollback()
        raise
    return {"chapter_id": chapter_id, "created": True, "saved": True, "draft": True}


def apply_editor_update(
    chapter_id: str,
    *,
    title: str,
    content: str,
    word_count: int,
    expected_content_version: str,
    source: str = "editor_save",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """在同一写事务内完成版本检查、保存旧稿与更新正文。"""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM chapters WHERE id = ?", (chapter_id,)).fetchone()
        if row is None:
            raise LookupError("chapter not found")
        chapter = dict(row)
        current_version = chapter_content_version(chapter)
        if expected_content_version != current_version:
            raise ChapterVersionConflictError(current_version)

        updated = {**chapter, "title": title, "content": content, "word_count": word_count}
        next_version = chapter_content_version(updated)
        revision_id = None
        if next_version != current_version:
            revision_id = f"editor_revision_{uuid4().hex}"
            applied_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """INSERT INTO chapter_revision_snapshots
                   (id, novel_id, chapter_id, chapter_number, title, source,
                    before_content, after_content, before_word_count, after_word_count,
                    before_self_check, after_self_check, status, applied_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    revision_id, chapter["novel_id"], chapter_id, chapter["chapter_number"],
                    chapter.get("title") or "", source, chapter.get("content") or "",
                    content, int(chapter.get("word_count") or 0), word_count, "{}",
                    json.dumps({"editor_content_version": next_version, **(metadata or {})}, ensure_ascii=False),
                    "applied", applied_at,
                ),
            )
            conn.execute(
                """UPDATE chapters SET title = ?, content = ?, word_count = ?, updated_at = ?
                   WHERE id = ?""",
                (title, content, word_count, applied_at, chapter_id),
            )
            conn.execute(
                """UPDATE chapter_revision_snapshots
                   SET batch_id = ?, undo_group_id = ?, expected_content_version = ?,
                       applied_content_version = ?
                   WHERE id = ?""",
                (
                    (metadata or {}).get("batch_id", ""),
                    (metadata or {}).get("undo_group_id", ""),
                    expected_content_version,
                    next_version,
                    revision_id,
                ),
            )
        conn.commit()
    except (sqlite3.Error, LookupError, ValueError, TypeError):
        conn.rollback()
        raise
    return {
        "chapter_id": chapter_id,
        "content_version": next_version,
        "revision_id": revision_id,
        "snapshot_created": revision_id is not None,
        "saved": True,
    }


def rollback_editor_snapshot(revision_id: str, rolled_back_at: str) -> None:
    """只撤销仍对应当前正文的编辑快照，不能覆盖之后的新编辑。"""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM chapter_revision_snapshots WHERE id = ?", (revision_id,)
        ).fetchone()
        if row is None:
            raise LookupError("revision snapshot not found")
        snapshot = dict(row)
        if snapshot["source"] not in {"editor_save", "revision_batch_apply"} or snapshot["status"] != "applied":
            raise ValueError("revision snapshot is not rollbackable")
        row = conn.execute(
            "SELECT * FROM chapters WHERE id = ?", (snapshot["chapter_id"],)
        ).fetchone()
        if row is None:
            raise LookupError("chapter not found")
        current_version = chapter_content_version(dict(row))
        metadata = json.loads(snapshot.get("after_self_check") or "{}")
        if not isinstance(metadata, dict) or not metadata.get("editor_content_version"):
            raise ValueError("编辑快照缺少版本信息，不能自动回滚")
        if metadata["editor_content_version"] != current_version:
            raise ChapterVersionConflictError(current_version)
        conn.execute(
            """UPDATE chapters SET title = ?, content = ?, word_count = ?, updated_at = ?
               WHERE id = ?""",
            (
                snapshot.get("title") or "", snapshot.get("before_content") or "",
                int(snapshot.get("before_word_count") or 0), rolled_back_at,
                snapshot["chapter_id"],
            ),
        )
        conn.execute(
            "UPDATE chapter_revision_snapshots SET status = 'rolled_back', rolled_back_at = ? WHERE id = ?",
            (rolled_back_at, revision_id),
        )
        conn.commit()
    except (sqlite3.Error, LookupError, ValueError, TypeError):
        conn.rollback()
        raise
