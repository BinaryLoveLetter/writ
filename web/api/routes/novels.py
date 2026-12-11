"""
小说管理API路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, Literal
from uuid import uuid4
import json
import logging
import sqlite3

from web.database import execute_query, fetch_one, fetch_all, transaction, async_execute_query, async_fetch_one, async_fetch_all
from web.api.services.reference_policy import (
    ReferenceMode,
    normalize_reference_ids,
    resolve_reference_mode,
)

logger = logging.getLogger(__name__)
router = APIRouter()

DEFAULT_TARGET_CHAPTERS = 50
DEFAULT_CHAPTER_LENGTH = 3000
WORD_HEALTH_EXCELLENT_THRESHOLD = 0.9
WORD_HEALTH_GOOD_THRESHOLD = 0.7
CHAR_ACTIVE_THRESHOLD = 0.3
FORESHADOW_DANGER_THRESHOLD = 3
QUALITY_TREND_WINDOW = 3
QUALITY_TREND_DELTA = 5
HOOK_TAIL_LENGTH = 500
OVERALL_HEALTH_BASE = 80
OVERALL_HEALTH_PENALTIES = {
    "word_insufficient": 15,
    "foreshadow_danger": 10,
    "foreshadow_warning": 5,
    "low_hook_rate": 10,
    "low_conflict_rate": 5,
    "few_active_chars": 5,
}
HOOK_RATE_THRESHOLD = 50
CONFLICT_RATE_THRESHOLD = 40
MIN_ACTIVE_CHARS = 2


class _NovelReferenceSettings(BaseModel):
    reference_mode: Optional[ReferenceMode] = None
    reference_ids: Optional[list[str] | str] = None

    @field_validator("reference_ids")
    @classmethod
    def normalize_reference_selection(cls, value: list[str] | str | None) -> str | None:
        if value is None:
            return None
        if isinstance(value, list) and any("," in item for item in value):
            raise ValueError("列表中的单个参考作品 ID 不能包含逗号")
        values = value.split(",") if isinstance(value, str) else value
        if len({item.strip() for item in values if item.strip()}) > 3:
            raise ValueError("最多选择 3 本参考作品")
        return ",".join(normalize_reference_ids(value))


class WorkflowStepUpdate(BaseModel):
    status: Literal["pending", "active", "complete", "skipped", "blocked"]
    metadata: Optional[Dict[str, Any]] = None


class NovelCreate(_NovelReferenceSettings):
    """创建小说请求"""
    title: str
    author: Optional[str] = ""
    genre: Optional[str] = "urban"
    description: Optional[str] = ""
    target_chapters: Optional[int] = 50
    chapter_length: Optional[int] = 3000
    writing_style: Optional[str] = ""
    world_setting: Optional[str] = ""
    plot_structure: Optional[str] = ""
    thrill_density: Optional[str] = ""
    quality_threshold: Optional[str] = ""
    custom_rules: Optional[str] = ""
    ending_style: Optional[str] = ""


class NovelUpdate(_NovelReferenceSettings):
    """更新小说请求"""
    title: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    status: Optional[str] = None
    description: Optional[str] = None
    target_chapters: Optional[int] = None
    chapter_length: Optional[int] = None
    writing_style: Optional[str] = None
    world_setting: Optional[str] = None
    plot_structure: Optional[str] = None
    thrill_density: Optional[str] = None
    quality_threshold: Optional[str] = None
    custom_rules: Optional[str] = None
    ending_style: Optional[str] = None


class PublishReadinessOptions(BaseModel):
    min_progress_pct: float = 100.0
    min_overall_health: float = 70.0
    min_chapter_word_ratio: float = 0.7
    max_avg_slop_score: float = 8.0
    max_chapter_slop_score: float = 15.0
    require_self_checks: bool = False


class PublishCalibrationCreate(BaseModel):
    manual_verdict: str
    issue_tags: list[str] = Field(default_factory=list)
    notes: Optional[str] = ""
    reviewer: Optional[str] = ""


class LongformRepairExecutionRequest(BaseModel):
    target_chapters: Optional[int] = None
    chapter_length: Optional[int] = None
    long_serial_mode: bool = True
    limit: int = Field(default=20, ge=1, le=50)
    revision_limit: int = Field(default=3, ge=1, le=5)
    run_local_gates: bool = True
    execute_self_checks: bool = False
    start_revision_batch: bool = False
    confirm_llm: bool = False
    max_llm_calls: int = Field(default=6, ge=1, le=10)
    auto_apply: bool = True
    rerun_self_check: bool = True
    retry_batch_id: Optional[str] = None
    confirm_retry_batch: bool = False


class LongformRunCreateRequest(BaseModel):
    target_chapters: Optional[int] = None
    chapter_length: Optional[int] = None
    long_serial_mode: bool = True
    smoke_chapters: int = Field(default=3, ge=1, le=30)
    stable_batch_chapters: int = Field(default=30, ge=1, le=30)
    confirm_start_generation: bool = False
    confirm_llm_repairs: bool = False
    auto_start_batch: bool = False
    max_llm_calls: int = Field(default=10, ge=1, le=100)
    advance_after_create: bool = False


class LongformRunAdvanceRequest(BaseModel):
    confirm_start_generation: bool = False
    confirm_llm_repairs: bool = False
    auto_start_batch: bool = False
    max_llm_calls: Optional[int] = Field(default=None, ge=1, le=100)


PUBLISH_EXPORT_FORMATS = {"txt", "markdown", "json"}


@router.get("/")
async def list_novels():
    """获取小说列表"""
    novels = await async_fetch_all(
        """SELECT id, title, author, genre, description, created_at,
                  reference_ids, reference_mode
           FROM novels ORDER BY created_at DESC"""
    )
    for novel in novels:
        novel["reference_mode"] = resolve_reference_mode(
            novel.get("reference_mode"), novel.get("reference_ids")
        )
    return {"success": True, "data": novels}


@router.get("/stats/summary")
def get_novels_stats() -> Dict[str, Any]:
    """获取所有小说的聚合统计（单次JOIN查询，避免N+1）"""
    stats = fetch_all("""
        SELECT n.id, n.title, n.genre, n.created_at,
               COUNT(DISTINCT c.id) as chapter_count,
               COALESCE(SUM(c.word_count), 0) as total_words,
               COUNT(DISTINCT ch.id) as character_count
        FROM novels n
        LEFT JOIN chapters c ON c.novel_id = n.id
        LEFT JOIN characters ch ON ch.novel_id = n.id
        GROUP BY n.id
        ORDER BY n.created_at DESC
    """)
    return {"success": True, "data": stats}


@router.get("/cost-report")
def cost_report() -> Dict[str, Any]:
    from llm_client import get_router
    router = get_router()
    report = router.get_cost_report()
    return {"success": True, "data": report}


@router.get("/diagnostics/long-chain-regression")
def get_long_chain_regression_diagnostics() -> Dict[str, Any]:
    """运行本地长链路固定样本回归，不调用 LLM，不返回样本文本。"""
    from web.api.services.long_chain_regression import run_long_chain_regression_suite

    return {"success": True, "data": run_long_chain_regression_suite()}


@router.post("/longform-runs/sweep")
def sweep_all_longform_runs(limit: int = 20) -> Dict[str, Any]:
    """手动巡检未结束的长跑 run；不创建批次，不调用 LLM。"""
    from web.api.services.longform_run_orchestrator import sweep_longform_runs

    return {"success": True, "data": sweep_longform_runs(limit=limit)}


@router.get("/{novel_id}/llm-control-report")
def get_novel_llm_control_report(novel_id: str) -> Dict[str, Any]:
    """Return safe LLM routing and budget guidance for one novel without exposing secrets."""
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")

    chapters = fetch_all(
        "SELECT word_count FROM chapters WHERE novel_id = ?",
        (novel_id,),
    )

    from config import config as app_config
    from llm_client import get_router

    router = get_router()
    cost = router.get_cost_report()

    target_chapters = int(novel.get("target_chapters") or DEFAULT_TARGET_CHAPTERS)
    chapter_length = int(novel.get("chapter_length") or DEFAULT_CHAPTER_LENGTH)
    written_chapters = len(chapters)
    written_words = sum(int(ch.get("word_count") or 0) for ch in chapters)
    remaining_chapters = max(target_chapters - written_chapters, 0)
    estimated_remaining_words = remaining_chapters * chapter_length
    estimated_prompt_tokens = int(estimated_remaining_words * 1.4)
    estimated_completion_tokens = int(estimated_remaining_words * 1.2)
    estimated_total_tokens = estimated_prompt_tokens + estimated_completion_tokens
    estimated_writing_calls = remaining_chapters
    estimated_monitoring_calls = remaining_chapters * 2
    estimated_total_calls = estimated_writing_calls + estimated_monitoring_calls
    if remaining_chapters <= 3:
        recommended_profile = "small"
    elif remaining_chapters <= 12:
        recommended_profile = "medium"
    else:
        recommended_profile = "long"

    warnings = []
    if not app_config.llm_api_key:
        warnings.append("写作模型凭据尚未配置。")
    if remaining_chapters > 50 and not cost.get("is_dual_model"):
        warnings.append("Long generation is using a single model path; consider a cheaper monitoring model.")
    if estimated_total_tokens > 1_000_000:
        warnings.append("Estimated remaining token budget is high; run a short live drill before full generation.")
    if remaining_chapters > 30:
        warnings.append("Remaining chapters exceed the default live-drill guardrail; use explicit confirmation before long runs.")

    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "llm_calls": False,
            "secret_values_exposed": False,
            "routing": {
                "provider": app_config.llm_provider,
                "writing_model": cost.get("writing_model") or app_config.llm_model,
                "monitoring_model": cost.get("monitoring_model") or app_config.monitoring_llm_model or app_config.llm_model,
                "is_dual_model": bool(cost.get("is_dual_model")),
                "api_key_configured": bool(app_config.llm_api_key),
                "monitoring_key_configured": bool(app_config.monitoring_llm_api_key),
                "base_url_configured": bool(app_config.llm_base_url),
            },
            "usage": {
                "writing_calls": cost.get("writing_calls", 0),
                "monitoring_calls": cost.get("monitoring_calls", 0),
                "total_calls": cost.get("total_calls", 0),
                "monitoring_ratio": cost.get("monitoring_ratio", 0),
            },
            "budget": {
                "target_chapters": target_chapters,
                "written_chapters": written_chapters,
                "remaining_chapters": remaining_chapters,
                "chapter_length": chapter_length,
                "written_words": written_words,
                "estimated_remaining_words": estimated_remaining_words,
                "estimated_prompt_tokens": estimated_prompt_tokens,
                "estimated_completion_tokens": estimated_completion_tokens,
                "estimated_total_tokens": estimated_total_tokens,
                "estimated_writing_calls": estimated_writing_calls,
                "estimated_monitoring_calls": estimated_monitoring_calls,
                "estimated_total_calls": estimated_total_calls,
                "recommended_drill_profile": recommended_profile,
            },
            "drill": {
                "recommended_profile": recommended_profile,
                "profiles": {
                    "small": {"chapters": 2, "chapter_length": 1000, "breakpoint_count": 1},
                    "medium": {"chapters": 8, "chapter_length": 1200, "breakpoint_count": 2},
                    "long": {"chapters": 30, "chapter_length": 2000, "breakpoint_count": 3},
                },
                "guards": {
                    "max_chapters_without_allow_large": 30,
                    "max_estimated_tokens_without_allow_large": 200000,
                    "max_failures_default": 1,
                    "report_content_included": False,
                },
            },
            "warnings": warnings,
        },
    }


@router.get("/{novel_id}/generation-readiness")
def get_generation_readiness(
    novel_id: str,
    target_chapters: Optional[int] = None,
    chapter_length: Optional[int] = None,
    long_serial_mode: bool = False,
) -> Dict[str, Any]:
    """获取生成前一键预检的本地准备状态，不调用 LLM。"""
    from web.api.services.generation_readiness import build_generation_readiness

    try:
        readiness = build_generation_readiness(
            novel_id,
            target_chapters=target_chapters,
            chapter_length=chapter_length,
            long_serial_mode=long_serial_mode,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": readiness}


@router.get("/{novel_id}/longform-repair-plan")
def get_longform_repair_plan(
    novel_id: str,
    target_chapters: Optional[int] = None,
    chapter_length: Optional[int] = None,
    long_serial_mode: bool = False,
    limit: int = 20,
) -> Dict[str, Any]:
    """获取千万字长篇修复计划，不调用 LLM，不返回正文证据。"""
    from web.api.services.longform_repair_plan import build_longform_repair_plan

    try:
        plan = build_longform_repair_plan(
            novel_id,
            target_chapters=target_chapters,
            chapter_length=chapter_length,
            long_serial_mode=long_serial_mode,
            limit=limit,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": plan}


@router.get("/{novel_id}/longform-repair-execution-queue")
def get_longform_repair_execution_queue(
    novel_id: str,
    target_chapters: Optional[int] = None,
    chapter_length: Optional[int] = None,
    long_serial_mode: bool = False,
    limit: int = 20,
    revision_limit: int = 3,
    retry_batch_id: Optional[str] = None,
) -> Dict[str, Any]:
    """获取千万字修复执行队列预览，不调用 LLM，不返回正文证据。"""
    from web.api.services.longform_repair_executor import build_longform_repair_execution_queue

    try:
        queue = build_longform_repair_execution_queue(
            novel_id,
            target_chapters=target_chapters,
            chapter_length=chapter_length,
            long_serial_mode=long_serial_mode,
            limit=limit,
            revision_limit=revision_limit,
            retry_batch_id=retry_batch_id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": queue}


@router.post("/{novel_id}/longform-repair-execution")
async def execute_longform_repair_execution(
    novel_id: str,
    request: LongformRepairExecutionRequest,
) -> Dict[str, Any]:
    """执行受控的千万字修复步骤；LLM 和失败批次重试必须显式确认。"""
    from web.api.services.generation_batch_executor import get_batch_executor
    from web.api.services.longform_repair_executor import execute_longform_repair_queue
    from web.api.services.revision_batch_worker import revision_batch_worker

    async def _retry_failed_generation_batch(batch_id: str) -> dict[str, Any]:
        return await get_batch_executor().retry_failed(batch_id)

    try:
        result = await execute_longform_repair_queue(
            novel_id,
            target_chapters=request.target_chapters,
            chapter_length=request.chapter_length,
            long_serial_mode=request.long_serial_mode,
            limit=request.limit,
            revision_limit=request.revision_limit,
            run_local_gates=request.run_local_gates,
            execute_self_checks=request.execute_self_checks,
            start_revision_batch=request.start_revision_batch,
            confirm_llm=request.confirm_llm,
            max_llm_calls=request.max_llm_calls,
            auto_apply=request.auto_apply,
            rerun_self_check=request.rerun_self_check,
            retry_batch_id=request.retry_batch_id,
            confirm_retry_batch=request.confirm_retry_batch,
            schedule_revision_batch=revision_batch_worker.schedule,
            retry_failed_batch_runner=_retry_failed_generation_batch,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.post("/{novel_id}/longform-runs")
async def create_novel_longform_run(
    novel_id: str,
    request: LongformRunCreateRequest,
) -> Dict[str, Any]:
    """创建千万字长跑总控 run；默认不启动 LLM 生成。"""
    from web.api.services.generation_batch_executor import get_batch_executor
    from web.api.services.longform_run_orchestrator import (
        advance_longform_run,
        create_longform_run,
    )

    try:
        run = create_longform_run(
            novel_id,
            target_chapters=request.target_chapters,
            chapter_length=request.chapter_length,
            long_serial_mode=request.long_serial_mode,
            smoke_chapters=request.smoke_chapters,
            stable_batch_chapters=request.stable_batch_chapters,
            confirm_start_generation=request.confirm_start_generation,
            confirm_llm_repairs=request.confirm_llm_repairs,
            auto_start_batch=request.auto_start_batch,
            max_llm_calls=request.max_llm_calls,
        )
        if not request.advance_after_create:
            return {"success": True, "data": run}
        result = await advance_longform_run(
            run["run_id"],
            confirm_start_generation=request.confirm_start_generation,
            confirm_llm_repairs=request.confirm_llm_repairs,
            auto_start_batch=request.auto_start_batch,
            max_llm_calls=request.max_llm_calls,
            start_batch_runner=get_batch_executor().start_batch,
        )
        return {"success": True, "data": result}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{novel_id}/longform-runs")
def list_novel_longform_runs(
    novel_id: str,
    limit: int = 20,
) -> Dict[str, Any]:
    """列出小说的长跑总控 run，不返回正文。"""
    from web.api.services.longform_run_orchestrator import list_longform_runs

    try:
        runs = list_longform_runs(novel_id, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "llm_calls": False,
            "content_included": False,
            "runs": runs,
        },
    }


@router.get("/{novel_id}/longform-runs/{run_id}")
def get_novel_longform_run(
    novel_id: str,
    run_id: str,
) -> Dict[str, Any]:
    """获取长跑总控 run 状态，不返回正文。"""
    from web.api.services.longform_run_orchestrator import build_longform_run_status

    try:
        status = build_longform_run_status(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="长跑 run 不存在") from exc
    if status.get("run", {}).get("novel_id") != novel_id:
        raise HTTPException(status_code=404, detail="长跑 run 不属于该小说")
    return {"success": True, "data": status}


@router.post("/{novel_id}/longform-runs/{run_id}/reconcile")
def reconcile_novel_longform_run(
    novel_id: str,
    run_id: str,
) -> Dict[str, Any]:
    """安全巡检单个长跑 run；不创建批次，不调用 LLM。"""
    from web.api.services.longform_run_orchestrator import (
        get_longform_run,
        reconcile_longform_run,
    )

    run = get_longform_run(run_id)
    if not run or run.get("novel_id") != novel_id:
        raise HTTPException(status_code=404, detail="长跑 run 不存在")
    try:
        result = reconcile_longform_run(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="长跑 run 不存在") from exc
    return {"success": True, "data": result}


@router.post("/{novel_id}/longform-runs/{run_id}/advance")
async def advance_novel_longform_run(
    novel_id: str,
    run_id: str,
    request: LongformRunAdvanceRequest,
) -> Dict[str, Any]:
    """推进长跑总控 run；生成批次启动必须显式确认。"""
    from web.api.services.generation_batch_executor import get_batch_executor
    from web.api.services.longform_run_orchestrator import (
        advance_longform_run,
        get_longform_run,
    )

    run = get_longform_run(run_id)
    if not run or run.get("novel_id") != novel_id:
        raise HTTPException(status_code=404, detail="长跑 run 不存在")
    try:
        result = await advance_longform_run(
            run_id,
            confirm_start_generation=request.confirm_start_generation,
            confirm_llm_repairs=request.confirm_llm_repairs,
            auto_start_batch=request.auto_start_batch,
            max_llm_calls=request.max_llm_calls,
            start_batch_runner=get_batch_executor().start_batch,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="长跑 run 不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "data": result}


@router.get("/{novel_id}/narrative-diagnostics")
def get_novel_narrative_diagnostics(novel_id: str, recent_limit: int = 5) -> Dict[str, Any]:
    """Return metadata-only Narrative OS diagnostics for one novel."""
    from web.api.services.narrative.diagnostics import build_narrative_diagnostics

    diagnostics = build_narrative_diagnostics(novel_id, recent_limit=recent_limit)
    if not diagnostics.get("exists"):
        raise HTTPException(status_code=404, detail="Novel not found")
    return {"success": True, "data": diagnostics}


@router.get("/{novel_id}/narrative-context-preview")
def get_novel_narrative_context_preview(
    novel_id: str,
    chapter_number: Optional[int] = None,
    evidence_limit: int = 8,
) -> Dict[str, Any]:
    """Return a read-only Narrative OS context-pack preview."""
    from web.api.services.narrative.context_pack import build_narrative_context_preview

    try:
        preview = build_narrative_context_preview(
            novel_id,
            chapter_number=chapter_number,
            evidence_limit=evidence_limit,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": preview.model_dump()}


@router.get("/{novel_id}/narrative-context-shadow")
async def get_novel_narrative_context_shadow(
    novel_id: str,
    chapter_number: Optional[int] = None,
    evidence_limit: int = 8,
) -> Dict[str, Any]:
    """Return metadata-only legacy-vs-Narrative context comparison."""
    from web.api.services.narrative.shadow_compare import build_context_shadow_report

    try:
        report = await build_context_shadow_report(
            novel_id,
            chapter_number=chapter_number,
            evidence_limit=evidence_limit,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": report.model_dump()}


@router.get("/{novel_id}/narrative-context-shadow/audits")
def list_novel_narrative_context_shadow_audits(
    novel_id: str,
    limit: int = 20,
) -> Dict[str, Any]:
    """Return persisted metadata-only Narrative OS shadow audit history."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="Novel not found")

    from web.api.services.narrative.shadow_audit_store import list_shadow_audits

    audits = list_shadow_audits(novel_id, limit=limit)
    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "content_included": False,
            "audits": [audit.model_dump() for audit in audits],
        },
    }


