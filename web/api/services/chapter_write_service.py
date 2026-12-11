"""章节写入服务。

所有会写入 chapters 正文的路径应优先经过这里：
1. 执行稿件完整性硬审；
2. 统一 upsert 或 update；
3. 触发 Narrative sidecar 索引。

本服务不更新长篇记忆系统，记忆更新仍由生成引擎等上层流程负责。
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from typing import Any
from uuid import uuid4

from web.api.services.chapter_result_contract import (
    build_chapter_result_contract_report_async,
    build_chapter_result_contract_report_sync,
    save_chapter_result_contract_async,
    save_chapter_result_contract_sync,
)
from web.api.services.manuscript_integrity_audit import audit_candidate_chapter_integrity
from web.api.services.artifact_store import (
    create_artifact,
    find_latest_artifact,
)
from web.api.services.chapter_edit_store import (
    ChapterVersionConflictError,
    apply_editor_update,
    chapter_content_version,
)
from web.database import (
    async_execute_query,
    async_fetch_all,
    async_fetch_one,
    execute_query,
    fetch_all,
    fetch_one,
)


logger = logging.getLogger(__name__)


class ChapterIntegrityBlockedError(ValueError):
    """章节写入被稿件完整性硬闸门阻断。"""

    def __init__(self, report: dict[str, Any]):
        self.report = _public_report(report)
        super().__init__(_blocked_message(self.report))


class ChapterContractBlockedError(ValueError):
    """章节写入被成稿契约硬闸门阻断。"""

    def __init__(self, report: dict[str, Any]):
        self.report = report
        super().__init__(_contract_blocked_message(report))


async def build_chapter_integrity_report_async(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
) -> dict[str, Any]:
    existing = await async_fetch_all(
        """
        SELECT chapter_number, title, content
        FROM chapters
        WHERE novel_id = ? AND chapter_number != ?
        ORDER BY chapter_number
        """,
        (novel_id, chapter_number),
    )
    return _public_report(
        audit_candidate_chapter_integrity(
            existing,
            {
                "chapter_number": chapter_number,
                "title": title,
                "content": content,
            },
        )
    )


def build_chapter_integrity_report_sync(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
) -> dict[str, Any]:
    existing = fetch_all(
        """
        SELECT chapter_number, title, content
        FROM chapters
        WHERE novel_id = ? AND chapter_number != ?
        ORDER BY chapter_number
        """,
        (novel_id, chapter_number),
    )
    return _public_report(
        audit_candidate_chapter_integrity(
            existing,
            {
                "chapter_number": chapter_number,
                "title": title,
                "content": content,
            },
        )
    )


async def build_chapter_contract_report_async(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
) -> dict[str, Any]:
    return await build_chapter_result_contract_report_async(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
    )


def build_chapter_contract_report_sync(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
) -> dict[str, Any]:
    return build_chapter_result_contract_report_sync(
        novel_id=novel_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
    )


async def ensure_chapter_integrity_async(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    *,
    allow_integrity_override: bool = False,
) -> dict[str, Any]:
    report = await build_chapter_integrity_report_async(novel_id, chapter_number, title, content)
    _raise_if_blocked(report, allow_integrity_override)
    return report


def ensure_chapter_integrity_sync(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    *,
    allow_integrity_override: bool = False,
) -> dict[str, Any]:
    report = build_chapter_integrity_report_sync(novel_id, chapter_number, title, content)
    _raise_if_blocked(report, allow_integrity_override)
    return report


async def ensure_chapter_contract_async(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    *,
    allow_contract_override: bool = False,
) -> dict[str, Any]:
    report = await build_chapter_contract_report_async(novel_id, chapter_number, title, content)
    _raise_if_contract_blocked(report, allow_contract_override)
    return report


def ensure_chapter_contract_sync(
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    *,
    allow_contract_override: bool = False,
) -> dict[str, Any]:
    report = build_chapter_contract_report_sync(novel_id, chapter_number, title, content)
    _raise_if_contract_blocked(report, allow_contract_override)
    return report


def _create_manuscript_artifact(
    *,
    novel_id: str,
    chapter_id: str,
    chapter_number: int,
    title: str,
    content: str,
    artifact_parent_id: str | None = None,
    source_refs: dict[str, Any] | None = None,
    created_by: str = "chapter_write_service",
) -> dict[str, Any]:
    parent = None
    parent_relation = "saved_as"
    if artifact_parent_id:
        from web.api.services.artifact_store import get_artifact

        parent = get_artifact(artifact_parent_id)
    else:
        for artifact_type in ("reviewed_candidate", "revision_candidate", "candidate", "manuscript"):
            parent = find_latest_artifact(novel_id, chapter_number, artifact_type)
            if parent:
                break
    if parent and parent.get("artifact_type") == "manuscript":
        parent_relation = "revised_from"

    artifact = create_artifact(
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        artifact_type="manuscript",
        content=content,
        parent_artifact_id=parent.get("id") if parent else None,
        parent_relation=parent_relation,
        source_refs={"title": title, **(source_refs or {})},
        prompt_version="chapter_write_v1",
        created_by=created_by,
        status="applied",
    )
    artifact.pop("content", None)
    return artifact


async def save_chapter_content_async(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    word_count: int | None = None,
    allow_integrity_override: bool = False,
    allow_contract_override: bool = False,
    index_narrative: bool = True,
    artifact_parent_id: str | None = None,
    artifact_source_refs: dict[str, Any] | None = None,
    expected_content_version: str | None = None,
    revision_source: str = "editor_save",
    revision_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    report = await ensure_chapter_integrity_async(
        novel_id,
        chapter_number,
        title,
        content,
        allow_integrity_override=allow_integrity_override,
    )
    contract_report = await ensure_chapter_contract_async(
        novel_id,
        chapter_number,
        title,
        content,
        allow_contract_override=allow_contract_override,
    )
    safe_word_count = int(word_count if word_count is not None else len(content))
    existing = await async_fetch_one(
        "SELECT * FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    created = False
    revision_id = None
    content_version = None
    snapshot_created = False
    if existing:
        chapter_id = existing["id"]
        if expected_content_version is None:
            await async_execute_query(
                """UPDATE chapters
                   SET title = ?, content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE novel_id = ? AND chapter_number = ?""",
                (title, content, safe_word_count, novel_id, chapter_number),
            )
        else:
            edit_result = await asyncio.to_thread(
                apply_editor_update,
                chapter_id,
                title=title,
                content=content,
                word_count=safe_word_count,
                expected_content_version=expected_content_version,
                source=revision_source,
                metadata=revision_metadata,
            )
            revision_id = edit_result.get("revision_id")
            content_version = edit_result.get("content_version")
            snapshot_created = bool(edit_result.get("snapshot_created"))
    elif expected_content_version is not None:
        raise ChapterVersionConflictError("")
    else:
        chapter_id = f"{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}"
        await async_execute_query(
            """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (chapter_id, novel_id, chapter_number, title, content, safe_word_count),
        )
        created = True

    result_contract = await save_chapter_result_contract_async(
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
    )
    manuscript_artifact = _create_manuscript_artifact(
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        artifact_parent_id=artifact_parent_id,
        source_refs=artifact_source_refs,
    )

    if index_narrative:
        _index_narrative_sidecar(novel_id, chapter_number, content)

    return {
        "chapter_id": chapter_id,
        "created": created,
        "word_count": safe_word_count,
        "manuscript_integrity": report,
        "chapter_result_contract": result_contract,
        "chapter_contract_gate": contract_report,
        "manuscript_artifact": manuscript_artifact,
        "revision_id": revision_id,
        "content_version": content_version,
        "snapshot_created": snapshot_created,
    }


