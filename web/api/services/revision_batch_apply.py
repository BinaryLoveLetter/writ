from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from web.api.services.chapter_edit_store import (
    ChapterVersionConflictError,
    chapter_content_version,
    rollback_editor_snapshot,
)
from web.api.services.artifact_store import create_artifact, find_latest_artifact
from web.api.services.chapter_write_service import save_chapter_content_async
from web.api.services.revision_diff import build_revision_diff, preview_revisions
from web.database import execute_query, fetch_all, fetch_one


def _require_confirmation(confirm_apply: bool) -> None:
    if not confirm_apply:
        raise ValueError("应用修订批次必须显式确认")


def _validate_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not items:
        raise ValueError("修订批次不能为空")
    normalized: list[dict[str, Any]] = []
    seen: set[int] = set()
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError("修订条目格式无效")
        try:
            chapter_number = int(raw.get("chapter_number"))
        except (TypeError, ValueError) as exc:
            raise ValueError("修订条目缺少有效章节号") from exc
        if chapter_number <= 0 or chapter_number in seen:
            raise ValueError("修订章节号必须唯一且大于 0")
        seen.add(chapter_number)
        before = raw.get("before_content")
        after = raw.get("after_content")
        expected = raw.get("expected_content_version")
        if not isinstance(before, str) or not isinstance(after, str):
            raise ValueError("修订条目必须包含正文快照")
        if not isinstance(expected, str) or not expected:
            raise ValueError("修订条目必须包含章节版本")
        if before == after:
            raise ValueError("修订前后正文不能完全相同")
        normalized.append({**raw, "chapter_number": chapter_number})
    return normalized


def _create_revision_candidate_artifacts(
    *,
    novel_id: str,
    items: list[dict[str, Any]],
    batch_id: str,
    preview_only: bool,
) -> list[str]:
    artifact_ids: list[str] = []
    for item in items:
        diff = build_revision_diff(
            before=item.get("before_content", ""),
            after=item.get("after_content", ""),
            quality_before=item.get("quality_before"),
            quality_after=item.get("quality_after"),
            dimensions=item.get("dimensions"),
        )
        parent = find_latest_artifact(novel_id, item["chapter_number"], "manuscript")
        artifact = create_artifact(
            novel_id=novel_id,
            chapter_number=item["chapter_number"],
            artifact_type="revision_candidate",
            content=item["after_content"],
            parent_artifact_id=parent.get("id") if parent else None,
            parent_relation="revised_from",
            source_refs={
                "revision_batch_id": batch_id,
                "preview_only": preview_only,
                "diff_summary": diff,
            },
            created_by="revision_batch_apply",
            status="draft",
        )
        artifact_ids.append(artifact["id"])
    return artifact_ids


def _item_metadata(item: dict[str, Any], *, batch_id: str, undo_group_id: str) -> dict[str, Any]:
    diff = build_revision_diff(
        before=item.get("before_content", ""),
        after=item.get("after_content", ""),
        quality_before=item.get("quality_before"),
        quality_after=item.get("quality_after"),
        dimensions=item.get("dimensions"),
    )
    return {
        "batch_id": batch_id,
        "chapter_number": item["chapter_number"],
        "title": item.get("title", ""),
        "status_before": item.get("status_before", ""),
        "overall_score_before": item.get("quality_before"),
        "overall_score_after": item.get("quality_after"),
        "overall_rating_after": item.get("quality_rating_after", ""),
        "before_content": item["before_content"],
        "after_content": item["after_content"],
        "diff_summary": json.dumps(diff, ensure_ascii=False),
        "expected_content_version": item["expected_content_version"],
        "undo_group_id": undo_group_id,
    }


