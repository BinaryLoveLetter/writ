"""创作向导状态推导与人工覆盖。

该服务只读取现有小说数据，并允许用户保存“跳过/完成”等向导偏好。
生成内容本身仍由既有章节和任务服务管理。
"""
from __future__ import annotations

import json
from typing import Any

from web.database import execute_query, fetch_all, fetch_one


WORKFLOW_STEPS: tuple[dict[str, Any], ...] = (
    {
        "key": "novel_setup",
        "label": "完善基础设定",
        "description": "确认书名、题材、简介和写作风格。",
        "required": True,
        "event": "open-novel",
    },
    {
        "key": "characters",
        "label": "准备人物与关系",
        "description": "至少创建主要人物，系统才能稳定保持人物一致。",
        "required": True,
        "event": "open-characters",
    },
    {
        "key": "world_rules",
        "label": "整理世界观",
        "description": "补充世界观、主线和故事结构，减少前后设定冲突。",
        "required": True,
        "event": "open-novel",
    },
    {
        "key": "volume_outline",
        "label": "规划分卷",
        "description": "先确定全书分卷和故事弧，再进入章节规划。",
        "required": True,
        "event": "open-generator",
    },
    {
        "key": "chapter_outline",
        "label": "生成章节大纲",
        "description": "把分卷计划落到具体章节，便于试写和批量生成。",
        "required": True,
        "event": "open-generator",
    },
    {
        "key": "sample_chapter",
        "label": "试写第一章",
        "description": "先生成并编辑一章，确认风格和流程符合预期。",
        "required": True,
        "event": "open-editor",
    },
    {
        "key": "sample_review",
        "label": "检查并保存样章",
        "description": "查看质量与发布检查，再保存正式正文。",
        "required": True,
        "event": "open-readiness",
    },
    {
        "key": "batch_generation",
        "label": "开始批量生成",
        "description": "样章确认后，再启动全书或分批生成。",
        "required": False,
        "event": "start-generation",
    },
    {
        "key": "publish_readiness",
        "label": "完成发布检查",
        "description": "处理阻断项和警告，形成可导出的成稿。",
        "required": True,
        "event": "open-readiness",
    },
    {
        "key": "export",
        "label": "导出成稿",
        "description": "通过发布检查后导出 TXT、Markdown 或其他格式。",
        "required": False,
        "event": "open-export",
    },
)

_ALLOWED_STATUS = {"pending", "active", "complete", "skipped", "blocked"}


def _step_template(key: str) -> dict[str, Any]:
    return next(item for item in WORKFLOW_STEPS if item["key"] == key)


def _load_overrides(novel_id: str) -> dict[str, dict[str, Any]]:
    rows = fetch_all(
        "SELECT step_key, status, completed_at, skipped_at, metadata_json "
        "FROM novel_workflow_state WHERE novel_id = ?",
        (novel_id,),
    )
    return {row["step_key"]: dict(row) for row in rows}


def _derived_status(step_key: str, data: dict[str, Any]) -> str:
    novel = data["novel"]
    counts = data["counts"]
    readiness = data["readiness"]
    if step_key == "novel_setup":
        return "complete" if (novel.get("title") and novel.get("genre")) else "pending"
    if step_key == "characters":
        return "complete" if counts["characters"] else "pending"
    if step_key == "world_rules":
        fields = (novel.get("world_setting"), novel.get("description"), novel.get("plot_structure"))
        return "complete" if any(str(value or "").strip() for value in fields) else "pending"
    if step_key == "volume_outline":
        return "complete" if counts["volumes"] or str(novel.get("plot_structure") or "").strip() else "pending"
    if step_key == "chapter_outline":
        return "complete" if counts["chapter_outlines"] else "pending"
    if step_key == "sample_chapter":
        return "complete" if counts["written_chapters"] else "pending"
    if step_key == "sample_review":
        return "complete" if counts["self_checks"] or (counts["written_chapters"] and readiness.get("passed")) else "pending"
    if step_key == "batch_generation":
        return "complete" if counts["generation_tasks"] or counts["written_chapters"] >= max(2, int(novel.get("target_chapters") or 1)) else "pending"
    if step_key == "publish_readiness":
        return "complete" if readiness.get("passed") else ("blocked" if int(readiness.get("summary", {}).get("blockers") or 0) else "pending")
    if step_key == "export":
        return "complete" if counts["publish_calibrations"] and readiness.get("passed") else "pending"
    return "pending"


