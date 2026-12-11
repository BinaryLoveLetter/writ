"""章节生成产物与证据链存储。

Artifact 是带摘要的稿件版本包。它不替代 chapters 表，而是把
计划、候选稿、审核后候选稿和正式正文串成可查询的版本链。
"""
from __future__ import annotations

import hashlib
import json
from typing import Any
from uuid import uuid4

from web.database import execute_query, fetch_all, fetch_one


ARTIFACT_TYPES = {
    "plan",
    "candidate",
    "reviewed_candidate",
    "revision_candidate",
    "manuscript",
    "archived",
}

ARTIFACT_STATUSES = {
    "draft",
    "reviewing",
    "review_failed",
    "approved",
    "applied",
    "superseded",
    "rolled_back",
}

RELATION_TYPES = {
    "planned_from",
    "generated_from",
    "reviewed_by",
    "approved_from",
    "saved_as",
    "revised_from",
    "superseded_by",
    "rolled_back_to",
}


def content_sha256(content: str) -> str:
    return hashlib.sha256((content or "").encode("utf-8")).hexdigest()


def _json_dumps(value: Any) -> str:
    return json.dumps(value or {}, ensure_ascii=False, sort_keys=True)


def _json_loads(value: Any, fallback: Any) -> Any:
    try:
        return json.loads(value or "")
    except (TypeError, ValueError, json.JSONDecodeError):
        return fallback


def _row_to_artifact(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "novel_id": row["novel_id"],
        "chapter_id": row.get("chapter_id"),
        "chapter_number": row.get("chapter_number"),
        "artifact_type": row.get("artifact_type"),
        "content": row.get("content") or "",
        "content_sha256": row.get("content_sha256") or "",
        "parent_artifact_id": row.get("parent_artifact_id"),
        "source_refs": _json_loads(row.get("source_refs_json"), {}),
        "prompt_version": row.get("prompt_version") or "",
        "provider": row.get("provider") or "",
        "model": row.get("model") or "",
        "created_by": row.get("created_by") or "system",
        "status": row.get("status") or "draft",
        "created_at": row.get("created_at") or "",
    }


def create_artifact(
    *,
    novel_id: str,
    chapter_number: int,
    artifact_type: str,
    content: str,
    chapter_id: str | None = None,
    parent_artifact_id: str | None = None,
    parent_relation: str = "generated_from",
    source_refs: dict[str, Any] | None = None,
    prompt_version: str = "",
    provider: str = "",
    model: str = "",
    created_by: str = "system",
    status: str = "draft",
) -> dict[str, Any]:
    if artifact_type not in ARTIFACT_TYPES:
        raise ValueError("无效的 Artifact 类型")
    if status not in ARTIFACT_STATUSES:
        raise ValueError("无效的 Artifact 状态")
    if parent_artifact_id and parent_relation not in RELATION_TYPES:
        raise ValueError("无效的 Artifact 关系")

    artifact_id = f"artifact_{uuid4().hex}"
    digest = content_sha256(content)
    execute_query(
        """INSERT INTO chapter_artifacts
           (id, novel_id, chapter_id, chapter_number, artifact_type, content,
            content_sha256, parent_artifact_id, source_refs_json, prompt_version,
            provider, model, created_by, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(id) DO UPDATE SET
             status = excluded.status,
             source_refs_json = excluded.source_refs_json""",
        (
            artifact_id,
            novel_id,
            chapter_id,
            int(chapter_number),
            artifact_type,
            content or "",
            digest,
            parent_artifact_id,
            _json_dumps(source_refs),
            prompt_version,
            provider,
            model,
            created_by,
            status,
        ),
    )
    if parent_artifact_id:
        link_artifacts(parent_artifact_id, artifact_id, parent_relation)
    return get_artifact(artifact_id)


