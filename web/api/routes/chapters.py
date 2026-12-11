"""
章节管理API路由（简化版）
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from uuid import uuid4
import asyncio
import json
import logging

from web.database import execute_query, fetch_one, fetch_all, async_execute_query, async_fetch_one, async_fetch_all
from llm_client import LLMClient
from web.api.services.quality_prompts import STATIC_SYSTEM_PROMPT
from web.api.services.revision_batch_worker import revision_batch_worker
from web.api.services.chapter_edit_store import (
    ChapterVersionConflictError,
    chapter_content_version,
    create_empty_editor_chapter,
)

EXPAND_SYSTEM_PROMPT = """你是一位专业的网文润色专家，擅长扩写和细节丰富。

核心规则：
1. 只输出扩写后的正文，不要输出任何分析、思考过程或字数统计
2. 禁止使用抽象量词：一丝、一股、一抹、一缕、一道、一阵——用具体描写替代
3. 禁止使用模糊副词：微微、缓缓、渐渐、默默、轻轻、淡淡——用具体动作替代
4. 禁止使用比喻连接词超过1次：仿佛、宛如、犹如、好似、恍若
5. 禁止AI经典表达：嘴角微微上扬、心中一惊、瞳孔一缩、眼中闪过一丝
6. 用"展示"而非"讲述"（Show, don't tell）
7. 句式长短交替，避免整齐划一"""

logger = logging.getLogger(__name__)

router = APIRouter()


def _ai_continue_error_detail(exc: Exception) -> Dict[str, Any]:
    message = str(exc).lower()
    bucket = "llm_provider_unavailable"
    if any(token in message for token in ("402", "quota", "billing", "payment", "rate limit", "ratelimit")) or any(
        token in str(exc) for token in ("用量上限", "余额", "积分", "套餐")
    ):
        bucket = "llm_provider_quota_or_billing"
    elif any(token in message for token in ("401", "403", "unauthor", "authentication", "permission")) or any(
        token in str(exc) for token in ("鉴权", "认证", "权限")
    ):
        bucket = "llm_provider_auth"
    elif any(token in message for token in ("timeout", "timed out")) or "超时" in str(exc):
        bucket = "llm_provider_timeout"
    elif any(token in message for token in ("network", "connection", "urlerror")):
        bucket = "llm_provider_network"
    elif any(token in message for token in ("invalid", "missing text", "empty")) or any(
        token in str(exc) for token in ("返回为空", "响应格式")
    ):
        bucket = "llm_provider_response_shape"

    return {
        "reason": bucket,
        "bucket": bucket,
        "message": "AI续写服务已停止：智能模型供应商当前不可用，请检查模型额度、鉴权或网络后重试。",
        "raw_error_saved": False,
        "raw_response_saved": False,
        "token_saved": False,
        "base_url_saved": False,
    }


def _index_narrative_sidecar(novel_id: str, chapter_number: int, content: str) -> None:
    if not content:
        return
    try:
        from web.api.services.narrative.indexer import index_saved_chapter

        index_saved_chapter(novel_id, chapter_number, content)
    except Exception as exc:
        logger.warning("Narrative sidecar indexing skipped: %s", exc, exc_info=True)


class ChapterCreate(BaseModel):
    novel_id: str
    chapter_number: Optional[int] = None
    title: str
    outline: Optional[str] = None
    content: Optional[str] = ""


class AIExpandRequest(BaseModel):
    novel_id: str
    selected_text: str
    expand_type: str = "detail"


class SelfCheckQueueExecuteRequest(BaseModel):
    action_type: str = "all"
    limit: int = Field(default=5, ge=1, le=10)
    confirm_llm: bool = False
    max_llm_calls: int = Field(default=5, ge=1, le=10)


class LowScoreRevisionDraftRequest(BaseModel):
    chapter_number: Optional[int] = None
    confirm_llm: bool = False


class LowScoreRevisionApplyRequest(BaseModel):
    chapter_number: Optional[int] = None
    draft_content: str = Field(min_length=1)
    confirm_apply: bool = False
    rerun_self_check: bool = True
    confirm_llm: bool = False


class LowScoreRevisionBatchRequest(BaseModel):
    limit: int = Field(default=3, ge=1, le=5)
    confirm_llm: bool = False
    max_llm_calls: int = Field(default=6, ge=1, le=10)
    auto_apply: bool = True
    rerun_self_check: bool = True


class ChapterRevisionRollbackRequest(BaseModel):
    confirm_rollback: bool = False


class LowScoreRevisionBatchCancelRequest(BaseModel):
    confirm_cancel: bool = False


class LowScoreRevisionBatchResumeRequest(BaseModel):
    confirm_resume: bool = False


@router.get("/")
async def list_chapters(novel_id: str):
    """获取章节列表"""
    chapters = await async_fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    return {
        "success": True,
        "data": [{**chapter, "content_version": chapter_content_version(chapter)} for chapter in chapters],
    }


@router.get("/interventions/{novel_id}")
def list_chapter_interventions(novel_id: str) -> Dict[str, Any]:
    """Return offline chapter-level intervention actions for the Web product."""
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")

    chapters = fetch_all(
        "SELECT id, novel_id, chapter_number, title, content, word_count, updated_at FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    self_checks = fetch_all(
        "SELECT chapter_number, overall_rating, checked_at FROM chapter_self_checks WHERE novel_id = ?",
        (novel_id,),
    )
    checks_by_chapter = {item.get("chapter_number"): item for item in self_checks}

    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    readiness = evaluate_novel_publish_readiness(novel_id)
    issues_by_chapter: Dict[int, list[Dict[str, Any]]] = {}
    for issue in readiness.get("issues", []):
        chapter_number = issue.get("chapter_number")
        if chapter_number is None:
            continue
        issues_by_chapter.setdefault(int(chapter_number), []).append(issue)

    target_words = int(novel.get("chapter_length") or 3000)
    interventions = []
    for chapter in chapters:
        chapter_number = int(chapter.get("chapter_number") or 0)
        word_count = int(chapter.get("word_count") or len(chapter.get("content") or ""))
        word_ratio = round(word_count / max(target_words, 1), 2)
        issues = issues_by_chapter.get(chapter_number, [])
        blockers = sum(1 for issue in issues if issue.get("severity") == "blocker")
        warnings = sum(1 for issue in issues if issue.get("severity") == "warning")
        check = checks_by_chapter.get(chapter_number)
        priority = "blocker" if blockers else "warning" if warnings or word_ratio < 0.7 or not check else "ready"
        interventions.append({
            "chapter_id": chapter.get("id"),
            "chapter_number": chapter_number,
            "title": chapter.get("title") or f"第{chapter_number}章",
            "word_count": word_count,
            "target_words": target_words,
            "word_ratio": word_ratio,
            "has_self_check": bool(check),
            "self_check_rating": check.get("overall_rating") if check else "",
            "checked_at": check.get("checked_at") if check else None,
            "issue_count": len(issues),
            "blockers": blockers,
            "warnings": warnings,
            "priority": priority,
            "issues": [
                {
                    "code": issue.get("code", ""),
                    "severity": issue.get("severity", ""),
                    "message": issue.get("message", ""),
                    "suggestion": issue.get("suggestion", ""),
                }
                for issue in issues
            ],
            "actions": [
                {"type": "edit", "label": "编辑章节", "target": f"/editor?novel_id={novel_id}&chapter_id={chapter.get('id')}"},
                {"type": "checklist", "label": "清单检查", "target": "/api/generator/checklist/check"},
                {"type": "anti_slop", "label": "反套路检查", "target": f"/api/novels/{novel_id}/anti-slop/{chapter_number}"},
                {"type": "rule_audit", "label": "规则审计", "target": f"/api/novels/{novel_id}/rule-audit/{chapter_number}"},
                {"type": "continue", "label": "局部续写", "target": "/api/chapters/ai-continue"},
            ],
        })

    summary = {
        "total": len(interventions),
        "blocker": sum(1 for item in interventions if item["priority"] == "blocker"),
        "warning": sum(1 for item in interventions if item["priority"] == "warning"),
        "ready": sum(1 for item in interventions if item["priority"] == "ready"),
        "llm_calls": False,
    }
    return {"success": True, "data": {"novel_id": novel_id, "summary": summary, "chapters": interventions}}


@router.get("/self-check-plan/{novel_id}")
def get_self_check_plan(novel_id: str) -> Dict[str, Any]:
    """Return a metadata-only plan for missing or weak chapter self-checks."""
    from web.api.services.chapter_self_check_plan import build_self_check_plan

    try:
        plan = build_self_check_plan(novel_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": plan}


@router.get("/self-check-queue/{novel_id}")
def get_self_check_queue(novel_id: str, action_type: str = "all", limit: int = 20) -> Dict[str, Any]:
    """Return a dry-run queue preview for self-check follow-up actions."""
    from web.api.services.chapter_self_check_plan import build_self_check_queue

    try:
        queue = build_self_check_queue(novel_id, action_type=action_type, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": queue}


@router.post("/self-check-queue/{novel_id}/execute")
async def execute_self_check_queue_route(
    novel_id: str,
    request: SelfCheckQueueExecuteRequest,
) -> Dict[str, Any]:
    """Execute a bounded self-check queue after explicit LLM confirmation."""
    from web.api.services.chapter_self_check_plan import execute_self_check_queue

    try:
        result = await execute_self_check_queue(
            novel_id,
            action_type=request.action_type,
            limit=request.limit,
            confirm_llm=request.confirm_llm,
            max_llm_calls=request.max_llm_calls,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="novel not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/self-check-queue/{novel_id}/revision-draft")
async def create_self_check_revision_draft_route(
    novel_id: str,
    request: LowScoreRevisionDraftRequest,
) -> Dict[str, Any]:
    """Generate a draft-only revision for one low-score self-check chapter."""
    from web.api.services.chapter_self_check_plan import create_low_score_revision_draft

    try:
        result = await create_low_score_revision_draft(
            novel_id,
            chapter_number=request.chapter_number,
            confirm_llm=request.confirm_llm,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="novel or chapter not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/self-check-queue/{novel_id}/revision-apply")
async def apply_self_check_revision_draft_route(
    novel_id: str,
    request: LowScoreRevisionApplyRequest,
) -> Dict[str, Any]:
    """Apply a confirmed low-score revision draft and keep a rollback snapshot."""
    from web.api.services.chapter_self_check_plan import apply_low_score_revision_draft

    try:
        result = await apply_low_score_revision_draft(
            novel_id,
            chapter_number=request.chapter_number,
            draft_content=request.draft_content,
            confirm_apply=request.confirm_apply,
            rerun_self_check=request.rerun_self_check,
            confirm_llm=request.confirm_llm,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="novel or chapter not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/self-check-queue/{novel_id}/revision-batch")
async def execute_self_check_revision_batch_route(
    novel_id: str,
    request: LowScoreRevisionBatchRequest,
) -> Dict[str, Any]:
    """Execute a bounded low-score revision batch with per-chapter rollback snapshots."""
    from web.api.services.chapter_self_check_plan import execute_low_score_revision_batch

    try:
        result = await execute_low_score_revision_batch(
            novel_id,
            limit=request.limit,
            confirm_llm=request.confirm_llm,
            max_llm_calls=request.max_llm_calls,
            auto_apply=request.auto_apply,
            rerun_self_check=request.rerun_self_check,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="novel not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/self-check-queue/{novel_id}/revision-batch/start")
async def start_self_check_revision_batch_route(
    novel_id: str,
    request: LowScoreRevisionBatchRequest,
) -> Dict[str, Any]:
    """Start a bounded low-score revision batch in the background."""
    from web.api.services.chapter_self_check_plan import prepare_low_score_revision_batch

    try:
        result = prepare_low_score_revision_batch(
            novel_id,
            limit=request.limit,
            confirm_llm=request.confirm_llm,
            max_llm_calls=request.max_llm_calls,
            auto_apply=request.auto_apply,
            rerun_self_check=request.rerun_self_check,
        )
        revision_batch_worker.schedule(result["batch_id"])
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="novel not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.get("/revision-batches/{batch_id}")
def get_self_check_revision_batch_route(batch_id: str) -> Dict[str, Any]:
    """Return metadata-only progress for a low-score revision batch."""
    from web.api.services.chapter_self_check_plan import get_low_score_revision_batch

    try:
        result = get_low_score_revision_batch(batch_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="revision batch not found") from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/{batch_id}/cancel")
def cancel_self_check_revision_batch_route(
    batch_id: str,
    request: LowScoreRevisionBatchCancelRequest,
) -> Dict[str, Any]:
    """Cancel pending work in a low-score revision batch."""
    from web.api.services.chapter_self_check_plan import cancel_low_score_revision_batch

    try:
        result = cancel_low_score_revision_batch(
            batch_id,
            confirm_cancel=request.confirm_cancel,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="revision batch not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/{batch_id}/retry-failed")
async def retry_failed_self_check_revision_batch_route(batch_id: str) -> Dict[str, Any]:
    """Retry failed items in a low-score revision batch in the background."""
    from web.api.services.chapter_self_check_plan import retry_failed_low_score_revision_batch

    try:
        result = retry_failed_low_score_revision_batch(batch_id)
        revision_batch_worker.schedule(batch_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="revision batch not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/{batch_id}/resume")
async def resume_self_check_revision_batch_route(
    batch_id: str,
    request: LowScoreRevisionBatchResumeRequest,
) -> Dict[str, Any]:
    """Resume a stale interrupted low-score revision batch in the background."""
    from web.api.services.chapter_self_check_plan import resume_interrupted_low_score_revision_batch

    try:
        result = resume_interrupted_low_score_revision_batch(
            batch_id,
            confirm_resume=request.confirm_resume,
        )
        if result.get("status") not in {"completed", "completed_with_issues", "failed", "cancelled"}:
            revision_batch_worker.schedule(batch_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="revision batch not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revisions/{revision_id}/rollback")
def rollback_chapter_revision_route(
    revision_id: str,
    request: ChapterRevisionRollbackRequest,
) -> Dict[str, Any]:
    """Rollback an applied chapter revision without returning snapshot content."""
    from web.api.services.chapter_self_check_plan import rollback_chapter_revision

    try:
        result = rollback_chapter_revision(
            revision_id,
            confirm_rollback=request.confirm_rollback,
        )
    except ChapterVersionConflictError as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="revision snapshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/")
async def create_chapter(chapter: ChapterCreate) -> Dict[str, Any]:
    """创建章节（支持大纲和正文）"""
    results = []
    created_chapter_id = None

    if chapter.outline:
        outline_id = str(uuid4())
        ch_num = chapter.chapter_number
        if ch_num is None:
            existing = await async_fetch_all(
                "SELECT * FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number DESC LIMIT 1",
                (chapter.novel_id,)
            )
            ch_num = ((existing[0]["chapter_number"] or 0) + 1) if existing else 1
        existing_outline = await async_fetch_one(
            "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
            (chapter.novel_id, ch_num)
        )
        if existing_outline:
            await async_execute_query(
                "UPDATE chapter_outlines SET title = ?, outline = ? WHERE novel_id = ? AND chapter_number = ?",
                (chapter.title, chapter.outline, chapter.novel_id, ch_num)
            )
            results.append(f"大纲第{ch_num}章已更新")
        else:
            await async_execute_query(
                "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
                (outline_id, chapter.novel_id, ch_num, chapter.title, chapter.outline)
            )
            results.append(f"大纲第{ch_num}章已创建")

    has_content = "content" in chapter.model_fields_set and chapter.content is not None
    if has_content:
        ch_num = chapter.chapter_number
        if ch_num is None:
            existing = await async_fetch_all(
                "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number DESC LIMIT 1",
                (chapter.novel_id,)
            )
            ch_num = ((existing[0]["chapter_number"] or 0) + 1) if existing else 1
        try:
            from web.api.services.chapter_write_service import (
                ChapterContractBlockedError,
                ChapterIntegrityBlockedError,
                save_chapter_content_async,
            )

            if chapter.content == "":
                saved_chapter = await asyncio.to_thread(
                    create_empty_editor_chapter, chapter.novel_id, chapter.title,
                    chapter.chapter_number,
                )
                created = await async_fetch_one(
                    "SELECT chapter_number FROM chapters WHERE id = ?", (saved_chapter["chapter_id"],),
                )
                ch_num = created["chapter_number"]
            else:
                saved_chapter = await save_chapter_content_async(
                    novel_id=chapter.novel_id,
                    chapter_number=ch_num,
                    title=chapter.title,
                    content=chapter.content,
                    word_count=len(chapter.content),
                )
        except ChapterVersionConflictError as exc:
            raise HTTPException(status_code=409, detail=exc.detail) from exc
        except LookupError as exc:
            raise HTTPException(status_code=404, detail="小说不存在") from exc
        except ChapterIntegrityBlockedError as exc:
            raise HTTPException(
                status_code=400,
                detail={"message": str(exc), "manuscript_integrity": exc.report},
            ) from exc
        except ChapterContractBlockedError as exc:
            raise HTTPException(
                status_code=400,
                detail={"message": str(exc), "chapter_result_contract": exc.report},
            ) from exc
        created_chapter_id = saved_chapter["chapter_id"]
        results.append(f"正文第{ch_num}章已{'创建' if saved_chapter.get('created') else '更新'}")

    if not results:
        ch_num = chapter.chapter_number or 1
        outline_id = str(uuid4())
        await async_execute_query(
            "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
            (outline_id, chapter.novel_id, ch_num, chapter.title, "")
        )
        results.append(f"大纲第{ch_num}章已创建（空大纲）")

    result_data = {"message": "；".join(results)}
    if created_chapter_id:
        result_data["chapter_id"] = created_chapter_id
        created_chapter = await async_fetch_one("SELECT * FROM chapters WHERE id = ?", (created_chapter_id,))
        if created_chapter:
            result_data["content_version"] = chapter_content_version(created_chapter)
    if "saved_chapter" in locals() and saved_chapter.get("chapter_result_contract"):
        result_data["chapter_result_contract"] = saved_chapter["chapter_result_contract"]

    return {"success": True, "data": result_data}


@router.get("/detail/{chapter_id}")
async def get_chapter(chapter_id: str):
    chapter = await async_fetch_one("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    return {"success": True, "data": {**chapter, "content_version": chapter_content_version(chapter)}}


@router.get("/detail/{chapter_id}/artifacts")
async def list_chapter_artifacts_route(
    chapter_id: str,
    include_content: bool = False,
) -> Dict[str, Any]:
    """查看章节生成 Artifact，默认只返回版本元数据。"""
    from web.api.services.artifact_store import list_chapter_artifacts

    chapter = await async_fetch_one(
        "SELECT novel_id, chapter_number FROM chapters WHERE id = ?",
        (chapter_id,),
    )
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    artifacts = list_chapter_artifacts(
        chapter["novel_id"],
        chapter["chapter_number"],
        include_content=include_content,
    )
    return {"success": True, "data": artifacts}


@router.get("/detail/{chapter_id}/evidence-chain")
async def get_chapter_evidence_chain(chapter_id: str) -> Dict[str, Any]:
    """查看计划、候选稿、审核稿和正式正文的证据链。"""
    from web.api.services.artifact_store import build_evidence_chain
    from web.api.services.quality_report_store import get_latest_quality_report

    chapter = await async_fetch_one(
        "SELECT novel_id, chapter_number FROM chapters WHERE id = ?",
        (chapter_id,),
    )
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    return {
        "success": True,
        "data": {**build_evidence_chain(chapter["novel_id"], chapter["chapter_number"]), "quality_report": get_latest_quality_report(chapter["novel_id"], chapter["chapter_number"])},
    }


class QualityRecheckRequest(BaseModel):
    artifact_id: Optional[str] = None
    confirm_llm: bool = False


class RevisionPreviewRequest(BaseModel):
    items: list[dict]

class RevisionApplyRequest(BaseModel):
    items: list[dict]
    confirm_apply: bool = False


class RevisionBatchApplyRequest(BaseModel):
    novel_id: str
    items: list[dict]
    confirm_apply: bool = False
    apply_policy: str = "manual"
    start_chapter: Optional[int] = None
    end_chapter: Optional[int] = None
    chapter_numbers: Optional[list[int]] = None
    preview_only: bool = False


class RevisionUndoRequest(BaseModel):
    confirm_undo: bool = False

class ChapterReorder(BaseModel):
    orders: list


@router.post("/detail/{chapter_id}/quality-recheck")
async def quality_recheck_route(
    chapter_id: str,
    request: QualityRecheckRequest,
) -> Dict[str, Any]:
    """对指定章节或 Artifact 执行显式 LLM 质量复检。"""
    from web.api.services.quality_recheck import run_quality_recheck

    chapter = await async_fetch_one(
        "SELECT novel_id, chapter_number FROM chapters WHERE id = ?",
        (chapter_id,),
    )
    if not chapter:
        raise HTTPException(status_code=404, detail="chapter not found")
    try:
        result = await run_quality_recheck(
            novel_id=chapter["novel_id"],
            chapter_number=int(chapter["chapter_number"]),
            artifact_id=request.artifact_id,
            confirm_llm=request.confirm_llm,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/preview")
def preview_revision_batch(request: RevisionPreviewRequest) -> Dict[str, Any]:
    """生成批量修订预览，不修改正式正文。"""
    from web.api.services.revision_diff import preview_revisions
    return {"success": True, "data": preview_revisions(request.items)}


@router.post("/revision-batches/apply-plan")
def build_revision_apply_plan(request: RevisionApplyRequest) -> Dict[str, Any]:
    from web.api.services.revision_diff import build_apply_plan, preview_revisions
    return {"success": True, "data": build_apply_plan(preview_revisions(request.items), confirm_apply=request.confirm_apply)}


@router.post("/revision-batches/apply")
async def apply_revision_batch_route(request: RevisionBatchApplyRequest) -> Dict[str, Any]:
    """确认应用批量修订，并为每章保存可撤销快照。"""
    from web.api.services.revision_batch_apply import apply_revision_batch

    try:
        result = await apply_revision_batch(
            novel_id=request.novel_id,
            items=request.items,
            confirm_apply=request.confirm_apply,
            apply_policy=request.apply_policy,
            start_chapter=request.start_chapter,
            end_chapter=request.end_chapter,
            chapter_numbers=request.chapter_numbers,
            preview_only=request.preview_only,
        )
    except ChapterVersionConflictError as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/{batch_id}/undo")
def undo_revision_batch_route(batch_id: str, request: RevisionUndoRequest) -> Dict[str, Any]:
    """撤销整批已应用章节，重复撤销和版本冲突均拒绝。"""
    from web.api.services.revision_batch_apply import undo_revision_batch

    try:
        result = undo_revision_batch(batch_id=batch_id, confirm_undo=request.confirm_undo)
    except ChapterVersionConflictError as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/revision-batches/{batch_id}/items/{chapter_number}/undo")
def undo_revision_batch_item_route(
    batch_id: str,
    chapter_number: int,
    request: RevisionUndoRequest,
) -> Dict[str, Any]:
    """只撤销指定章节的修订，不影响同批次其他章节。"""
    from web.api.services.revision_batch_apply import undo_revision_batch_item

    try:
        result = undo_revision_batch_item(
            batch_id=batch_id,
            chapter_number=chapter_number,
            confirm_undo=request.confirm_undo,
        )
    except ChapterVersionConflictError as exc:
        raise HTTPException(status_code=409, detail=exc.detail) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}

@router.put("/reorder")
def reorder_chapters(data: ChapterReorder) -> Dict[str, Any]:
    if not data.orders:
        raise HTTPException(status_code=400, detail="排序数据不能为空")
    try:
        for item in data.orders:
            execute_query(
                "UPDATE chapters SET chapter_number = ? WHERE id = ?",
                (item["chapter_number"], item["id"])
            )
        return {"success": True, "data": {"message": "章节顺序已更新"}}
    except Exception as e:
        logger.error(f"章节排序失败: {e}")
        raise HTTPException(status_code=500, detail="章节排序失败")


class ChapterUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    word_count: Optional[int] = None
    expected_content_version: Optional[str] = Field(default=None, pattern=r"^[0-9a-f]{64}$", strict=True)


@router.put("/detail/{chapter_id}")
async def update_chapter(chapter_id: str, data: ChapterUpdate):
    chapter = await async_fetch_one("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    if data.expected_content_version is not None:
        current_version = chapter_content_version(chapter)
        if data.expected_content_version != current_version:
            raise HTTPException(
                status_code=409, detail=ChapterVersionConflictError(current_version).detail,
            )
    
    ALLOWED_UPDATE_FIELDS = frozenset(['title', 'content', 'word_count'])
    updates = []
    params = []
    if data.title is not None:
        updates.append("title = ?")
        params.append(data.title)
    if data.content is not None:
        updates.append("content = ?")
        params.append(data.content)
    if data.word_count is not None:
        updates.append("word_count = ?")
        params.append(data.word_count)
    
    if updates:
        try:
            from web.api.services.chapter_write_service import (
                ChapterContractBlockedError,
                ChapterIntegrityBlockedError,
                update_chapter_by_id_async,
            )

            saved_chapter = await update_chapter_by_id_async(
                chapter_id,
                title=data.title,
                content=data.content,
                word_count=data.word_count,
                expected_content_version=data.expected_content_version,
            )
        except ChapterVersionConflictError as exc:
            raise HTTPException(status_code=409, detail=exc.detail) from exc
        except ChapterIntegrityBlockedError as exc:
            raise HTTPException(
                status_code=400,
                detail={"message": str(exc), "manuscript_integrity": exc.report},
            ) from exc
        except ChapterContractBlockedError as exc:
            raise HTTPException(
                status_code=400,
                detail={"message": str(exc), "chapter_result_contract": exc.report},
            ) from exc
    
    result_data = {
        "message": "章节已更新",
        "saved": True,
        "snapshot_created": False,
        "revision_id": None,
        "content_version": chapter_content_version(chapter),
    }
    if "saved_chapter" in locals():
        for field in ("saved", "snapshot_created", "revision_id", "content_version", "post_save_warning"):
            if field in saved_chapter:
                result_data[field] = saved_chapter[field]
    if "saved_chapter" in locals() and saved_chapter.get("chapter_result_contract"):
        result_data["chapter_result_contract"] = saved_chapter["chapter_result_contract"]
    return {"success": True, "data": result_data}


@router.get("/self-check/{novel_id}/{chapter_number}")
async def get_self_check_result(novel_id: str, chapter_number: int):
    """获取章节自检结果"""
    try:
        result = await async_fetch_one(
            "SELECT * FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, chapter_number)
        )
        if not result:
            return {"success": True, "data": {"has_check": False, "message": "暂无自检结果"}}
        return {"success": True, "data": {"has_check": True, "check": result}}
    except Exception as e:
        raise HTTPException(status_code=500, detail="查询失败")


@router.get("/self-checks/{novel_id}")
async def get_all_self_checks(novel_id: str):
    """获取小说所有章节的自检结果"""
    try:
        results = await async_fetch_all(
            "SELECT * FROM chapter_self_checks WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )
        return {"success": True, "data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail="查询失败")


# ========== 伏笔管理端点 ==========

class ForeshadowCreate(BaseModel):
    novel_id: str
    description: str
    chapter_planted: int
    expected_payoff_chapter: Optional[int] = None
    importance: str = "normal"


class ForeshadowUpdate(BaseModel):
    description: Optional[str] = None
    expected_payoff_chapter: Optional[int] = None
    importance: Optional[str] = None
    status: Optional[str] = None
    actual_payoff_chapter: Optional[int] = None


@router.get("/foreshadows/{novel_id}")
async def list_foreshadows(novel_id: str):
    """获取小说的所有伏笔"""
    memories = await async_fetch_all(
        'SELECT * FROM novel_memory WHERE novel_id = ? AND memory_type = "foreshadowing"',
        (novel_id,)
    )
    foreshadows = []
    for m in memories:
        try:
            fdata = json.loads(m['memory_data'])
            fdata['id'] = m['id']
            fdata['memory_key'] = m['memory_key']
            foreshadows.append(fdata)
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    return {"success": True, "data": foreshadows}


@router.post("/foreshadows")
async def create_foreshadow(data: ForeshadowCreate):
    """手动创建伏笔"""
    memory_key = f"fs_{data.chapter_planted}_{uuid4().hex[:6]}"
    fdata = {
        "description": data.description,
        "chapter_planted": data.chapter_planted,
        "expected_payoff_chapter": data.expected_payoff_chapter,
        "importance": data.importance,
        "status": "planted"
    }
    await async_execute_query(
        'INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data) VALUES (?, "foreshadowing", ?, ?)',
        (data.novel_id, memory_key, json.dumps(fdata, ensure_ascii=False))
    )
    return {"success": True, "data": {"message": "伏笔已创建", "key": memory_key}}


@router.put("/foreshadows/{novel_id}/{memory_key}")
async def update_foreshadow(novel_id: str, memory_key: str, data: ForeshadowUpdate):
    """更新伏笔状态（如标记为已回收）"""
    existing = await async_fetch_one(
        'SELECT * FROM novel_memory WHERE novel_id = ? AND memory_type = "foreshadowing" AND memory_key = ?',
        (novel_id, memory_key)
    )
    if not existing:
        raise HTTPException(status_code=404, detail="伏笔不存在")
    
    fdata = json.loads(existing['memory_data'])
    if data.description is not None:
        fdata['description'] = data.description
    if data.expected_payoff_chapter is not None:
        fdata['expected_payoff_chapter'] = data.expected_payoff_chapter
    if data.importance is not None:
        fdata['importance'] = data.importance
    if data.status is not None:
        fdata['status'] = data.status
    if data.actual_payoff_chapter is not None:
        fdata['actual_payoff_chapter'] = data.actual_payoff_chapter
    
    await async_execute_query(
        'UPDATE novel_memory SET memory_data = ?, updated_at = CURRENT_TIMESTAMP WHERE novel_id = ? AND memory_type = "foreshadowing" AND memory_key = ?',
        (json.dumps(fdata, ensure_ascii=False), novel_id, memory_key)
    )
    return {"success": True, "data": {"message": "伏笔已更新"}}


@router.get("/foreshadows-urgent/{novel_id}")
async def get_urgent_foreshadows(novel_id: str, current_chapter: int = 1):
    """获取需要紧急回收的伏笔"""
    memories = await async_fetch_all(
        'SELECT * FROM novel_memory WHERE novel_id = ? AND memory_type = "foreshadowing"',
        (novel_id,)
    )
    urgent = []
    for m in memories:
        try:
            fdata = json.loads(m['memory_data'])
            if fdata.get('status') == 'planted':
                planted = fdata.get('chapter_planted', 0)
                expected = fdata.get('expected_payoff_chapter')
                gap = current_chapter - planted
                if gap > 10 or (expected and current_chapter >= expected):
                    fdata['id'] = m['id']
                    fdata['memory_key'] = m['memory_key']
                    fdata['urgency'] = 'overdue' if (expected and current_chapter >= expected) else 'warning'
                    urgent.append(fdata)
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    return {"success": True, "data": urgent}


# ========== AI续写端点 ==========

class AIContinueRequest(BaseModel):
    novel_id: str
    current_content: str
    continue_length: int = Field(default=500, ge=100, le=5000)
    style_hint: str = ""
    stream: bool = False
    outline: Optional[str] = ""
    retry_count: int = Field(default=3, ge=1, le=3)
    timeout_seconds: float = Field(default=120.0, ge=10.0, le=300.0)


@router.post("/ai-continue")
async def ai_continue_writing(request: AIContinueRequest):
    """
    AI续写 - 基于当前内容继续写作
    
    支持流式(SSE)和非流式两种模式：
    - stream=False: 一次性返回完整续写内容
    - stream=True: SSE流式返回，实时推送生成内容
    """
    try:
        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (request.novel_id,))
        genre = novel.get('genre', '玄幻') if novel else '玄幻'
        
        characters = await async_fetch_all(
            "SELECT name, personality, speech_habits FROM characters WHERE novel_id = ?",
            (request.novel_id,)
        )
        char_brief = ""
        if characters:
            char_brief = "当前角色：" + "、".join(
                f"{c['name']}({c.get('personality', '')})" for c in characters[:5]
            )
        
        outline_block = ""
        if request.outline:
            outline_block = f"""