@router.get("/{novel_id}/narrative-context-shadow/drill")
async def run_novel_narrative_context_shadow_drill(
    novel_id: str,
    start_chapter: Optional[int] = None,
    end_chapter: Optional[int] = None,
    evidence_limit: int = 8,
) -> Dict[str, Any]:
    """Run a bounded metadata-only shadow audit drill across chapters."""
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    try:
        drill = await run_context_shadow_drill(
            novel_id,
            start_chapter=start_chapter,
            end_chapter=end_chapter,
            evidence_limit=evidence_limit,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": drill.model_dump()}


@router.get("/{novel_id}/narrative-context-shadow/trend")
def get_novel_narrative_context_shadow_trend(
    novel_id: str,
    limit: int = 50,
) -> Dict[str, Any]:
    """Return metadata-only trends from persisted shadow audit history."""
    from web.api.services.narrative.shadow_audit_store import build_shadow_audit_trend

    try:
        trend = build_shadow_audit_trend(novel_id, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": trend.model_dump()}


@router.get("/{novel_id}/narrative-context-pack-readiness")
def get_novel_narrative_context_pack_readiness(
    novel_id: str,
    limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> Dict[str, Any]:
    """Return go/no-go metadata for context-pack shadow prompt experiments."""
    from web.api.services.narrative.shadow_audit_store import evaluate_context_pack_readiness

    try:
        readiness = evaluate_context_pack_readiness(
            novel_id,
            limit=limit,
            min_audits=min_audits,
            min_chapters=min_chapters,
            min_avg_coverage=min_avg_coverage,
            min_min_coverage=min_min_coverage,
            max_total_warnings=max_total_warnings,
            max_token_ratio=max_token_ratio,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": readiness.model_dump()}


@router.get("/{novel_id}/narrative-prompt-assembly-preview")
def get_novel_narrative_prompt_assembly_preview(
    novel_id: str,
    chapter_number: Optional[int] = None,
    evidence_limit: int = 8,
    readiness_limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> Dict[str, Any]:
    """Return metadata-only prompt assembly preview for Narrative OS context packs."""
    from web.api.services.narrative.prompt_preview import build_prompt_assembly_preview

    try:
        preview = build_prompt_assembly_preview(
            novel_id,
            chapter_number=chapter_number,
            evidence_limit=evidence_limit,
            readiness_limit=readiness_limit,
            min_audits=min_audits,
            min_chapters=min_chapters,
            min_avg_coverage=min_avg_coverage,
            min_min_coverage=min_min_coverage,
            max_total_warnings=max_total_warnings,
            max_token_ratio=max_token_ratio,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": preview.model_dump()}


@router.get("/{novel_id}/narrative-go-no-go")
def get_novel_narrative_go_no_go(
    novel_id: str,
    limit: int = 50,
) -> Dict[str, Any]:
    """Return a metadata-only Narrative OS go/no-go snapshot without persisting it."""
    from web.api.services.narrative.go_no_go import build_go_no_go_snapshot

    try:
        snapshot = build_go_no_go_snapshot(novel_id, persist=False, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": snapshot.model_dump()}


@router.post("/{novel_id}/narrative-go-no-go")
def save_novel_narrative_go_no_go(
    novel_id: str,
    limit: int = 50,
) -> Dict[str, Any]:
    """Persist a metadata-only Narrative OS go/no-go snapshot for release review."""
    from web.api.services.narrative.go_no_go import build_go_no_go_snapshot

    try:
        snapshot = build_go_no_go_snapshot(novel_id, persist=True, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": snapshot.model_dump()}


@router.get("/{novel_id}/narrative-go-no-go/snapshots")
def list_novel_narrative_go_no_go_snapshots(
    novel_id: str,
    limit: int = 20,
) -> Dict[str, Any]:
    """List persisted metadata-only Narrative OS go/no-go snapshots."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="Novel not found")

    from web.api.services.narrative.go_no_go import list_go_no_go_snapshots

    snapshots = list_go_no_go_snapshots(novel_id, limit=limit)
    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "content_included": False,
            "snapshots": [snapshot.model_dump() for snapshot in snapshots],
        },
    }


@router.get("/{novel_id}/narrative-go-no-go/export")
def export_novel_narrative_go_no_go(
    novel_id: str,
    format: str = "json",
) -> Dict[str, Any]:
    """Export the latest persisted metadata-only Narrative OS go/no-go snapshot."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="Novel not found")

    from web.api.services.narrative.go_no_go import (
        export_go_no_go_snapshot,
        get_latest_go_no_go_snapshot,
    )

    snapshot = get_latest_go_no_go_snapshot(novel_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="No go/no-go snapshot found")
    try:
        export = export_go_no_go_snapshot(snapshot, format=format)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Unsupported export format") from exc
    return {"success": True, "data": export}


@router.get("/{novel_id}/narrative-shadow-prompt-audit")
def get_novel_narrative_shadow_prompt_audit(novel_id: str) -> Dict[str, Any]:
    """Return the latest persisted metadata-only shadow prompt audit."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="Novel not found")

    from web.api.services.narrative.shadow_prompt_audit import get_latest_shadow_prompt_audit

    audit = get_latest_shadow_prompt_audit(novel_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="No shadow prompt audit found")
    return {"success": True, "data": audit.model_dump()}


@router.post("/{novel_id}/narrative-shadow-prompt-audit")
async def run_novel_narrative_shadow_prompt_audit(
    novel_id: str,
    chapter_number: Optional[int] = None,
    evidence_limit: int = 8,
    readiness_limit: int = 50,
    min_audits: int = 3,
    min_chapters: int = 3,
    min_avg_coverage: float = 0.5,
    min_min_coverage: float = 0.25,
    max_total_warnings: int = 5,
    max_token_ratio: float = 1.25,
) -> Dict[str, Any]:
    """Run and persist a metadata-only shadow prompt audit."""
    from web.api.services.narrative.shadow_prompt_audit import build_shadow_prompt_audit

    try:
        audit = await build_shadow_prompt_audit(
            novel_id,
            chapter_number=chapter_number,
            evidence_limit=evidence_limit,
            readiness_limit=readiness_limit,
            min_audits=min_audits,
            min_chapters=min_chapters,
            min_avg_coverage=min_avg_coverage,
            min_min_coverage=min_min_coverage,
            max_total_warnings=max_total_warnings,
            max_token_ratio=max_token_ratio,
            persist=True,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": audit.model_dump()}


@router.get("/{novel_id}/narrative-shadow-prompt-audit/trend")
def get_novel_narrative_shadow_prompt_audit_trend(
    novel_id: str,
    limit: int = 50,
) -> Dict[str, Any]:
    """Return metadata-only trends from persisted shadow prompt audits."""
    from web.api.services.narrative.shadow_prompt_audit import build_shadow_prompt_audit_trend

    try:
        trend = build_shadow_prompt_audit_trend(novel_id, limit=limit)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Novel not found") from exc
    return {"success": True, "data": trend.model_dump()}


@router.get("/{novel_id}/narrative-shadow-prompt-audit/export")
def export_novel_narrative_shadow_prompt_audit(
    novel_id: str,
    format: str = "json",
) -> Dict[str, Any]:
    """Export the latest persisted metadata-only shadow prompt audit."""
    novel = fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="Novel not found")

    from web.api.services.narrative.shadow_prompt_audit import (
        export_shadow_prompt_audit,
        get_latest_shadow_prompt_audit,
    )

    audit = get_latest_shadow_prompt_audit(novel_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="No shadow prompt audit found")
    try:
        export = export_shadow_prompt_audit(audit, format=format)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Unsupported export format") from exc
    return {"success": True, "data": export}


@router.get("/{novel_id}/next-actions")
def get_novel_next_actions(novel_id: str) -> Dict[str, Any]:
    """Return deterministic next best actions for the Web writing workflow."""
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")

    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    readiness = evaluate_novel_publish_readiness(novel_id)
    chapters = fetch_all(
        "SELECT id, chapter_number, word_count FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    target_chapters = int(novel.get("target_chapters") or DEFAULT_TARGET_CHAPTERS)
    chapter_length = int(novel.get("chapter_length") or DEFAULT_CHAPTER_LENGTH)
    written_chapters = len(chapters)
    actions: list[Dict[str, Any]] = []

    blockers = int(readiness.get("summary", {}).get("blockers") or 0)
    warnings = int(readiness.get("summary", {}).get("warnings") or 0)
    if blockers:
        actions.append({
            "type": "publish_blockers",
            "priority": "high",
            "label": "修复发布阻断项",
            "description": f"发布检查仍有 {blockers} 个阻断项，先处理后再导出。",
            "target": f"/api/novels/{novel_id}/publish-readiness",
            "llm_calls": False,
        })
    elif warnings:
        actions.append({
            "type": "publish_warnings",
            "priority": "medium",
            "label": "复核发布警告",
            "description": f"发布检查通过前还有 {warnings} 个警告，建议人工抽样确认。",
            "target": f"/api/novels/{novel_id}/publish-readiness",
            "llm_calls": False,
        })
    else:
        actions.append({
            "type": "publish_export",
            "priority": "medium",
            "label": "导出成稿",
            "description": "离线发布检查没有阻断项，可进入发布导出。",
            "target": f"/api/novels/{novel_id}/publish-export?format=txt",
            "llm_calls": False,
        })

    if written_chapters < target_chapters:
        remaining = target_chapters - written_chapters
        actions.append({
            "type": "continue_generation",
            "priority": "high" if written_chapters == 0 else "medium",
            "label": "继续生成章节",
            "description": f"目标 {target_chapters} 章，已写 {written_chapters} 章，还剩 {remaining} 章。",
            "target": "/api/generator/start",
            "llm_calls": True,
        })

    short_chapters = [
        chapter for chapter in chapters
        if int(chapter.get("word_count") or 0) < chapter_length * 0.7
    ]
    if short_chapters:
        first_short = short_chapters[0]
        actions.append({
            "type": "chapter_intervention",
            "priority": "medium",
            "label": "扩写短章节",
            "description": f"第 {first_short.get('chapter_number')} 章低于目标字数 70%，建议进入章节干预。",
            "target": f"/api/chapters/interventions/{novel_id}",
            "chapter_number": first_short.get("chapter_number"),
            "llm_calls": False,
        })

    calibration_count = fetch_one(
        "SELECT COUNT(*) AS count FROM publish_calibrations WHERE novel_id = ?",
        (novel_id,),
    )
    if readiness.get("passed") and int(calibration_count.get("count") or 0) == 0:
        actions.append({
            "type": "calibration",
            "priority": "low",
            "label": "记录人工校准",
            "description": "发布前建议保存一次人工复核结论，便于后续阈值校准。",
            "target": f"/api/novels/{novel_id}/publish-calibrations",
            "llm_calls": False,
        })

    from web.api.services.creation_workflow import build_creation_workflow

    workflow = build_creation_workflow(novel_id)
    priority_rank = {"high": 0, "medium": 1, "low": 2}
    actions.sort(key=lambda item: priority_rank.get(item.get("priority", "low"), 9))
    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "llm_calls": False,
            "summary": {
                "written_chapters": written_chapters,
                "target_chapters": target_chapters,
                "readiness_score": readiness.get("score", 0),
                "readiness_passed": bool(readiness.get("passed")),
                "action_count": len(actions),
            },
            "actions": actions,
            "primary_action": workflow.get("primary_action"),
            "workflow_steps": workflow.get("steps", []),
            "workflow_blocked_reason": workflow.get("blocked_reason"),
        },
    }


def _readiness_options_from_query(
    min_progress_pct: float = 100.0,
    min_overall_health: float = 70.0,
    min_chapter_word_ratio: float = 0.7,
    max_avg_slop_score: float = 8.0,
    max_chapter_slop_score: float = 15.0,
    require_self_checks: bool = False,
):
    from web.api.services.publish_readiness import ReadinessOptions

    return ReadinessOptions(
        min_progress_pct=min_progress_pct,
        min_overall_health=min_overall_health,
        min_chapter_word_ratio=min_chapter_word_ratio,
        max_avg_slop_score=max_avg_slop_score,
        max_chapter_slop_score=max_chapter_slop_score,
        require_self_checks=require_self_checks,
    )


@router.get("/publish-readiness/thresholds")
def get_publish_readiness_thresholds(
    min_progress_pct: float = 100.0,
    min_overall_health: float = 70.0,
    min_chapter_word_ratio: float = 0.7,
    max_avg_slop_score: float = 8.0,
    max_chapter_slop_score: float = 15.0,
    require_self_checks: bool = False,
) -> Dict[str, Any]:
    """获取发布就绪门槛说明，不调用 LLM。"""
    from web.api.services.publish_readiness import describe_readiness_thresholds

    options = _readiness_options_from_query(
        min_progress_pct=min_progress_pct,
        min_overall_health=min_overall_health,
        min_chapter_word_ratio=min_chapter_word_ratio,
        max_avg_slop_score=max_avg_slop_score,
        max_chapter_slop_score=max_chapter_slop_score,
        require_self_checks=require_self_checks,
    )
    return {"success": True, "data": describe_readiness_thresholds(options)}


@router.get("/health/{novel_id}")
def get_novel_health(novel_id: str) -> Dict[str, Any]:
    """小说健康度面板 - 全维度诊断"""
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    return _compute_novel_health_data(novel_id, novel)


@router.get("/{novel_id}/publish-readiness")
def get_publish_readiness(
    novel_id: str,
    min_progress_pct: float = 100.0,
    min_overall_health: float = 70.0,
    min_chapter_word_ratio: float = 0.7,
    max_avg_slop_score: float = 8.0,
    max_chapter_slop_score: float = 15.0,
    require_self_checks: bool = False,
) -> Dict[str, Any]:
    """运行离线发布就绪检查，不调用 LLM。"""
    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    options = _readiness_options_from_query(
        min_progress_pct=min_progress_pct,
        min_overall_health=min_overall_health,
        min_chapter_word_ratio=min_chapter_word_ratio,
        max_avg_slop_score=max_avg_slop_score,
        max_chapter_slop_score=max_chapter_slop_score,
        require_self_checks=require_self_checks,
    )
    result = evaluate_novel_publish_readiness(novel_id, options)
    if any(issue.get("code") == "novel.not_found" for issue in result.get("issues", [])):
        raise HTTPException(status_code=404, detail="小说不存在")
    return {"success": True, "data": result}


@router.get("/{novel_id}/publish-export")
def get_publish_ready_export(
    novel_id: str,
    format: str = "txt",
    min_progress_pct: float = 100.0,
    min_overall_health: float = 70.0,
    min_chapter_word_ratio: float = 0.7,
    max_avg_slop_score: float = 8.0,
    max_chapter_slop_score: float = 15.0,
    require_self_checks: bool = False,
) -> Dict[str, Any]:
    """Run publish-readiness first and return export content only if it passes."""
    if format not in PUBLISH_EXPORT_FORMATS:
        raise HTTPException(status_code=400, detail="format 必须是 txt/markdown/json")

    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    options = _readiness_options_from_query(
        min_progress_pct=min_progress_pct,
        min_overall_health=min_overall_health,
        min_chapter_word_ratio=min_chapter_word_ratio,
        max_avg_slop_score=max_avg_slop_score,
        max_chapter_slop_score=max_chapter_slop_score,
        require_self_checks=require_self_checks,
    )
    readiness = evaluate_novel_publish_readiness(novel_id, options)
    if any(issue.get("code") == "novel.not_found" for issue in readiness.get("issues", [])):
        raise HTTPException(status_code=404, detail="小说不存在")

    if not readiness.get("passed"):
        return {
            "success": True,
            "data": {
                "ready": False,
                "readiness": readiness,
                "export": None,
            },
        }

    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    chapters = fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    if not chapters:
        return {
            "success": True,
            "data": {
                "ready": False,
                "readiness": {
                    **readiness,
                    "passed": False,
                    "issues": [
                        *readiness.get("issues", []),
                        {
                            "code": "chapters.none",
                            "severity": "blocker",
                            "message": "No chapters are available for export.",
                            "suggestion": "Generate chapters before exporting.",
                            "chapter_number": None,
                            "evidence": "",
                        },
                    ],
                },
                "export": None,
            },
        }

    return {
        "success": True,
        "data": {
            "ready": True,
            "readiness": readiness,
            "export": _build_publish_export_payload(novel, chapters, format),
        },
    }


def _build_publish_export_payload(novel: Dict[str, Any], chapters: list[Dict[str, Any]], format: str) -> Dict[str, Any]:
    title = novel.get("title") or "未命名小说"
    total_words = sum(int(ch.get("word_count") or len(ch.get("content") or "")) for ch in chapters)
    metadata = {
        "novel_id": novel.get("id"),
        "title": title,
        "author": novel.get("author") or "",
        "genre": novel.get("genre") or "",
        "total_chapters": len(chapters),
        "total_words": total_words,
    }

    if format == "json":
        export_data = {
            "novel": {k: v for k, v in dict(novel).items()},
            "chapters": [
                {
                    "chapter_number": ch.get("chapter_number", 0),
                    "title": ch.get("title", ""),
                    "content": ch.get("content", ""),
                    "word_count": ch.get("word_count", 0),
                }
                for ch in chapters
            ],
            **metadata,
        }
        return {
            "format": "json",
            "filename": f"{title}.json",
            "mime_type": "application/json",
            "content": json.dumps(export_data, ensure_ascii=False, indent=2),
            "metadata": metadata,
        }

    if format == "markdown":
        lines = [f"# {title}\n"]
        if novel.get("author"):
            lines.append(f"作者：{novel['author']}\n")
        lines.append(f"题材：{novel.get('genre', '未设定')}\n")
        lines.append(f"总字数：{total_words}\n\n---\n")
        for ch in chapters:
            lines.append(f"\n## 第{ch['chapter_number']}章 {ch.get('title', '')}\n\n")
            lines.append((ch.get("content") or "") + "\n")
        return {
            "format": "markdown",
            "filename": f"{title}.md",
            "mime_type": "text/markdown",
            "content": "\n".join(lines),
            "metadata": metadata,
        }

    lines = [f"{title}\n{'=' * 40}\n"]
    if novel.get("author"):
        lines.append(f"作者：{novel['author']}\n")
    lines.append(f"题材：{novel.get('genre', '未设定')}\n")
    lines.append(f"总字数：{total_words}\n\n")
    for ch in chapters:
        lines.append(f"\n第{ch['chapter_number']}章 {ch.get('title', '')}\n{'-' * 30}\n\n")
        lines.append((ch.get("content") or "") + "\n")
    return {
        "format": "txt",
        "filename": f"{title}.txt",
        "mime_type": "text/plain",
        "content": "\n".join(lines),
        "metadata": metadata,
    }


@router.get("/{novel_id}/publish-calibrations")
def get_publish_calibrations(novel_id: str) -> Dict[str, Any]:
    """List manual publish-readiness calibration records for a novel."""
    from web.api.services.publish_calibration import list_calibration_records

    if not fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        raise HTTPException(status_code=404, detail="小说不存在")
    return {"success": True, "data": list_calibration_records(novel_id)}


@router.get("/{novel_id}/publish-calibration-report")
def get_publish_calibration_report(novel_id: str) -> Dict[str, Any]:
    """Return metadata-only publish calibration analysis for one novel."""
    from web.api.services.publish_calibration import build_calibration_report

    if not fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,)):
        raise HTTPException(status_code=404, detail="小说不存在")
    return {"success": True, "data": build_calibration_report(novel_id)}


@router.get("/{novel_id}/publish-manual-review-plan")
def get_publish_manual_review_plan(novel_id: str) -> Dict[str, Any]:
    """Return a metadata-only manual sampling plan for publish calibration."""
    from web.api.services.publish_calibration import build_manual_review_plan
    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    readiness = evaluate_novel_publish_readiness(novel_id)
    if any(issue.get("code") == "novel.not_found" for issue in readiness.get("issues", [])):
        raise HTTPException(status_code=404, detail="小说不存在")
    try:
        plan = build_manual_review_plan(novel_id, readiness)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": plan}


@router.post("/{novel_id}/publish-calibrations")
def create_publish_calibration(novel_id: str, payload: PublishCalibrationCreate) -> Dict[str, Any]:
    """Save a manual calibration verdict without storing manuscript content."""
    from web.api.services.publish_calibration import create_calibration_record
    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    readiness = evaluate_novel_publish_readiness(novel_id)
    if any(issue.get("code") == "novel.not_found" for issue in readiness.get("issues", [])):
        raise HTTPException(status_code=404, detail="小说不存在")

    try:
        record = create_calibration_record(
            novel_id,
            manual_verdict=payload.manual_verdict,
            issue_tags=payload.issue_tags,
            notes=payload.notes or "",
            reviewer=payload.reviewer or "",
            readiness=readiness,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    return {"success": True, "data": record}


@router.get("/{novel_id}/workflow")
def get_novel_workflow(novel_id: str) -> Dict[str, Any]:
    """获取创作向导状态和唯一主操作。"""
    from web.api.services.creation_workflow import build_creation_workflow

    try:
        return {"success": True, "data": build_creation_workflow(novel_id)}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc


@router.patch("/{novel_id}/workflow/{step_key}")
def update_novel_workflow(
    novel_id: str,
    step_key: str,
    request: WorkflowStepUpdate,
) -> Dict[str, Any]:
    """保存向导步骤的人工完成或跳过状态。"""
    from web.api.services.creation_workflow import update_workflow_step

    try:
        return {
            "success": True,
            "data": update_workflow_step(
                novel_id,
                step_key,
                request.status,
                metadata=request.metadata,
            ),
        }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="小说不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{novel_id}")
async def get_novel(novel_id: str):
    """获取单个小说详情"""
    if novel_id in ("health",):
        raise HTTPException(status_code=404, detail="请使用 /health/{novel_id} 端点")
    novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    novel["reference_mode"] = resolve_reference_mode(
        novel.get("reference_mode"), novel.get("reference_ids")
    )
    return {"success": True, "data": novel}


@router.post("/")
async def create_novel(novel: NovelCreate):
    """创建新小说 - 支持自定义预设"""
    novel_id = str(uuid4())
    
    from web.api.services.quality_prompts import (
        WORLD_SETTING_TEMPLATES, WRITING_STYLE_PRESETS, detect_genre
    )
    
    world_setting = novel.world_setting
    if not world_setting:
        detected_genre = detect_genre(novel.genre)
        ws_template = WORLD_SETTING_TEMPLATES.get(detected_genre)
        if ws_template:
            world_setting = ws_template["template"]
    
    writing_style = novel.writing_style
    reference_ids = ",".join(normalize_reference_ids(novel.reference_ids))
    reference_mode = resolve_reference_mode(novel.reference_mode, reference_ids)
    
    await async_execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length,
            writing_style, world_setting, plot_structure, thrill_density,
            quality_threshold, custom_rules, ending_style, reference_ids, reference_mode)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, novel.title, novel.author, novel.genre, novel.description,
         novel.target_chapters, novel.chapter_length, writing_style, world_setting,
         novel.plot_structure, novel.thrill_density, novel.quality_threshold,
         novel.custom_rules, novel.ending_style, reference_ids, reference_mode)
    )
    
    result = {"novel_id": novel_id, "title": novel.title, "genre": novel.genre}
    if world_setting and not novel.world_setting:
        result["auto_world_setting"] = True
    if writing_style:
        result["writing_style"] = writing_style
    
    return {"success": True, "data": result}


@router.put("/{novel_id}")
async def update_novel(novel_id: str, novel: NovelUpdate):
    """更新小说信息 - 支持自定义预设"""
    ALLOWED_FIELDS = frozenset([
        'title', 'author', 'genre', 'status', 'description',
        'target_chapters', 'chapter_length', 'writing_style',
        'world_setting', 'plot_structure', 'thrill_density',
        'quality_threshold', 'custom_rules', 'ending_style',
        'reference_mode', 'reference_ids'
    ])
    updates = []
    params = []
    
    for field in ALLOWED_FIELDS:
        value = getattr(novel, field, None)
        if value is not None:
            updates.append(f"{field} = ?")
            params.append(value)
    
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(novel_id)
    
    query = f"UPDATE novels SET {', '.join(updates)} WHERE id = ?"
    await async_execute_query(query, tuple(params))
    
    return {"success": True, "data": {"message": "小说更新成功"}}


@router.delete("/{novel_id}")
async def delete_novel(novel_id: str):
    """删除小说及其所有关联数据"""
    try:
        existing = await async_fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="小说不存在")

        requested_tables = [
            "chapter_revision_batch_events",
            "chapter_revision_batch_items",
            "chapter_revision_batches",
            "chapter_revision_snapshots",
            "chapter_self_checks",
            "chapter_outlines",
            "chapters",
            "character_dynamic_state",
            "characters",
            "volumes",
            "novel_memory",
            "story_arcs",
            "compact_memory",
            "truth_files",
            "temporal_kg",
            "publish_calibrations",
            "foreshadows",
            "generation_task_events",
            "generation_tasks",
            "generation_pipelines",
        ]
        allowed_tables = [
            table for table in requested_tables
            if await async_fetch_one(
                "SELECT name FROM sqlite_master WHERE type='table' AND name = ?",
                (table,),
            )
        ]
        allowed_table_set = frozenset(allowed_tables)
        with transaction() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            for table in allowed_tables:
                if table not in allowed_table_set:
                    continue
                try:
                    cursor.execute(f"DELETE FROM {table} WHERE novel_id = ?", (novel_id,))
                except sqlite3.OperationalError as e:
                    logger.warning(f"删除关联表 {table} 失败: {e}")
            cursor.execute("DELETE FROM novels WHERE id = ?", (novel_id,))
        return {"success": True, "data": {"message": "小说已删除"}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除小说失败: {e}")
        raise HTTPException(status_code=500, detail="删除小说失败")


def _compute_novel_health_data(novel_id: str, novel: dict) -> Dict[str, Any]:
    """
    小说健康度计算 - 内部函数
    
    返回：
    - 进度指标
    - 角色活跃度
    - 伏笔健康度
    - 质量趋势
    - 节奏分析
    """
    
    chapters = fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    outlines = fetch_all(
        "SELECT * FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    characters = fetch_all(
        "SELECT * FROM characters WHERE novel_id = ?", (novel_id,)
    )
    
    total_chapters_target = novel.get('target_chapters', DEFAULT_TARGET_CHAPTERS) or DEFAULT_TARGET_CHAPTERS
    written_count = len(chapters)
    outline_count = len(outlines)
    progress_pct = round(written_count / total_chapters_target * 100, 1)
    
    total_words = sum(ch.get('word_count', 0) or 0 for ch in chapters)
    avg_words = round(total_words / max(written_count, 1), 0)
    target_length = novel.get('chapter_length', DEFAULT_CHAPTER_LENGTH) or DEFAULT_CHAPTER_LENGTH
    word_health = "优秀" if avg_words >= target_length * WORD_HEALTH_EXCELLENT_THRESHOLD else "良好" if avg_words >= target_length * WORD_HEALTH_GOOD_THRESHOLD else "不足"
    
    char_health = []
    for ch in characters:
        name = ch.get('name', '')
        appearances = sum(1 for c in chapters if name in (c.get('content', '') or ''))
        char_health.append({
            "name": name,
            "appearances": appearances,
            "active": appearances > written_count * CHAR_ACTIVE_THRESHOLD if written_count > 0 else False
        })
    active_chars = sum(1 for c in char_health if c['active'])
    
    foreshadow_memories = fetch_all(
        'SELECT * FROM novel_memory WHERE novel_id = ? AND memory_type = "foreshadowing"',
        (novel_id,)
    )
    planted_count = 0
    resolved_count = 0
    overdue_count = 0
    for m in foreshadow_memories:
        try:
            fdata = json.loads(m['memory_data'])
            if fdata.get('status') == 'planted':
                planted_count += 1
                expected = fdata.get('expected_payoff_chapter')
                if expected and written_count >= expected:
                    overdue_count += 1
            elif fdata.get('status') == 'resolved':
                resolved_count += 1
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    foreshadow_health = "危险" if overdue_count > FORESHADOW_DANGER_THRESHOLD else "警告" if overdue_count > 0 else "健康"
    
    quality_checks = fetch_all(
        "SELECT * FROM chapter_self_checks WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    quality_scores = []
    for qc in quality_checks:
        try:
            result = json.loads(qc.get('check_result', '{}')) if qc.get('check_result') else {}
            score = result.get('overall_score', 0)
            if score:
                quality_scores.append(score)
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    avg_quality = round(sum(quality_scores) / max(len(quality_scores), 1), 1) if quality_scores else None
    quality_trend = "稳定"
    if len(quality_scores) >= QUALITY_TREND_WINDOW * 2:
        recent = quality_scores[-QUALITY_TREND_WINDOW:]
        earlier = quality_scores[:QUALITY_TREND_WINDOW]
        if sum(recent) / QUALITY_TREND_WINDOW > sum(earlier) / QUALITY_TREND_WINDOW + QUALITY_TREND_DELTA:
            quality_trend = "上升"
        elif sum(recent) / QUALITY_TREND_WINDOW < sum(earlier) / QUALITY_TREND_WINDOW - QUALITY_TREND_DELTA:
            quality_trend = "下降"
    
    rhythm_analysis = []
    if chapters:
        for i, ch in enumerate(chapters):
            content = ch.get('content', '') or ''
            has_hook = any(kw in content[-HOOK_TAIL_LENGTH:] for kw in ['？', '！', '……', '然而', '但是', '就在'])
            has_conflict = any(kw in content for kw in ['突然', '然而', '但是', '不料'])
            rhythm_analysis.append({
                "chapter": ch.get('chapter_number', i + 1),
                "has_hook": has_hook,
                "has_conflict": has_conflict,
                "word_count": ch.get('word_count', 0) or 0
            })
    
    hook_rate = sum(1 for r in rhythm_analysis if r['has_hook']) / max(len(rhythm_analysis), 1) * 100
    conflict_rate = sum(1 for r in rhythm_analysis if r['has_conflict']) / max(len(rhythm_analysis), 1) * 100
    
    overall_health = OVERALL_HEALTH_BASE
    if word_health == "不足":
        overall_health -= OVERALL_HEALTH_PENALTIES["word_insufficient"]
    if foreshadow_health == "危险":
        overall_health -= OVERALL_HEALTH_PENALTIES["foreshadow_danger"]
    elif foreshadow_health == "警告":
        overall_health -= OVERALL_HEALTH_PENALTIES["foreshadow_warning"]
    if hook_rate < HOOK_RATE_THRESHOLD:
        overall_health -= OVERALL_HEALTH_PENALTIES["low_hook_rate"]
    if conflict_rate < CONFLICT_RATE_THRESHOLD:
        overall_health -= OVERALL_HEALTH_PENALTIES["low_conflict_rate"]
    if active_chars < MIN_ACTIVE_CHARS and len(characters) > 0:
        overall_health -= OVERALL_HEALTH_PENALTIES["few_active_chars"]
    overall_health = max(0, min(100, overall_health))
    
    return {
        "success": True,
        "data": {
            "novel_id": novel_id,
            "title": novel.get('title', ''),
            "overall_health": overall_health,
            "progress": {
                "written_chapters": written_count,
                "total_target": total_chapters_target,
                "progress_pct": progress_pct,
                "outlined_chapters": outline_count,
                "total_words": total_words,
                "avg_words_per_chapter": avg_words,
                "word_health": word_health
            },
            "characters": {
                "total": len(characters),
                "active": active_chars,
                "details": char_health
            },
            "foreshadowing": {
                "planted": planted_count,
                "resolved": resolved_count,
                "overdue": overdue_count,
                "health": foreshadow_health
            },
            "quality": {
                "avg_score": avg_quality,
                "trend": quality_trend,
                "checked_chapters": len(quality_scores)
            },
            "rhythm": {
                "hook_rate": round(hook_rate, 1),
                "conflict_rate": round(conflict_rate, 1),
                "chapter_details": rhythm_analysis[-10:]
            }
        }
    }


@router.get("/{novel_id}/context-preview")
def get_context_preview(novel_id: str):
    from web.api.services.memory_system import NovelMemorySystem, TokenBudgetManager, TRUTH_FILE_TYPES

    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")

    try:
        memory = NovelMemorySystem(novel_id)
        truth_files = {}
        for tf_type in TRUTH_FILE_TYPES:
            data = memory.get_truth_file(tf_type)
            if data:
                truth_files[tf_type] = data

        budget_mgr = TokenBudgetManager()
        formatted = memory.format_truth_files_for_prompt(truth_files, budget_mgr)

        result = {}
        for key in ['foreshadowing_reminder', 'characters_info', 'compact_memory',
                    'resource_constraints', 'emotional_direction', 'main_promise_check',
                    'world_setting_enhanced', 'lorebook_injection']:
            val = formatted.get(key, '')
            if val:
                result[key] = val

        result['budget_report'] = budget_mgr.get_report()

        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"获取上下文预览失败: {e}")
        raise HTTPException(status_code=500, detail="获取上下文预览失败")


@router.post("/{novel_id}/export-epub")
async def export_epub(novel_id: str):
    from web.api.services.publishing import PublishingService
    try:
        service = PublishingService()
        path = await service.export_epub(novel_id)
        return {"success": True, "data": {"file_path": path, "format": "epub"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.post("/{novel_id}/generate-choices/{chapter_number}")
async def generate_branch_choices(novel_id: str, chapter_number: int):
    from web.api.services.branching import BranchingNarrativeSystem
    from llm_client import get_router

    chapter = await async_fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    if not chapter or not chapter.get('content'):
        raise HTTPException(status_code=404, detail="章节不存在")

    novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (novel_id,))
    genre = novel.get('genre', '') if novel else ''

    try:
        from web.api.services.memory_system import NovelMemorySystem
        memory = NovelMemorySystem(novel_id)
        truth_files = memory.get_all_truth_files()
    except Exception as e:
        logger.warning(f"获取记忆文件失败: {e}")
        truth_files = {}

    from web.api.services.genre_profiles import get_genre_profile
    genre_profile = get_genre_profile(genre) if genre else {}

    context = {
        'novel_id': novel_id,
        'chapter_number': chapter_number,
        'truth_files': truth_files,
        'genre_profile': genre_profile,
        'novel': novel or {}
    }

    try:
        router = get_router()
        mgr = BranchingNarrativeSystem(llm_client=router.get_client("reader_simulation"), novel_id=novel_id)
        choices = await mgr.generate_choices(chapter['content'], context)
        return {"success": True, "data": {"choices": choices}}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


class ApplyChoiceRequest(BaseModel):
    choice_id: str


@router.post("/{novel_id}/apply-choice/{chapter_number}")
async def apply_branch_choice(novel_id: str, chapter_number: int, request: ApplyChoiceRequest):
    from web.api.services.branching import BranchingNarrativeSystem
    try:
        mgr = BranchingNarrativeSystem(novel_id=novel_id)
        result = await mgr.apply_choice(chapter_number, request.choice_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.get("/{novel_id}/branch-status")
async def get_branch_status(novel_id: str):
    from web.api.services.branching import BranchingNarrativeSystem
    try:
        mgr = BranchingNarrativeSystem(novel_id=novel_id)
        status = mgr.get_branch_status()
        return {"success": True, "data": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.post("/{novel_id}/anti-slop/{chapter_number}")
def anti_slop_check(novel_id: str, chapter_number: int):
    from web.api.services.anti_slop import AntiSlopChecker
    chapter = fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    if not chapter or not chapter.get('content'):
        raise HTTPException(status_code=404, detail="章节不存在")

    novel = fetch_one("SELECT genre FROM novels WHERE id = ?", (novel_id,))
    genre = novel.get('genre', '') if novel else ''

    checker = AntiSlopChecker(genre=genre)
    issues = checker.check(chapter['content'])
    slop_score = checker.get_slop_score(chapter['content'])
    return {"success": True, "data": {"issues": issues, "slop_score": slop_score}}


@router.post("/{novel_id}/rule-audit/{chapter_number}")
def rule_audit(novel_id: str, chapter_number: int):
    from web.api.services.chapter_engine import ChapterGenerationEngine

    chapter = fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    if not chapter or not chapter.get('content'):
        raise HTTPException(status_code=404, detail="章节不存在")

    novel = fetch_one("SELECT genre FROM novels WHERE id = ?", (novel_id,))
    genre = novel.get('genre', '') if novel else ''

    from web.api.services.genre_profiles import get_genre_profile
    genre_profile = get_genre_profile(genre) if genre else {}

    context = {
        'novel_id': novel_id,
        'chapter_number': chapter_number,
        'genre_profile': genre_profile,
        'novel': novel or {},
        'truth_files': {}
    }

    try:
        from web.api.services.memory_system import NovelMemorySystem
        memory = NovelMemorySystem(novel_id)
        context['truth_files'] = memory.get_all_truth_files()
    except Exception as e:
        logger.warning(f"操作失败: {e}")

    issues = ChapterGenerationEngine._rule_based_audit(chapter['content'], context)
    return {"success": True, "data": {"issues": issues, "total": len(issues)}}


@router.post("/{novel_id}/reader-simulation/{chapter_number}")
async def reader_simulation(novel_id: str, chapter_number: int):
    from web.api.services.agents.reader_agent import multi_profile_review
    from web.api.services.memory_system import NovelMemorySystem, TRUTH_FILE_TYPES
    from llm_client import get_router

    chapter = await async_fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, chapter_number)
    )
    if not chapter or not chapter.get('content'):
        raise HTTPException(status_code=404, detail="章节不存在")

    novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (novel_id,))
    genre = novel.get('genre', '') if novel else ''

    try:
        memory = NovelMemorySystem(novel_id)
        truth_files = {}
        for tf_type in TRUTH_FILE_TYPES:
            data = memory.get_truth_file(tf_type)
            if data:
                truth_files[tf_type] = data
    except Exception as e:
        logger.warning(f"获取记忆文件失败: {e}")
        truth_files = {}

    from web.api.services.genre_profiles import get_genre_profile
    genre_profile = get_genre_profile(genre) if genre else {}

    context = {
        'novel_id': novel_id,
        'chapter_number': chapter_number,
        'truth_files': truth_files,
        'genre_profile': genre_profile,
        'novel': novel or {}
    }

    try:
        router = get_router()
        monitoring_client = router.get_client("reader_simulation")
        result = await multi_profile_review(
            content=chapter['content'],
            context=context,
            llm_client=monitoring_client
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.post("/{novel_id}/export-pdf")
async def export_pdf(novel_id: str, template: str = "trade_paperback"):
    from web.api.services.publishing import PublishingService
    try:
        service = PublishingService()
        path = await service.export_pdf(novel_id, template=template)
        return {"success": True, "data": {"file_path": path, "format": "html_pdf"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.post("/{novel_id}/generate-cover-prompt")
async def generate_cover_prompt(novel_id: str):
    from web.api.services.publishing import PublishingService
    try:
        service = PublishingService()
        result = await service.generate_cover_prompt(novel_id)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")


@router.post("/{novel_id}/generate-audiobook-script")
async def generate_audiobook_script(novel_id: str):
    from web.api.services.publishing import PublishingService
    try:
        service = PublishingService()
        path = await service.generate_audiobook_script(novel_id)
        return {"success": True, "data": {"file_path": path, "format": "audiobook_json"}}
    except Exception as e:
        raise HTTPException(status_code=500, detail="操作失败，请稍后重试")