def build_creation_workflow(novel_id: str) -> dict[str, Any]:
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    counts = {
        "characters": int(fetch_one("SELECT COUNT(*) AS count FROM characters WHERE novel_id = ?", (novel_id,))["count"] or 0),
        "volumes": int(fetch_one("SELECT COUNT(*) AS count FROM volumes WHERE novel_id = ?", (novel_id,))["count"] or 0),
        "chapter_outlines": int(fetch_one("SELECT COUNT(*) AS count FROM chapter_outlines WHERE novel_id = ?", (novel_id,))["count"] or 0),
        "written_chapters": int(fetch_one("SELECT COUNT(*) AS count FROM chapters WHERE novel_id = ? AND TRIM(COALESCE(content, '')) <> ''", (novel_id,))["count"] or 0),
        "self_checks": int(fetch_one("SELECT COUNT(*) AS count FROM chapter_self_checks WHERE novel_id = ?", (novel_id,))["count"] or 0),
        "generation_tasks": int(fetch_one("SELECT COUNT(*) AS count FROM generation_tasks WHERE novel_id = ?", (novel_id,))["count"] or 0),
        "publish_calibrations": int(fetch_one("SELECT COUNT(*) AS count FROM publish_calibrations WHERE novel_id = ?", (novel_id,))["count"] or 0),
    }

    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    readiness = evaluate_novel_publish_readiness(novel_id)
    data = {"novel": novel, "counts": counts, "readiness": readiness}
    overrides = _load_overrides(novel_id)
    steps: list[dict[str, Any]] = []
    for template in WORKFLOW_STEPS:
        derived = _derived_status(template["key"], data)
        override = overrides.get(template["key"]) or {}
        status = override.get("status") or derived
        if status not in _ALLOWED_STATUS:
            status = derived
        step = {
            **template,
            "status": status,
            "derived_status": derived,
            "completed_at": override.get("completed_at"),
            "skipped_at": override.get("skipped_at"),
        }
        steps.append(step)

    primary = next((step for step in steps if step["status"] in {"active", "blocked", "pending"}), None)
    blockers = int(readiness.get("summary", {}).get("blockers") or 0)
    return {
        "novel_id": novel_id,
        "mode": "standard",
        "primary_action": {
            "step": primary["key"] if primary else "export",
            "label": primary["label"] if primary else "导出成稿",
            "event": primary["event"] if primary else "open-export",
            "description": primary["description"] if primary else "当前创作路径已完成。",
        },
        "steps": steps,
        "blocked_reason": f"发布检查仍有 {blockers} 个阻断项" if blockers else None,
        "summary": {
            "completed": sum(step["status"] == "complete" for step in steps),
            "skipped": sum(step["status"] == "skipped" for step in steps),
            "total": len(steps),
            "readiness_passed": bool(readiness.get("passed")),
        },
    }


def update_workflow_step(
    novel_id: str,
    step_key: str,
    status: str,
    *,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if status not in _ALLOWED_STATUS:
        raise ValueError("无效的向导状态")
    _step_template(step_key)
    if not fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        raise LookupError("novel not found")

    completed_expr = "CURRENT_TIMESTAMP" if status == "complete" else "NULL"
    skipped_expr = "CURRENT_TIMESTAMP" if status == "skipped" else "NULL"
    execute_query(
        f"""INSERT INTO novel_workflow_state
           (id, novel_id, step_key, status, completed_at, skipped_at, metadata_json, updated_at)
           VALUES (?, ?, ?, ?, {completed_expr}, {skipped_expr}, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(novel_id, step_key) DO UPDATE SET
             status = excluded.status,
             completed_at = CASE WHEN excluded.status = 'complete' THEN CURRENT_TIMESTAMP ELSE NULL END,
             skipped_at = CASE WHEN excluded.status = 'skipped' THEN CURRENT_TIMESTAMP ELSE NULL END,
             metadata_json = excluded.metadata_json,
             updated_at = CURRENT_TIMESTAMP""",
        (
            f"{novel_id}:{step_key}",
            novel_id,
            step_key,
            status,
            json.dumps(metadata or {}, ensure_ascii=False),
        ),
    )
    return build_creation_workflow(novel_id)