def _public_item(row: dict[str, Any]) -> dict[str, Any]:
    diff = json.loads(row.get("diff_summary") or "{}")
    return {
        "id": row.get("id"),
        "batch_id": row.get("batch_id"),
        "chapter_id": row.get("chapter_id"),
        "chapter_number": row.get("chapter_number"),
        "title": row.get("title"),
        "status": row.get("execution_status"),
        "revision_id": row.get("revision_id"),
        "undo_group_id": row.get("undo_group_id"),
        "quality_before": row.get("overall_score_before"),
        "quality_after": row.get("overall_score_after"),
        "diff": {
            "added_words": diff.get("added_words", 0),
            "removed_words": diff.get("removed_words", 0),
            "changed_paragraphs": diff.get("changed_paragraphs", 0),
            "quality_before": diff.get("quality_before"),
            "quality_after": diff.get("quality_after"),
            "dimensions": diff.get("dimensions", []),
        },
        "error_code": row.get("apply_error", ""),
        "error": row.get("apply_error", ""),
    }


def _refresh_batch(batch_id: str, *, status: str | None = None) -> dict[str, Any]:
    counts = fetch_all(
        """SELECT execution_status, COUNT(*) AS count
           FROM chapter_revision_batch_items
           WHERE batch_id = ?
           GROUP BY execution_status""",
        (batch_id,),
    )
    by_status = {row["execution_status"]: int(row["count"]) for row in counts}
    completed = by_status.get("applied", 0)
    failed = by_status.get("failed", 0)
    skipped = by_status.get("skipped", 0)
    rolled_back = by_status.get("rolled_back", 0)
    if status is None:
        if failed and completed:
            status = "partially_applied"
        elif failed:
            status = "failed"
        elif rolled_back:
            status = "rolled_back"
        else:
            status = "completed"
    execute_query(
        """UPDATE chapter_revision_batches
           SET status = ?, completed_count = ?, failed_count = ?, skipped_count = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (status, completed, failed, skipped + rolled_back, batch_id),
    )
    batch = fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (batch_id,))
    if not batch:
        raise LookupError("revision batch not found")
    items = fetch_all(
        "SELECT * FROM chapter_revision_batch_items WHERE batch_id = ? ORDER BY chapter_number",
        (batch_id,),
    )
    return {
        "batch_id": batch_id,
        "novel_id": batch.get("novel_id"),
        "status": batch.get("status"),
        "apply_policy": batch.get("apply_policy"),
        "preview_only": bool(batch.get("preview_only")),
        "total_items": int(batch.get("total_items") or 0),
        "completed_count": int(batch.get("completed_count") or 0),
        "failed_count": int(batch.get("failed_count") or 0),
        "skipped_count": int(batch.get("skipped_count") or 0),
        "items": [_public_item(row) for row in items],
    }


def _validate_selection(
    items: list[dict[str, Any]],
    *,
    start_chapter: int | None = None,
    end_chapter: int | None = None,
    chapter_numbers: list[int] | None = None,
) -> dict[str, Any]:
    numbers = [int(item["chapter_number"]) for item in items]
    if start_chapter is not None and int(start_chapter) <= 0:
        raise ValueError("start_chapter 必须大于 0")
    if end_chapter is not None and int(end_chapter) <= 0:
        raise ValueError("end_chapter 必须大于 0")
    if start_chapter is not None and end_chapter is not None and int(start_chapter) > int(end_chapter):
        raise ValueError("start_chapter 不能大于 end_chapter")
    if start_chapter is not None and any(number < int(start_chapter) for number in numbers):
        raise ValueError("修订条目超出起始章节范围")
    if end_chapter is not None and any(number > int(end_chapter) for number in numbers):
        raise ValueError("修订条目超出结束章节范围")
    selected = [int(number) for number in (chapter_numbers or [])]
    if any(number <= 0 for number in selected):
        raise ValueError("chapter_numbers 必须大于 0")
    if selected and set(selected) != set(numbers):
        raise ValueError("chapter_numbers 必须与修订条目一致")
    return {
        "start_chapter": int(start_chapter) if start_chapter is not None else min(numbers),
        "end_chapter": int(end_chapter) if end_chapter is not None else max(numbers),
        "chapter_numbers": sorted(set(numbers)),
    }


async def apply_revision_batch(
    *,
    novel_id: str,
    items: list[dict[str, Any]],
    confirm_apply: bool = False,
    apply_policy: str = "manual",
    start_chapter: int | None = None,
    end_chapter: int | None = None,
    chapter_numbers: list[int] | None = None,
    preview_only: bool = False,
) -> dict[str, Any]:
    if preview_only:
        normalized = _validate_items(items)
        selection = _validate_selection(
            normalized,
            start_chapter=start_chapter,
            end_chapter=end_chapter,
            chapter_numbers=chapter_numbers,
        )
        preview_batch_id = f"revision_preview_{uuid4().hex}"
        _create_revision_candidate_artifacts(
            novel_id=novel_id,
            items=normalized,
            batch_id=preview_batch_id,
            preview_only=True,
        )
        preview = preview_revisions(normalized)
        return {
            "batch_id": preview_batch_id,
            **preview,
            "preview_only": True,
            "selection": selection,
            "content_included": False,
        }
    _require_confirmation(confirm_apply)
    if apply_policy not in {"manual", "all_or_nothing"}:
        raise ValueError("apply_policy 仅支持 manual 或 all_or_nothing")
    normalized = _validate_items(items)
    selection = _validate_selection(
        normalized,
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        chapter_numbers=chapter_numbers,
    )
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    batch_id = f"revision_batch_{uuid4().hex}"
    chapter_numbers = [item["chapter_number"] for item in normalized]
    execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, completed_count, failed_count, skipped_count,
            auto_apply, rerun_self_check, content_included, preview_only, apply_policy,
            start_chapter, end_chapter, chapter_numbers_json)
           VALUES (?, ?, 'applying', ?, 0, 0, 0, 0, 0, 0, 0, ?, ?, ?, ?)""",
        (
            batch_id,
            novel_id,
            len(normalized),
            apply_policy,
            min(chapter_numbers),
            max(chapter_numbers),
            json.dumps(selection["chapter_numbers"], ensure_ascii=False),
        ),
    )
    _create_revision_candidate_artifacts(
        novel_id=novel_id,
        items=normalized,
        batch_id=batch_id,
        preview_only=False,
    )
    for item in normalized:
        undo_group_id = f"{batch_id}:ch{item['chapter_number']}"
        metadata = _item_metadata(item, batch_id=batch_id, undo_group_id=undo_group_id)
        execute_query(
            """INSERT INTO chapter_revision_batch_items
               (id, batch_id, novel_id, chapter_id, chapter_number, title, status_before,
                execution_status, overall_score_before, overall_score_after,
                overall_rating_after, before_content, after_content, diff_summary,
                expected_content_version, undo_group_id)
               VALUES (?, ?, ?, '', ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                f"rev_item_{uuid4().hex}",
                batch_id,
                novel_id,
                item["chapter_number"],
                metadata["title"],
                metadata["status_before"],
                metadata["overall_score_before"],
                metadata["overall_score_after"],
                metadata["overall_rating_after"],
                metadata["before_content"],
                metadata["after_content"],
                metadata["diff_summary"],
                metadata["expected_content_version"],
                undo_group_id,
            ),
        )

    applied_any = False
    for item in normalized:
        chapter_number = item["chapter_number"]
        undo_group_id = f"{batch_id}:ch{chapter_number}"
        row = fetch_one(
            """SELECT * FROM chapter_revision_batch_items
               WHERE batch_id = ? AND chapter_number = ?""",
            (batch_id, chapter_number),
        )
        try:
            chapter = fetch_one(
                "SELECT * FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, chapter_number),
            )
            if not chapter:
                raise LookupError("chapter not found")
            expected = item["expected_content_version"]
            current_version = chapter_content_version(chapter)
            if expected != current_version:
                raise ChapterVersionConflictError(current_version)
            if item["before_content"] != (chapter.get("content") or ""):
                raise ChapterVersionConflictError(current_version)
            result = await save_chapter_content_async(
                novel_id=novel_id,
                chapter_number=chapter_number,
                title=item.get("title") or chapter.get("title") or "",
                content=item["after_content"],
                expected_content_version=expected,
                revision_source="revision_batch_apply",
                revision_metadata={"batch_id": batch_id, "undo_group_id": undo_group_id},
                artifact_source_refs={
                    "revision_batch_id": batch_id,
                    "undo_group_id": undo_group_id,
                },
                index_narrative=False,
            )
            revision_id = result.get("revision_id")
            if not revision_id:
                raise ValueError("修订内容未产生可撤销快照")
            execute_query(
                """UPDATE chapter_revision_batch_items
                   SET chapter_id = ?, execution_status = 'applied', revision_id = ?,
                       error = '', apply_error = '', updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (chapter["id"], revision_id, row["id"]),
            )
            applied_any = True
        except ChapterVersionConflictError as exc:
            execute_query(
                """UPDATE chapter_revision_batch_items
                   SET execution_status = 'failed', error = ?, apply_error = ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                ("章节版本冲突", "chapter_version_conflict", row["id"]),
            )
        except Exception as exc:
            execute_query(
                """UPDATE chapter_revision_batch_items
                   SET execution_status = 'failed', error = ?, apply_error = ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (str(exc)[:500], type(exc).__name__, row["id"]),
            )

    result = _refresh_batch(batch_id)
    result["selection"] = selection
    if apply_policy == "all_or_nothing" and result["failed_count"]:
        raise ValueError("all_or_nothing 修订批次存在失败条目")
    return result