【本章大纲指引】
{request.outline}

请严格按照大纲指引的方向续写，确保情节发展与大纲一致。"""

        prompt = f"""请续写以下{genre}小说内容，保持风格和节奏一致。

{char_brief}

{request.style_hint}
{outline_block}

【当前内容（最后部分）】
{request.current_content[-2000:]}

【续写要求】
- 续写约{request.continue_length}字
- **对话占比必须达到15-25%**，每写2-3段叙述后必须穿插角色对话，通过对话推进剧情、展现性格、传递信息
- 保持与前文一致的风格和语气
- 自然衔接，不要重复前文内容
- 章节结尾必须设置强烈悬念（未解之谜/新威胁/关系变化/身份悬念）
- 确保每段至少有一个变化点（信息/关系/局势/认知/身份）
- 用具体感官细节替代抽象量词，用具体动作替代模糊副词
- 禁止使用"嘴角微微上扬""心中一惊""瞳孔一缩"等AI经典表达
- "忽然""突然"每千字最多出现1次，用具体动作或环境变化替代突转
- 不要写"续写如下"等提示语

请直接输出续写内容："""

        system_prompt = STATIC_SYSTEM_PROMPT

        if request.stream:
            async def generate_stream():
                llm = LLMClient()
                full_content = ""
                loop = asyncio.get_running_loop()
                queue = asyncio.Queue()
                
                def on_chunk(chunk_text):
                    loop.call_soon_threadsafe(queue.put_nowait, chunk_text)
                
                def run_generation():
                    nonlocal full_content
                    try:
                        result = ""
                        for chunk in llm.generate_with_stream(
                            prompt=prompt,
                            system_prompt=system_prompt,
                            callback=on_chunk
                        ):
                            result = chunk
                        full_content = result
                    except Exception as e:
                        loop.call_soon_threadsafe(queue.put_nowait, f"__ERROR__{str(e)}")
                    finally:
                        loop.call_soon_threadsafe(queue.put_nowait, "__DONE__")
                
                import threading
                thread = threading.Thread(target=run_generation, daemon=True)
                thread.start()
                
                while True:
                    try:
                        item = await asyncio.wait_for(queue.get(), timeout=15)
                    except asyncio.TimeoutError:
                        yield ":keepalive\n\n"
                        continue
                    
                    if item == "__DONE__":
                        yield f"data: {json.dumps({'done': True, 'length': len(full_content)}, ensure_ascii=False)}\n\n"
                        break
                    
                    if item.startswith("__ERROR__"):
                        yield f"data: {json.dumps({'error': item[9:]}, ensure_ascii=False)}\n\n"
                        break
                    
                    full_content += item
                    data = json.dumps({"content": item, "length": len(full_content)}, ensure_ascii=False)
                    yield f"data: {data}\n\n"
            
            return StreamingResponse(
                generate_stream(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no"
                }
            )
        
        llm = LLMClient()
        continuation = await llm.async_generate_text(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.75,
            max_tokens=request.continue_length * 2,
            retry_count=request.retry_count,
            timeout=request.timeout_seconds,
        )
        
        if not continuation:
            raise HTTPException(status_code=500, detail="AI续写返回为空")
        
        return {
            "success": True,
            "data": {
                "continuation": continuation,
                "length": len(continuation)
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        detail = _ai_continue_error_detail(e)
        logger.error("AI续写失败: %s", detail["bucket"], exc_info=True)
        raise HTTPException(status_code=503, detail=detail)


@router.post("/ai-expand")
async def ai_expand_content(request: AIExpandRequest):
    """
    AI扩写 - 对选中文本进行扩写

    expand_type: detail(细节扩写) / emotion(情感扩写) / action(动作扩写)
    """
    novel_id = request.novel_id
    selected_text = request.selected_text
    expand_type = request.expand_type

    if expand_type not in ("detail", "emotion", "action"):
        raise HTTPException(status_code=400, detail="expand_type 必须是 detail/emotion/action")
    if not selected_text.strip():
        raise HTTPException(status_code=400, detail="selected_text 不能为空")
    try:
        original_len = len(selected_text)
        target_min = max(original_len * 2, 100)
        target_max = max(original_len * 3, 200)

        expand_prompts = {
            "detail": {
                "prefix": "请将以下内容扩写，增加感官细节、环境描写和氛围营造。",
                "guide": "扩写方向：视觉细节（光影/色彩/形状）、听觉细节（声响/音调）、触觉细节（温度/质感）、嗅觉细节（气味）、环境氛围（天气/光线/空间感）"
            },
            "emotion": {
                "prefix": "请将以下内容扩写，增加角色的内心独白、情感波动和心理变化。",
                "guide": "扩写方向：当下的情绪感受→情绪的来源和触发→内心独白或回忆闪回→情绪对行为的影响→情绪的转化或决定"
            },
            "action": {
                "prefix": "请将以下内容扩写，增加动作细节、招式描写和战斗节奏。",
                "guide": "扩写方向：动作分解（起手/发力/收招）、力量感和速度感、招式效果和环境反馈、对手反应、节奏变化（快慢交替）"
            }
        }
        
        expand_config = expand_prompts.get(expand_type, expand_prompts["detail"])
        
        prompt = f"""{expand_config['prefix']}