def link_artifacts(
    source_artifact_id: str,
    target_artifact_id: str,
    relation_type: str,
) -> dict[str, Any]:
    if relation_type not in RELATION_TYPES:
        raise ValueError("无效的 Artifact 关系")
    relation_id = f"rel_{source_artifact_id}_{target_artifact_id}_{relation_type}"
    execute_query(
        """INSERT INTO artifact_relations
           (id, source_artifact_id, target_artifact_id, relation_type, created_at)
           VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(id) DO NOTHING""",
        (relation_id, source_artifact_id, target_artifact_id, relation_type),
    )
    return {
        "id": relation_id,
        "source_artifact_id": source_artifact_id,
        "target_artifact_id": target_artifact_id,
        "relation_type": relation_type,
    }


def mark_artifact_status(artifact_id: str, status: str) -> dict[str, Any]:
    if status not in ARTIFACT_STATUSES:
        raise ValueError("无效的 Artifact 状态")
    execute_query(
        "UPDATE chapter_artifacts SET status = ? WHERE id = ?",
        (status, artifact_id),
    )
    return get_artifact(artifact_id)


def get_artifact(artifact_id: str) -> dict[str, Any]:
    row = fetch_one("SELECT * FROM chapter_artifacts WHERE id = ?", (artifact_id,))
    if not row:
        raise LookupError("artifact not found")
    return _row_to_artifact(row)


def find_latest_artifact(
    novel_id: str,
    chapter_number: int,
    artifact_type: str,
) -> dict[str, Any] | None:
    row = fetch_one(
        """SELECT * FROM chapter_artifacts
           WHERE novel_id = ? AND chapter_number = ? AND artifact_type = ?
           ORDER BY created_at DESC, id DESC
           LIMIT 1""",
        (novel_id, int(chapter_number), artifact_type),
    )
    return _row_to_artifact(row) if row else None


def list_chapter_artifacts(
    novel_id: str,
    chapter_number: int,
    *,
    include_content: bool = True,
) -> list[dict[str, Any]]:
    rows = fetch_all(
        """SELECT * FROM chapter_artifacts
           WHERE novel_id = ? AND chapter_number = ?
           ORDER BY created_at, id""",
        (novel_id, int(chapter_number)),
    )
    artifacts = [_row_to_artifact(row) for row in rows]
    if not include_content:
        for artifact in artifacts:
            artifact.pop("content", None)
    return artifacts


def build_evidence_chain(novel_id: str, chapter_number: int) -> dict[str, Any]:
    artifacts = list_chapter_artifacts(novel_id, chapter_number, include_content=False)
    ids = {artifact["id"] for artifact in artifacts}
    relations = []
    if ids:
        placeholders = ",".join("?" for _ in ids)
        rows = fetch_all(
            f"""SELECT * FROM artifact_relations
                WHERE source_artifact_id IN ({placeholders})
                   OR target_artifact_id IN ({placeholders})
                ORDER BY created_at, id""",
            (*ids, *ids),
        )
        relations = [
            {
                "id": row["id"],
                "source_artifact_id": row["source_artifact_id"],
                "target_artifact_id": row["target_artifact_id"],
                "relation_type": row["relation_type"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    artifacts_by_type: dict[str, list[str]] = {}
    for artifact in artifacts:
        artifacts_by_type.setdefault(artifact["artifact_type"], []).append(artifact["id"])

    manuscript_ids = artifacts_by_type.get("manuscript", [])
    candidate_ids = artifacts_by_type.get("reviewed_candidate", []) + artifacts_by_type.get("candidate", [])
    status = "incomplete"
    if manuscript_ids and candidate_ids:
        status = "linked"
    elif not artifacts:
        status = "missing"

    return {
        "novel_id": novel_id,
        "chapter_number": int(chapter_number),
        "status": status,
        "artifacts": artifacts,
        "relations": relations,
        "has_manuscript": bool(manuscript_ids),
        "has_reviewed_candidate": bool(artifacts_by_type.get("reviewed_candidate")),
    }