def save_chapter_content_sync(
    *,
    novel_id: str,
    chapter_number: int,
    title: str,
    content: str,
    word_count: int | None = None,
    allow_integrity_override: bool = False,
    allow_contract_override: bool = False,
    index_narrative: bool = True,
    artifact_parent_id: str | None = None,
    artifact_source_refs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    report = ensure_chapter_integrity_sync(
        novel_id,
        chapter_number,
        title,
        content,
        allow_integrity_override=allow_integrity_override,
    )
    contract_report = ensure_chapter_contract_sync(
        novel_id,
        chapter_number,
        title,
        content,
        allow_contract_override=allow_contract_override,
    )
    safe_word_count = int(word_count if word_count is not None else len(content))
    existing = fetch_one(
        "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number),
    )
    created = False
    if existing:
        chapter_id = existing["id"]
        execute_query(
            """UPDATE chapters
               SET title = ?, content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
               WHERE novel_id = ? AND chapter_number = ?""",
            (title, content, safe_word_count, novel_id, chapter_number),
        )
    else:
        chapter_id = f"{novel_id}_ch{chapter_number}_{uuid4().hex[:8]}"
        execute_query(
            """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (chapter_id, novel_id, chapter_number, title, content, safe_word_count),
        )
        created = True

    result_contract = save_chapter_result_contract_sync(
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
    )
    manuscript_artifact = _create_manuscript_artifact(
        novel_id=novel_id,
        chapter_id=chapter_id,
        chapter_number=chapter_number,
        title=title,
        content=content,
        artifact_parent_id=artifact_parent_id,
        source_refs=artifact_source_refs,
    )

    if index_narrative:
        _index_narrative_sidecar(novel_id, chapter_number, content)

    return {
        "chapter_id": chapter_id,
        "created": created,
        "word_count": safe_word_count,
        "manuscript_integrity": report,
        "chapter_result_contract": result_contract,
        "chapter_contract_gate": contract_report,
        "manuscript_artifact": manuscript_artifact,
    }


async def update_chapter_by_id_async(
    chapter_id: str,
    *,
    title: str | None = None,
    content: str | None = None,
    word_count: int | None = None,
    allow_integrity_override: bool = False,
    allow_contract_override: bool = False,
    index_narrative: bool = True,
    expected_content_version: str | None = None,
) -> dict[str, Any]:
    chapter = await async_fetch_one("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
    if not chapter:
        raise LookupError("chapter not found")

    loaded_version = chapter_content_version(chapter)
    if expected_content_version is not None and expected_content_version != loaded_version:
        raise ChapterVersionConflictError(loaded_version)

    next_title = title if title is not None else chapter.get("title") or ""
    next_content = content if content is not None else chapter.get("content") or ""
    next_word_count = int(word_count if word_count is not None else len(next_content))

    report = await ensure_chapter_integrity_async(
        chapter["novel_id"],
        int(chapter.get("chapter_number") or 0),
        next_title,
        next_content,
        allow_integrity_override=allow_integrity_override,
    )
    contract_report = await ensure_chapter_contract_async(
        chapter["novel_id"],
        int(chapter.get("chapter_number") or 0),
        next_title,
        next_content,
        allow_contract_override=allow_contract_override,
    )
    edit_result = await asyncio.to_thread(
        apply_editor_update,
        chapter_id,
        title=next_title,
        content=next_content,
        word_count=next_word_count,
        expected_content_version=loaded_version,
    )
    manuscript_artifact = _create_manuscript_artifact(
        novel_id=chapter["novel_id"],
        chapter_id=chapter_id,
        chapter_number=int(chapter.get("chapter_number") or 0),
        title=next_title,
        content=next_content,
        source_refs={"expected_content_version": loaded_version},
        created_by="editor_update",
    )

    post_save_warning = None
    try:
        result_contract = await save_chapter_result_contract_async(
            novel_id=chapter["novel_id"],
            chapter_id=chapter_id,
            chapter_number=int(chapter.get("chapter_number") or 0),
            title=next_title,
            content=next_content,
        )
    except sqlite3.Error:
        logger.exception("章节正文和旧稿快照已保存，但成稿契约报告写入失败：%s", chapter_id)
        result_contract = {**contract_report, "persisted": False}
        post_save_warning = "正文和旧稿快照已保存，但辅助质量报告未更新，请稍后重新检查。"

    if index_narrative and content is not None:
        _index_narrative_sidecar(chapter["novel_id"], int(chapter.get("chapter_number") or 0), next_content)

    return {
        **edit_result,
        "post_save_warning": post_save_warning,
        "chapter_id": chapter_id,
        "created": False,
        "word_count": next_word_count,
        "manuscript_integrity": report,
        "chapter_result_contract": result_contract,
        "chapter_contract_gate": contract_report,
        "manuscript_artifact": manuscript_artifact,
    }


def _raise_if_blocked(report: dict[str, Any], allow_integrity_override: bool) -> None:
    if allow_integrity_override:
        return
    if any(issue.get("severity") == "blocker" for issue in report.get("issues", [])):
        raise ChapterIntegrityBlockedError(report)


def _raise_if_contract_blocked(report: dict[str, Any], allow_contract_override: bool) -> None:
    if allow_contract_override:
        return
    if any(issue.get("severity") == "blocker" for issue in report.get("issues", [])):
        raise ChapterContractBlockedError(report)


def _blocked_message(report: dict[str, Any]) -> str:
    issues = list(report.get("issues") or [])
    first = issues[0] if issues else {}
    code = first.get("code") or "manuscript.integrity"
    chapter_number = first.get("chapter_number")
    chapter = f"第{chapter_number}章" if chapter_number else "章节"
    return f"{chapter}稿件完整性硬闸门阻断：{code}"


def _contract_blocked_message(report: dict[str, Any]) -> str:
    issues = list(report.get("issues") or [])
    first = issues[0] if issues else {}
    code = first.get("code") or "chapter_contract.blocked"
    chapter_number = first.get("chapter_number")
    chapter = f"第{chapter_number}章" if chapter_number else "章节"
    return f"{chapter}成稿契约硬闸门阻断：{code}"


def _public_report(report: dict[str, Any]) -> dict[str, Any]:
    source_issues = list(report.get("issues") or [])
    summary = dict(report.get("summary") or {})
    blocker_count = int(
        summary.get("blocker_count")
        if summary.get("blocker_count") is not None
        else sum(1 for issue in source_issues if issue.get("severity") == "blocker")
    )
    warning_count = int(
        summary.get("warning_count")
        if summary.get("warning_count") is not None
        else sum(1 for issue in source_issues if issue.get("severity") == "warning")
    )
    issues = []
    for issue in source_issues[:8]:
        issues.append(
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "message": issue.get("message", ""),
                "suggestion": issue.get("suggestion", ""),
                "chapter_number": issue.get("chapter_number"),
                "evidence": issue.get("evidence", ""),
            }
        )
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": int(summary.get("checked_chapters") or 0),
            "blocker_count": blocker_count,
            "warning_count": warning_count,
        },
        "issues": issues,
    }


def _index_narrative_sidecar(novel_id: str, chapter_number: int, content: str) -> None:
    if not content:
        return
    try:
        from web.api.services.narrative.indexer import index_saved_chapter

        index_saved_chapter(novel_id, chapter_number, content)
    except Exception as exc:
        logger.warning("Narrative sidecar indexing skipped: %s", exc, exc_info=True)