【原文】
{selected_text}

【扩写指引】
{expand_config['guide']}

【要求】
- 扩写后至少{target_min}字，不超过{target_max}字
- 保持原文核心意思不变，风格一致
- 直接输出扩写后的正文，不要输出任何分析、说明或字数统计"""

        max_tokens = max(min(original_len * 6, 1500), 400)

        try:
            llm = LLMClient()
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"LLM客户端初始化失败，请检查API配置: {str(e)}")
        expanded = await llm.async_generate_text(
            prompt=prompt,
            system_prompt=EXPAND_SYSTEM_PROMPT,
            temperature=0.7,
            max_tokens=max_tokens
        )
        
        if not expanded:
            raise HTTPException(status_code=500, detail="AI扩写返回为空")
        
        return {
            "success": True,
            "data": {
                "expanded_text": expanded,
                "original_length": len(selected_text),
                "expanded_length": len(expanded)
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI扩写失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


@router.get("/export/{novel_id}")
def export_novel(novel_id: str, format: str = "txt"):
    """
    导出小说 - 支持多种格式
    
    format: txt/markdown/json
    """
    if format not in ("txt", "markdown", "json"):
        raise HTTPException(status_code=400, detail="format 必须是 txt/markdown/json")
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    
    chapters = fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    
    if not chapters:
        raise HTTPException(status_code=404, detail="暂无章节可导出")
    
    if format == "json":
        export_data = {
            "novel": {k: v for k, v in dict(novel).items()},
            "chapters": [
                {
                    "chapter_number": ch.get('chapter_number', 0),
                    "title": ch.get('title', ''),
                    "content": ch.get('content', ''),
                    "word_count": ch.get('word_count', 0)
                }
                for ch in chapters
            ],
            "total_chapters": len(chapters),
            "total_words": sum(ch.get('word_count', 0) for ch in chapters)
        }
        return {"success": True, "data": {"export": export_data, "format": "json"}}
    
    elif format == "markdown":
        lines = [f"# {novel['title']}\n"]
        if novel.get('author'):
            lines.append(f"作者：{novel['author']}\n")
        lines.append(f"题材：{novel.get('genre', '未设定')}\n")
        lines.append(f"总字数：{sum(ch.get('word_count', 0) for ch in chapters)}\n\n---\n")
        
        for ch in chapters:
            lines.append(f"\n## 第{ch['chapter_number']}章 {ch.get('title', '')}\n\n")
            lines.append(ch.get('content', '') + "\n")
        
        return {"success": True, "data": {"content": "\n".join(lines), "format": "markdown"}}
    
    else:
        lines = [f"{novel['title']}\n{'='*40}\n"]
        if novel.get('author'):
            lines.append(f"作者：{novel['author']}\n")
        lines.append(f"题材：{novel.get('genre', '未设定')}\n")
        lines.append(f"总字数：{sum(ch.get('word_count', 0) for ch in chapters)}\n\n")
        
        for ch in chapters:
            lines.append(f"\n第{ch['chapter_number']}章 {ch.get('title', '')}\n{'-'*30}\n\n")
            lines.append(ch.get('content', '') + "\n")
        
        return {"success": True, "data": {"content": "\n".join(lines), "format": "txt"}}


class OutlineUpdate(BaseModel):
    title: Optional[str] = ""
    outline: Optional[str] = ""


@router.get("/outlines/{novel_id}")
def list_outlines(novel_id: str):
    """获取小说的大纲列表"""
    outlines = fetch_all(
        "SELECT * FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    return {"success": True, "data": [dict(o) for o in outlines]}


@router.put("/outlines/{novel_id}/{chapter_number}")
def update_outline(novel_id: str, chapter_number: int, data: OutlineUpdate):
    """创建或更新大纲"""
    existing = fetch_one(
        "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    if existing:
        execute_query(
            "UPDATE chapter_outlines SET title = ?, outline = ? WHERE novel_id = ? AND chapter_number = ?",
            (data.title, data.outline, novel_id, chapter_number)
        )
    else:
        execute_query(
            "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
            (str(uuid4()), novel_id, chapter_number, data.title, data.outline)
        )
    return {"success": True, "data": {"message": "大纲已保存"}}


@router.delete("/outlines/{novel_id}/{chapter_number}")
def delete_outline(novel_id: str, chapter_number: int):
    """删除大纲"""
    execute_query(
        "DELETE FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    return {"success": True, "data": {"message": "大纲已删除"}}


@router.delete("/{chapter_id}")
def delete_chapter(chapter_id: str):
    chapter = fetch_one("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    execute_query("DELETE FROM chapters WHERE id = ?", (chapter_id,))
    return {"success": True, "data": {"message": "章节已删除"}}


class CharacterIssueRevisionRequest(BaseModel):
    chapter_number: int = Field(..., ge=1)
    issue_type: str = ""
    issue_description: str = ""
    confirm_llm: bool = False


class CharacterIssueApplyRequest(BaseModel):
    chapter_number: int = Field(..., ge=1)
    draft_content: str
    confirm_apply: bool = False


@router.get("/character-issues/{novel_id}")
def get_character_consistency_issues(novel_id: str):
    """M119：扫描全部章节的人物一致性问题"""
    from web.api.services.chapter_character_audit import audit_character_consistency

    try:
        novel = fetch_one("SELECT id, title FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail="小说不存在")

        chapters = fetch_all(
            """SELECT c.id, c.chapter_number, c.title, c.content, c.word_count
               FROM chapters c
               WHERE c.novel_id = ?
               ORDER BY c.chapter_number""",
            (novel_id,),
        )
        if not chapters:
            return {"success": True, "data": {"total_chapters": 0, "issues_count": 0, "chapters": []}}

        characters = fetch_all(
            "SELECT * FROM characters WHERE novel_id = ?",
            (novel_id,),
        )

        dynamic_states = {}
        state_rows = fetch_all(
            """SELECT cds.character_name, cds.ability_status, cds.emotional_state
               FROM character_dynamic_state cds
               WHERE cds.novel_id = ?
               ORDER BY cds.id DESC""",
            (novel_id,),
        )
        seen = set()
        for row in state_rows:
            name = row.get("character_name", "")
            if name and name not in seen:
                seen.add(name)
                dynamic_states[name] = {
                    "ability_status": row.get("ability_status", ""),
                    "emotional_state": row.get("emotional_state", ""),
                }

        context = {
            "truth_files": {"character_matrix": {"characters": [
                {k: v for k, v in c.items() if k != "content"} for c in characters
            ]}},
            "character_dynamic_states": dynamic_states,
            "novel": {"id": novel_id},
        }

        chapter_issues: list[dict[str, Any]] = []
        total_issues = 0

        for ch in chapters:
            content = ch.get("content") or ""
            if not content.strip():
                chapter_issues.append({
                    "chapter_id": ch.get("id"),
                    "chapter_number": ch.get("chapter_number"),
                    "title": ch.get("title"),
                    "word_count": ch.get("word_count"),
                    "issues": [],
                    "has_issues": False,
                    "has_critical": False,
                    "issues_count": 0,
                })
                continue

            issues = audit_character_consistency(content, context, novel_id)
            has_critical = any(i["severity"] == "critical" for i in issues)
            chapter_issues.append({
                "chapter_id": ch.get("id"),
                "chapter_number": ch.get("chapter_number"),
                "title": ch.get("title"),
                "word_count": ch.get("word_count"),
                "issues": issues,
                "has_issues": len(issues) > 0,
                "has_critical": has_critical,
                "issues_count": len(issues),
            })
            total_issues += len(issues)

        return {
            "success": True,
            "data": {
                "novel_id": novel_id,
                "novel_title": novel.get("title"),
                "total_chapters": len(chapters),
                "chapters_with_issues": sum(1 for c in chapter_issues if c["has_issues"]),
                "chapters_with_critical": sum(1 for c in chapter_issues if c["has_critical"]),
                "total_issues": total_issues,
                "chapters": chapter_issues,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取人物一致性问题失败: {e}")
        raise HTTPException(status_code=500, detail="获取人物一致性问题失败")


@router.post("/character-issues/{novel_id}/revision-draft")
async def generate_character_issue_revision_draft(novel_id: str, req: CharacterIssueRevisionRequest):
    """M119：生成人物一致性问题的修订草稿（不自动覆盖正文）"""
    if not req.confirm_llm:
        raise HTTPException(status_code=400, detail="修订草稿生成需要 confirm_llm=true")

    try:
        novel = fetch_one("SELECT id, title, genre FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail="小说不存在")

        chapter = await async_fetch_one(
            """SELECT id, chapter_number, title, content, word_count
               FROM chapters
               WHERE novel_id = ? AND chapter_number = ?""",
            (novel_id, req.chapter_number),
        )
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")

        content = chapter.get("content") or ""
        if not content.strip():
            raise HTTPException(status_code=400, detail="章节内容为空")

        character_context_parts = []
        characters = await async_fetch_all(
            "SELECT name, personality, power_level, relationships, status FROM characters WHERE novel_id = ?",
            (novel_id,),
        )
        for c in characters:
            parts = [f"角色：{c.get('name', '')}"]
            if c.get("personality"):
                parts.append(f"性格：{c.get('personality')}")
            if c.get("power_level"):
                parts.append(f"实力：{c.get('power_level')}")
            if c.get("relationships"):
                parts.append(f"关系：{c.get('relationships')}")
            if c.get("status") and c.get("status") != "存活":
                parts.append(f"状态：{c.get('status')}")
            character_context_parts.append("；".join(parts))

        character_context = "\n".join(character_context_parts)

        issue_context = f"问题类型：{req.issue_type}\n问题描述：{req.issue_description}"

        prompt = f"""修正以下网文章节中的人物一致性问题。