def undo_revision_batch_item(
    *,
    batch_id: str,
    chapter_number: int,
    confirm_undo: bool = False,
) -> dict[str, Any]:
    if not confirm_undo:
        raise ValueError("撤销修订必须显式确认")
    row = fetch_one(
        """SELECT * FROM chapter_revision_batch_items
           WHERE batch_id = ? AND chapter_number = ?""",
        (batch_id, int(chapter_number)),
    )
    if not row:
        raise LookupError("revision batch item not found")
    if row.get("execution_status") != "applied" or not row.get("revision_id"):
        raise ValueError("该章节没有可撤销的应用记录")
    snapshot = fetch_one(
        "SELECT * FROM chapter_revision_snapshots WHERE id = ?",
        (row["revision_id"],),
    )
    if not snapshot:
        raise LookupError("revision snapshot not found")
    if snapshot.get("status") != "applied":
        raise ValueError("该章节已经撤销")
    chapter = fetch_one("SELECT * FROM chapters WHERE id = ?", (row["chapter_id"],))
    if not chapter:
        raise LookupError("chapter not found")
    expected = snapshot.get("applied_content_version") or ""
    current = chapter_content_version(chapter)
    if expected and expected != current:
        raise ChapterVersionConflictError(current)
    rollback_editor_snapshot(row["revision_id"], _utc_now())
    execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'rolled_back', updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (row["id"],),
    )
    return _refresh_batch(batch_id)


def undo_revision_batch(
    *,
    batch_id: str,
    confirm_undo: bool = False,
) -> dict[str, Any]:
    if not confirm_undo:
        raise ValueError("撤销修订批次必须显式确认")
    rows = fetch_all(
        """SELECT * FROM chapter_revision_batch_items
           WHERE batch_id = ? AND execution_status = 'applied'
           ORDER BY chapter_number DESC""",
        (batch_id,),
    )
    if not rows:
        raise ValueError("该批次没有可撤销的应用记录")
    snapshots = []
    for row in rows:
        snapshot = fetch_one(
            "SELECT * FROM chapter_revision_snapshots WHERE id = ?",
            (row["revision_id"],),
        )
        if not snapshot or snapshot.get("status") != "applied":
            raise ValueError("批次撤销记录不完整")
        chapter = fetch_one("SELECT * FROM chapters WHERE id = ?", (row["chapter_id"],))
        if not chapter:
            raise LookupError("chapter not found")
        expected = snapshot.get("applied_content_version") or ""
        current = chapter_content_version(chapter)
        if expected and expected != current:
            raise ChapterVersionConflictError(current)
        snapshots.append((row, snapshot))
    for row, _snapshot in snapshots:
        rollback_editor_snapshot(row["revision_id"], _utc_now())
        execute_query(
            """UPDATE chapter_revision_batch_items
               SET execution_status = 'rolled_back', updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (row["id"],),
        )
    return _refresh_batch(batch_id)


def _utc_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()