人物设定：
{character_context}

需要修正的问题：
{issue_context}

规则：
- 保持章节事件、连续性、角色意图和结尾不变
- 仅修正与人物设定不符的部分
- 不要添加分析、标题、markdown标记或解释
- 只返回修正后的完整章节正文

小说：{novel.get('title') or ''}
类型：{novel.get('genre') or ''}
第{chapter.get('chapter_number')}章：{chapter.get('title') or ''}

当前章节：
{content}
"""

        llm = LLMClient()

        draft_content = await llm.async_generate_text(
            prompt=prompt,
            system_prompt=(
                "你是一位专业的网文编辑，擅长修正人物一致性错误。"
                "只返回修正后的完整章节正文，不要添加任何分析或标记。"
            ),
            max_tokens=8000,
            temperature=0.55,
        )
        draft_content = (draft_content or "").strip()
        if not draft_content:
            raise HTTPException(status_code=500, detail="修订草稿生成为空")

        return {
            "success": True,
            "data": {
                "novel_id": novel_id,
                "chapter_id": chapter.get("id") or "",
                "chapter_number": int(chapter.get("chapter_number") or req.chapter_number),
                "title": chapter.get("title") or "",
                "issue_type": req.issue_type,
                "issue_description": req.issue_description,
                "draft_only": True,
                "saved": False,
                "original_word_count": int(chapter.get("word_count") or len(content)),
                "draft_word_count": len(draft_content),
                "draft_content": draft_content,
                "safeguards": {
                    "does_not_overwrite_chapter": True,
                    "requires_manual_apply": True,
                },
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成人物一致性修订草稿失败: {e}")
        raise HTTPException(status_code=500, detail=f"生成修订草稿失败: {str(e)}")


@router.post("/character-issues/{novel_id}/revision-apply")
async def apply_character_issue_revision(novel_id: str, req: CharacterIssueApplyRequest):
    """M119：人工确认后应用人物一致性修订，保留回滚快照"""
    if not req.confirm_apply:
        raise HTTPException(status_code=400, detail="应用修订需要 confirm_apply=true")

    draft_content = (req.draft_content or "").strip()
    if not draft_content:
        raise HTTPException(status_code=400, detail="draft_content 为空")

    try:
        novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail="小说不存在")

        chapter = await async_fetch_one(
            """SELECT id, chapter_number, title, content, word_count
               FROM chapters
               WHERE novel_id = ? AND chapter_number = ?""",
            (novel_id, req.chapter_number),
        )
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")

        before_content = chapter.get("content") or ""
        if not before_content.strip():
            raise HTTPException(status_code=400, detail="章节内容为空")

        from web.api.services.chapter_self_check_plan import _save_revision_snapshot_and_apply, _utc_now
        from datetime import datetime, timezone

        revision_id = f"rev_char_{uuid4().hex}"
        applied_at = _utc_now()
        word_count_before = int(chapter.get("word_count") or len(before_content))
        word_count_after = len(draft_content)

        _save_revision_snapshot_and_apply(
            revision_id=revision_id,
            novel_id=novel_id,
            chapter=chapter,
            before_content=before_content,
            after_content=draft_content,
            before_word_count=word_count_before,
            after_word_count=word_count_after,
            before_summary={"source": "character_consistency_revision"},
            applied_at=applied_at,
        )

        return {
            "success": True,
            "data": {
                "revision_id": revision_id,
                "novel_id": novel_id,
                "chapter_id": chapter.get("id") or "",
                "chapter_number": int(chapter.get("chapter_number") or req.chapter_number),
                "title": chapter.get("title") or "",
                "saved": True,
                "draft_applied": True,
                "snapshot_created": True,
                "rollback_available": True,
                "word_count_before": word_count_before,
                "word_count_after": word_count_after,
                "applied_at": applied_at,
                "safeguards": {
                    "before_content_snapshot_saved": True,
                    "rollback_requires_confirmation": True,
                },
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"应用人物一致性修订失败: {e}")
        raise HTTPException(status_code=500, detail=f"应用修订失败: {str(e)}")
