"""
一键生成长篇小说 - API路由
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Any, Optional, List, Dict
import logging
import json
import re
import uuid
import inspect

from web.api.services.novel_generator import GenerationConfig, NovelScale, SCALE_PRESETS, VolumeConfig
from web.api.services.task_manager import task_manager
from web.api.services.generation_batch_store import (
    BATCH_TERMINAL_STATUSES,
    GenerationBatchStore,
)
from web.api.services.generation_batch_executor import (
    BatchRetryBlocked,
    get_batch_executor,
)
from web.api.services.generation_task_store import redact_sensitive_text
from web.api.services.quality_prompts import (
    get_genre_rules_block, OUTLINE_GENERATION_PROMPT,
    PLOT_STRUCTURE_TEMPLATES, THRILL_DENSITY_PRESETS,
    WRITING_STYLE_PRESETS, WORLD_SETTING_TEMPLATES,
    CHARACTER_TEMPLATES, detect_genre
)
from web.database import fetch_one, fetch_all, execute_query, get_connection, transaction, async_fetch_one, async_fetch_all, async_execute_query

logger = logging.getLogger(__name__)

router = APIRouter(tags=["小说生成"])


async def _start_generation_task(config: GenerationConfig, *, start_chapter: int) -> str:
    start_fn = task_manager.start_full_novel_generation
    parameters = inspect.signature(start_fn).parameters
    accepts_start_chapter = "start_chapter" in parameters or any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in parameters.values()
    )
    if accepts_start_chapter:
        return await start_fn(config, start_chapter=start_chapter)
    return await start_fn(config)


def _build_customization_blocks(novel: dict, characters: list, plot_structure: str = '', thrill_density: str = '', custom_rules_override: str = None) -> tuple:
    main_char = ""
    if characters:
        mc = characters[0]
        main_char = f"{mc.get('name', '主角')}"
        if mc.get('personality'):
            main_char += f"，性格：{mc['personality']}"
        if mc.get('surface_goal'):
            main_char += f"，表层目标：{mc['surface_goal']}"
        if mc.get('deep_obsession'):
            main_char += f"，深层执念：{mc['deep_obsession']}"

    writing_style = novel.get('writing_style', '')
    world_setting = novel.get('world_setting', '') or novel.get('description', '暂无')
    custom_rules = custom_rules_override if custom_rules_override is not None else novel.get('custom_rules', '')

    structure_block = ""
    ps = plot_structure or novel.get('plot_structure', '')
    if ps and ps in PLOT_STRUCTURE_TEMPLATES:
        pst = PLOT_STRUCTURE_TEMPLATES[ps]
        structure_block = f"\n## 剧情结构模板：{pst['label']}\n{pst['description']}\n"
        for phase in pst['structure']:
            structure_block += f"- {phase['phase']}({phase['range']})：{phase['description']}\n"

    thrill_block = ""
    td = thrill_density or novel.get('thrill_density', '')
    if td and td in THRILL_DENSITY_PRESETS:
        tdp = THRILL_DENSITY_PRESETS[td]
        thrill_block = f"\n## 爽点节奏预设：{tdp['label']}\n{tdp['description']}\n"
        thrill_block += f"- 爽点间隔：每{tdp['thrill_interval']}章一个爽点\n"
        thrill_block += f"- 冲突密度：{tdp['conflict_density']}\n"
        thrill_block += f"- 升级速度：{tdp['upgrade_speed']}\n"
        thrill_block += f"- 节奏指导：{tdp['prompt_modifiers']}\n"

    style_block = ""
    if writing_style and writing_style in WRITING_STYLE_PRESETS:
        wsp = WRITING_STYLE_PRESETS[writing_style]
        style_block = f"\n## 写作风格：{wsp['label']}\n{wsp['description']}\n"
        style_block += f"- 特点：{'、'.join(wsp['features'])}\n"
        style_block += f"- 风格指导：{wsp['prompt_modifiers']}\n"

    custom_block = ""
    if custom_rules:
        custom_block = f"\n## 用户自定义规则\n{custom_rules}\n"

    return main_char, world_setting, structure_block, thrill_block, style_block, custom_block


class VolumeRequest(BaseModel):
    volume_number: int
    title: str = ""
    outline: str = ""
    start_chapter: int = 0
    end_chapter: int = 0
    # 纪实七卷本支撑：卷级结构化设定（网文卷默认空，不影响原逻辑）
    core_positioning: str = ""
    story_types: str = ""
    volume_theme: str = ""


class SaveOutlineRequest(BaseModel):
    novel_id: str
    outline_text: str
    expected_chapters: Optional[int] = None
    allow_weak_outline: bool = False


class StartGenerationRequest(BaseModel):
    novel_id: str
    start_chapter: int = 1
    total_chapters: int = 50
    chapter_length: int = 3000
    creativity: float = 0.7
    max_concurrent: int = 3
    enable_quality_check: bool = True
    strict_publish_gate: bool = False
    long_serial_mode: bool = False
    auto_retry: bool = True
    max_retries: int = 2
    api_rate_limit: int = 10
    scale: Optional[str] = None
    volumes: Optional[List[VolumeRequest]] = None
    sequential_generation: Optional[bool] = None
    context_window: int = 5
    enable_volume_summary: bool = True
    checkpoint_interval: int = 5
    chapter_timeout_seconds: int = 600


class PhaseReviewCompletionRequest(BaseModel):
    completed_item_ids: Optional[List[str]] = None


@router.get("/presets")
async def get_scale_presets():
    """获取小说规模预设"""
    presets = {}
    for key, value in SCALE_PRESETS.items():
        presets[key.value] = value
    return {"success": True, "data": presets}


@router.post("/start")
async def start_full_novel_generation(request: StartGenerationRequest):
    """
    启动整部小说生成任务
    
    - **novel_id**: 小说ID
    - **scale**: 规模预设（short_story/novella/novel/long_novel/epic）
    - **start_chapter**: 起始章节（默认 1，用于分段试跑）
    - **total_chapters**: 终止章节/总章节边界（普通模式 1-1000，长篇模式 1-5000）
    - **chapter_length**: 每章字数（1000-10000）
    - **sequential_generation**: 是否顺序生成（长篇推荐）
    - **volumes**: 卷/篇结构（可选）
    """
    try:
        from web.api.services.chapter_context_pack import max_total_chapters

        max_chapters = max_total_chapters(long_serial_mode=request.long_serial_mode)
        if request.total_chapters < 1 or request.total_chapters > max_chapters:
            raise HTTPException(status_code=400, detail=f"章节数必须在1-{max_chapters}之间")
        if request.start_chapter < 1 or request.start_chapter > request.total_chapters:
            raise HTTPException(status_code=400, detail="起始章节必须在1到总章节数之间")
        
        if request.chapter_length < 1000 or request.chapter_length > 10000:
            raise HTTPException(status_code=400, detail="每章字数必须在1000-10000之间")

        if request.chapter_timeout_seconds < 60 or request.chapter_timeout_seconds > 3600:
            raise HTTPException(status_code=400, detail="单章生成超时必须在60-3600秒之间")
        
        scale = None
        if request.scale:
            try:
                scale = NovelScale(request.scale)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的规模预设: {request.scale}")
        
        volumes = []
        if request.volumes:
            volumes = [
                VolumeConfig(
                    volume_number=v.volume_number,
                    title=v.title,
                    outline=v.outline,
                    start_chapter=v.start_chapter,
                    end_chapter=v.end_chapter,
                    core_positioning=v.core_positioning,
                    story_types=v.story_types,
                    volume_theme=v.volume_theme
                )
                for v in request.volumes
            ]
        
        sequential = request.sequential_generation
        if sequential is None:
            sequential = request.total_chapters > 50 or (scale is not None and scale in [NovelScale.LONG_NOVEL, NovelScale.EPIC])
        if request.long_serial_mode:
            sequential = True
        
        config = GenerationConfig(
            novel_id=request.novel_id,
            total_chapters=request.total_chapters,
            chapter_length=request.chapter_length,
            creativity=request.creativity,
            max_concurrent=request.max_concurrent,
            enable_quality_check=request.enable_quality_check,
            strict_publish_gate=request.strict_publish_gate,
            long_serial_mode=request.long_serial_mode,
            auto_retry=request.auto_retry,
            max_retries=request.max_retries,
            api_rate_limit=request.api_rate_limit,
            scale=scale,
            volumes=volumes,
            sequential_generation=sequential,
            context_window=request.context_window,
            enable_volume_summary=request.enable_volume_summary,
            checkpoint_interval=request.checkpoint_interval,
            chapter_timeout_seconds=request.chapter_timeout_seconds,
        )
        
        task_id = await _start_generation_task(
            config,
            start_chapter=request.start_chapter,
        )
        
        scale_label = SCALE_PRESETS.get(scale, {}).get('label', '自定义')
        estimated_hours = request.total_chapters * 3 / 60
        
        return {
        "success": True,
        "data": {
            "task_id": task_id,
            "message": f"已启动生成任务：{scale_label}，共{request.total_chapters}章",
            "scale": request.scale,
            "start_chapter": request.start_chapter,
            "end_chapter": request.total_chapters,
            "estimated_time": f"{estimated_hours:.1f}小时",
            "generation_mode": "分卷顺序" if volumes else ("顺序" if sequential else "并发")
        }
    }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动生成任务失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    status = await task_manager.get_task_status(task_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return {"success": True, "data": status}


@router.get("/batch-review/{task_id}")
async def get_generation_batch_review(task_id: str):
    """获取单个生成批次的 metadata-only 复盘摘要。"""
    from web.api.services.generation_batch_review import build_generation_batch_review

    status = await task_manager.get_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    review = build_generation_batch_review(
        task_id,
        task_status=status,
        task_store=task_manager._task_store,
    )
    return {"success": True, "data": review}


@router.post("/batch-review/{task_id}/phase-review-complete")
async def complete_generation_phase_review(task_id: str, request: PhaseReviewCompletionRequest):
    """记录阶段复核清单完成结果，并返回刷新后的 metadata-only 复盘摘要。"""
    from web.api.services.generation_batch_review import build_generation_batch_review

    status = await task_manager.get_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")

    review = build_generation_batch_review(
        task_id,
        task_status=status,
        task_store=task_manager._task_store,
    )
    checklist = review.get("phase_review_checklist") or {}
    if not checklist.get("required"):
        raise HTTPException(status_code=400, detail="当前批次不需要阶段复核")
    if checklist.get("status") == "completed":
        return {"success": True, "data": review}

    required_ids = [
        str(item.get("id"))
        for item in checklist.get("items", [])
        if item.get("required") is not False and item.get("id")
    ]
    completed_ids = sorted(set(request.completed_item_ids or []))
    missing_ids = [item_id for item_id in required_ids if item_id not in completed_ids]
    if missing_ids:
        raise HTTPException(
            status_code=400,
            detail=f"阶段复核清单未完成：{', '.join(missing_ids)}",
        )

    task_manager._task_store.record_event(
        task_id,
        "phase_review_completed",
        novel_id=review.get("novel_id") or status.get("novel_id"),
        severity="info",
        payload={
            "start_chapter": review.get("range", {}).get("start_chapter"),
            "end_chapter": review.get("range", {}).get("end_chapter"),
            "completed_item_ids": completed_ids,
            "completed_count": len(completed_ids),
            "required_count": len(required_ids),
            "content_included": False,
            "llm_calls": False,
            "secret_values_exposed": False,
        },
    )
    refreshed = build_generation_batch_review(
        task_id,
        task_status=status,
        task_store=task_manager._task_store,
    )
    return {"success": True, "data": refreshed}


@router.post("/cancel/{task_id}")
async def cancel_task(task_id: str):
    """取消任务"""
    success = await task_manager.cancel_task(task_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已完成")
    
    return {
        "success": True,
        "data": {"message": "任务已取消"}
    }


@router.post("/pause/{task_id}")
async def pause_task(task_id: str):
    """暂停运行中的生成任务"""
    success = await task_manager.pause_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已完成")

    return {
        "success": True,
        "data": {"message": "任务已暂停"}
    }


@router.post("/continue/{task_id}")
async def continue_task(task_id: str):
    """继续已暂停的生成任务"""
    success = await task_manager.resume_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "success": True,
        "data": {"message": "任务已继续"}
    }


@router.get("/tasks")
async def list_tasks():
    """列出所有任务"""
    try:
        active_tasks = await task_manager.get_all_tasks()
        return {
            "success": True,
            "data": active_tasks
        }
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务列表失败")


@router.get("/task-snapshots")
async def list_task_snapshots(novel_id: Optional[str] = None, limit: int = 100):
    """Return a metadata-only unified task snapshot list."""
    try:
        from web.api.services.task_snapshot import build_task_snapshot_index

        data = await build_task_snapshot_index(
            task_manager,
            novel_id=novel_id,
            limit=limit,
        )
        return {
            "success": True,
            "data": data,
        }
    except Exception as e:
        logger.error(f"获取统一任务快照失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取统一任务快照失败")


@router.get("/task-events")
async def list_unified_task_events(
    novel_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    task_type: Optional[str] = None,
    severity: Optional[str] = None,
    event_type: Optional[str] = None,
    time_range: Optional[str] = None,
):
    """Return a metadata-only event timeline across task types."""
    try:
        from web.api.services.task_snapshot import build_unified_task_events

        data = await build_unified_task_events(
            task_manager,
            novel_id=novel_id,
            limit=limit,
            offset=offset,
            task_type=task_type,
            severity=severity,
            event_type=event_type,
            time_range=time_range,
        )
        return {
            "success": True,
            "data": data,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as e:
        logger.error(f"获取统一任务事件失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取统一任务事件失败")


@router.get("/task-monitor")
async def get_task_monitoring_summary(
    novel_id: Optional[str] = None,
    limit: int = 100,
    event_limit: int = 100,
):
    """Return a metadata-only monitoring summary for background tasks."""
    try:
        from web.api.services.task_snapshot import build_task_monitoring_summary

        data = await build_task_monitoring_summary(
            task_manager,
            novel_id=novel_id,
            limit=limit,
            event_limit=event_limit,
        )
        return {
            "success": True,
            "data": data,
        }
    except Exception as e:
        logger.error(f"获取任务监控摘要失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取任务监控摘要失败")


@router.get("/operations-summary")
async def get_operations_summary(
    novel_id: Optional[str] = None,
    limit: int = 100,
    event_limit: int = 100,
):
    """Return a metadata-only Web operations summary for the product workspace."""
    try:
        from web.api.services.task_snapshot import build_operations_summary

        data = await build_operations_summary(
            task_manager,
            novel_id=novel_id,
            limit=limit,
            event_limit=event_limit,
        )
        return {
            "success": True,
            "data": data,
        }
    except Exception as e:
        logger.error(f"鑾峰彇杩愯惀鎽樿澶辫触: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="鑾峰彇杩愯惀鎽樿澶辫触")


@router.get("/task-snapshots/{task_type}/{task_id}")
async def get_task_snapshot_detail(task_type: str, task_id: str, event_limit: int = 20):
    """Return metadata-only detail for one unified task snapshot."""
    try:
        from web.api.services.task_snapshot import get_task_snapshot_detail as build_task_snapshot_detail

        data = await build_task_snapshot_detail(
            task_manager,
            task_type,
            task_id,
            event_limit=event_limit,
        )
        return {
            "success": True,
            "data": data,
        }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="任务快照不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as e:
        logger.error(f"获取统一任务快照详情失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取统一任务快照详情失败")


@router.get("/tasks/{task_id}/events")
async def get_task_events(task_id: str, limit: int = 50):
    """获取单个生成任务的诊断事件流。"""
    try:
        result = await task_manager.get_task_events(task_id, limit=limit)
        if not result:
            raise HTTPException(status_code=404, detail="任务不存在")
        return {"success": True, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务事件失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取任务事件失败")


class AIOutlineRequest(BaseModel):
    novel_id: str
    total_chapters: int = 50
    chapter_length: int = 3000
    plot_structure: Optional[str] = ""
    thrill_density: Optional[str] = ""


@router.post("/generate-outline")
async def generate_ai_outline(request: AIOutlineRequest):
    """
    AI大纲生成器 - 支持自定义剧情结构和爽点节奏
    
    自定义选项：
    - plot_structure: 剧情结构模板（三幕式/起承转合/多线交织/螺旋上升）
    - thrill_density: 爽点节奏预设（密集爽文/标准节奏/慢热精品）
    - 自动读取小说的 writing_style, world_setting, custom_rules
    """
    try:
        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (request.novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail="小说不存在")
        
        characters = await async_fetch_all(
            "SELECT * FROM characters WHERE novel_id = ?", (request.novel_id,)
        )
        
        genre = novel.get('genre', '玄幻')
        genre_rules = get_genre_rules_block(genre)
        
        main_char, world_setting, structure_block, thrill_block, style_block, custom_block = _build_customization_blocks(
            novel, characters, request.plot_structure, request.thrill_density
        )
        
        prompt = OUTLINE_GENERATION_PROMPT.format(
            genre=genre,
            title=novel.get('title', '未命名'),
            theme=novel.get('description', '暂无'),
            world_setting=world_setting,
            main_character=main_char or '暂无主角设定',
            chapter_count=request.total_chapters,
            genre_rules_block=genre_rules
        )
        from web.api.services.chapter_outline_quality import (
            analyze_outline_text,
            outline_generation_requirements,
        )

        prompt += "\n\n" + outline_generation_requirements()
        
        if structure_block or thrill_block or style_block or custom_block:
            prompt += "\n\n## 自定义配置（必须遵循）\n"
            prompt += structure_block + thrill_block + style_block + custom_block
        
        from llm_client import LLMClient
        llm = LLMClient()
        outline_text = await llm.async_generate_text(
                prompt=prompt,
                system_prompt="你是一位资深网文大纲策划师，擅长设计让读者欲罢不能的节奏和伏笔。严格按照用户选择的结构模板和节奏预设来设计大纲。输出简洁高效的大纲，每章只需标题+核心事件+钩子。",
                temperature=0.8,
                max_tokens=4000
            )
        
        if not outline_text:
            raise HTTPException(status_code=500, detail="AI大纲生成失败，返回为空")

        outline_quality = analyze_outline_text(
            outline_text,
            novel_id=request.novel_id,
            expected_chapters=request.total_chapters,
        )["report"]
        
        return {
            "success": True,
            "data": {
                "novel_id": request.novel_id,
                "outline_text": outline_text,
                "outline_quality": outline_quality,
                "genre": genre,
                "total_chapters": request.total_chapters,
                "chapter_length": request.chapter_length,
                "customization": {
                    "plot_structure": request.plot_structure or "默认(三幕式)",
                    "thrill_density": request.thrill_density or "默认(标准)",
                    "writing_style": novel.get("writing_style") or "默认",
                    "has_custom_rules": bool(novel.get("custom_rules"))
                }
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI大纲生成失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


@router.post("/save-outline")
async def save_ai_outline(request: SaveOutlineRequest):
    """将AI生成的大纲解析并保存到chapter_outlines表"""
    novel_id = request.novel_id
    outline_text = request.outline_text
    try:
        from web.api.services.chapter_outline_quality import analyze_outline_text
        from web.api.services.chapter_result_contract import save_chapter_plan_contract_sync

        analysis = analyze_outline_text(
            outline_text,
            novel_id=novel_id,
            expected_chapters=request.expected_chapters,
        )
        sections = analysis["sections"]
        outline_quality = analysis["report"]
        if not outline_quality.get("passed") and not request.allow_weak_outline:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "大纲质量闸门阻断：逐章细纲缺少写前契约核心字段",
                    "outline_quality": outline_quality,
                },
            )
        
        saved = 0
        with transaction() as conn:
            cursor = conn.cursor()
            for section in sections:
                ch_num = int(section["chapter_number"])
                ch_title = str(section["title"]).strip()[:100]
                ch_outline = str(section["outline"]).strip()
                
                cursor.execute(
                    "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                    (novel_id, ch_num)
                )
                existing = cursor.fetchone()
                
                if existing:
                    cursor.execute(
                        "UPDATE chapter_outlines SET title = ?, outline = ? WHERE novel_id = ? AND chapter_number = ?",
                        (ch_title, ch_outline, novel_id, ch_num)
                    )
                else:
                    outline_id = str(uuid.uuid4())
                    cursor.execute(
                        "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
                        (outline_id, novel_id, ch_num, ch_title, ch_outline)
                    )
                saved += 1

        for section in sections:
            save_chapter_plan_contract_sync(
                novel_id=novel_id,
                chapter_number=int(section["chapter_number"]),
                title=str(section["title"]),
                outline_text=str(section["outline"]),
            )
        
        return {
            "success": True,
            "data": {
                "saved_chapters": saved,
                "outline_quality": outline_quality,
                "message": f"已保存{saved}章大纲"
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存大纲失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


@router.get("/checkpoints")
async def list_checkpoints():
    """列出所有断点续传检查点"""
    import os
    checkpoint_dir = "data/checkpoints"
    if not os.path.exists(checkpoint_dir):
        return {"success": True, "data": []}
    
    checkpoints = []
    for f in os.listdir(checkpoint_dir):
        if f.endswith('.json'):
            try:
                with open(os.path.join(checkpoint_dir, f), 'r', encoding='utf-8') as fp:
                    data = json.load(fp)
                    progress = data.get("progress", {})
                    completed_chapters = _normalize_chapter_numbers(
                        progress.get("completed_chapters", [])
                    )
                    checkpoints.append({
                        "task_id": data.get("task_id", f.replace('.json', '')),
                        "novel_id": data.get("context", {}).get("novel_id", ""),
                        "saved_at": data.get("saved_at", ""),
                        "completed_chapters": len(completed_chapters),
                        "completed_chapter_numbers": completed_chapters,
                        "total_chapters": progress.get("total_chapters", 0),
                        "status": progress.get("status", "unknown")
                    })
            except (FileNotFoundError, json.JSONDecodeError) as e:
                logger.debug("跳过不可读取的检查点文件 %s: %s", f, e)
            except Exception as e:
                logger.warning(f"读取检查点失败: {e}")
    
    return {"success": True, "data": checkpoints}


def _normalize_chapter_numbers(value) -> List[int]:
    """Normalize old count-style and new list-style checkpoint chapter data."""
    if value is None:
        return []
    if isinstance(value, int):
        return list(range(1, max(value, 0) + 1))
    if isinstance(value, list):
        chapters = []
        for item in value:
            try:
                chapter_num = int(item)
            except (TypeError, ValueError):
                continue
            if chapter_num > 0:
                chapters.append(chapter_num)
        return sorted(set(chapters))
    return []


@router.post("/resume/{task_id}")
async def resume_from_checkpoint(task_id: str):
    """从断点续传恢复任务"""
    try:
        from web.api.services.novel_generator import CheckpointManager
        cm = CheckpointManager()
        checkpoint = cm.load_checkpoint(task_id)
        
        if not checkpoint:
            raise HTTPException(status_code=404, detail="检查点不存在")
        
        progress_data = checkpoint.get('progress', {})
        context = checkpoint.get('context', {})
        config_data = dict(context.get('config') or {})
        novel_id = context.get('novel_id') or config_data.get('novel_id', '')
        
        if not novel_id:
            raise HTTPException(status_code=400, detail="检查点数据不完整")
        
        completed_chapters = _normalize_chapter_numbers(progress_data.get('completed_chapters', []))
        failed_chapters = _normalize_chapter_numbers(progress_data.get('failed_chapters', []))
        total = int(config_data.get('total_chapters') or progress_data.get('total_chapters') or 50)
        completed_set = set(completed_chapters)
        resume_from = next(
            (chapter_num for chapter_num in range(1, total + 1) if chapter_num not in completed_set),
            total + 1,
        )
        if resume_from > total:
            raise HTTPException(status_code=400, detail="检查点已无剩余章节可恢复")

        config_data["novel_id"] = novel_id
        config_data["total_chapters"] = total
        config_data.setdefault("chapter_length", 3000)
        config_data.setdefault("sequential_generation", True)
        config_data = {
            key: value for key, value in config_data.items()
            if key in GenerationConfig.model_fields
        }
        config = GenerationConfig(**config_data)
        
        resumed_task_id = await task_manager.start_full_novel_generation(
            config,
            task_id=task_id,
            start_chapter=resume_from,
            initial_completed_chapters=completed_chapters,
            initial_failed_chapters=failed_chapters,
        )
        
        return {
            "success": True,
            "data": {
                "task_id": resumed_task_id,
                "resumed_from_chapter": resume_from,
                "message": f"已从第{resume_from}章恢复生成任务"
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"断点续传失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


# ==================== 已有小说 AI 构思 ====================


class StoryBlueprintRequest(BaseModel):
    novel_id: str
    confirm_llm: bool = False
    max_chapter_outlines: int = Field(default=20, ge=1, le=50)


class StoryBlueprintApplyRequest(BaseModel):
    novel_id: str
    blueprint: dict
    confirm_apply: bool = False


async def _blueprint_preview_response(request: StoryBlueprintRequest):
    """根据已有小说设定生成人物、分卷、故事线和首批章节大纲草稿。"""
    from web.api.services.story_blueprint import generate_story_blueprint_preview

    try:
        result = await generate_story_blueprint_preview(
            novel_id=request.novel_id,
            confirm_llm=request.confirm_llm,
            max_chapter_outlines=request.max_chapter_outlines,
        )
        return {"success": True, "data": result}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("已有小说 AI 构思失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="AI 构思失败，请重试")


@router.post("/story-blueprint/preview")
async def generate_story_blueprint_preview_route(request: StoryBlueprintRequest):
    return await _blueprint_preview_response(request)


@router.post("/story-blueprint")
async def generate_story_blueprint_route(request: StoryBlueprintRequest):
    return await _blueprint_preview_response(request)


@router.post("/story-blueprint/apply")
async def apply_story_blueprint_route(request: StoryBlueprintApplyRequest):
    """应用用户确认后的故事构思草稿。"""
    from web.api.services.story_blueprint import apply_story_blueprint

    try:
        result = await apply_story_blueprint(
            novel_id=request.novel_id,
            blueprint=request.blueprint,
            confirm_apply=request.confirm_apply,
        )
        return {"success": True, "data": result}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("应用故事构思失败: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="应用故事构思失败，请重试")


# ==================== 变体方案 API ====================

class VariantRequest(BaseModel):
    title: str
    genre: str = "玄幻"
    description: str = ""


class StoryVariant(BaseModel):
    variant_id: int
    variant_name: str
    core_concept: str
    main_conflict: str
    tone: str
    protagonist_type: str
    story_arc: str
    hook: str
    unique_element: str


@router.post("/generate-variants")
async def generate_story_variants(request: VariantRequest):
    """根据标题生成3个变体方案供用户选择"""
    try:
        from llm_client import get_router

        genre_rules = get_genre_rules_block(request.genre)

        prompt = f"""你是一位资深网文策划编辑。请根据以下小说标题，生成3个截然不同的故事变体方案。

【小说标题】{request.title}
【题材】{request.genre}
{"【用户简介】" + request.description if request.description else ""}
{genre_rules}

要求：
1. 三个方案必须在核心冲突、主角类型、故事走向上有明显差异
2. 每个方案都要有独特的卖点（让读者眼前一亮的元素）
3. 开篇钩子要足够吸引人
4. 严格按JSON数组格式输出，不要输出其他内容

输出格式：
```json
[
  {{
    "variant_name": "方案名称（2-6字，如'逆袭流'、'重生复仇'）",
    "core_concept": "核心概念（30字以内，概括故事核心）",
    "main_conflict": "核心冲突（30字以内）",
    "tone": "基调（如'热血爽文'、'暗黑复仇'、'轻松搞笑'、'悬疑烧脑'）",
    "protagonist_type": "主角类型（如'废柴逆袭'、'天才陨落'、'重生者'、'穿越者'）",
    "story_arc": "故事走向（40字以内，从开局到高潮的路径）",
    "hook": "开篇钩子（30字以内，第一章如何抓住读者）",
    "unique_element": "独特卖点（20字以内，区别于同类作品的元素）"
  }}
]
```"""

        llm_router = get_router()
        client = llm_router.get_client("generation")
        response_text = await client.async_generate_text(
            prompt=prompt,
            system_prompt="你是一位资深网文策划编辑，擅长从标题中挖掘多种创意方向。只输出JSON，不要输出其他内容。",
            max_tokens=2000,
            temperature=0.85
        )

        import re
        json_match = re.search(r'\[[\s\S]*\]', response_text)
        if not json_match:
            raise ValueError("AI返回格式异常")

        variants_data = json.loads(json_match.group())

        variants = []
        for i, v in enumerate(variants_data[:3]):
            variants.append(StoryVariant(
                variant_id=i + 1,
                variant_name=v.get("variant_name", f"方案{i+1}"),
                core_concept=v.get("core_concept", ""),
                main_conflict=v.get("main_conflict", ""),
                tone=v.get("tone", ""),
                protagonist_type=v.get("protagonist_type", ""),
                story_arc=v.get("story_arc", ""),
                hook=v.get("hook", ""),
                unique_element=v.get("unique_element", "")
            ))

        return {"success": True, "data": {"title": request.title, "variants": [v.model_dump() for v in variants]}}

    except json.JSONDecodeError as e:
        logger.error(f"变体方案JSON解析失败: {e}")
        raise HTTPException(status_code=500, detail="变体方案生成失败，请重试")
    except Exception as e:
        logger.error(f"变体方案生成失败: {e}")
        raise HTTPException(status_code=500, detail="变体方案生成失败，请重试")


# ==================== 一键全流程 API ====================

class OneClickRequest(BaseModel):
    title: str
    genre: str = "玄幻"
    description: str = ""
    author: str = ""
    total_chapters: int = 50
    chapter_length: int = 3000
    writing_style: Optional[str] = ""
    plot_structure: Optional[str] = ""
    thrill_density: Optional[str] = ""
    quality_threshold: Optional[str] = ""
    custom_rules: Optional[str] = ""
    character_templates: Optional[List[str]] = None
    character_names: Optional[List[str]] = None
    character_overrides: Optional[dict] = None
    creativity: float = 0.7
    max_concurrent: int = 3
    enable_quality_check: bool = True
    auto_retry: bool = True
    max_retries: int = 2
    api_rate_limit: int = 10
    scale: Optional[str] = None
    sequential_generation: Optional[bool] = None
    context_window: int = 5
    enable_volume_summary: bool = True
    chapter_timeout_seconds: int = 600
    selected_variant: Optional[dict] = None
    world_setting: Optional[str] = None


_pipeline_store: Dict[str, dict] = {}
_pipeline_max_age = 3600


def _default_pipeline_info(status: str = "initializing") -> dict:
    return {
        "status": status,
        "steps": [],
        "novel_id": None,
        "task_id": None,
        "error": None,
        "created_at": __import__("time").time(),
    }


def _pipeline_row_to_info(row: dict | None) -> dict | None:
    if not row:
        return None
    try:
        steps = json.loads(row.get("steps") or "[]")
    except json.JSONDecodeError:
        steps = []
    return {
        "status": row.get("status") or "unknown",
        "steps": steps,
        "novel_id": row.get("novel_id"),
        "task_id": row.get("task_id"),
        "error": row.get("error"),
        "created_at": row.get("created_at") or 0,
    }


async def _persist_pipeline(pipeline_id: str) -> None:
    info = _pipeline_store.get(pipeline_id)
    if not info:
        return
    await async_execute_query(
        """INSERT INTO generation_pipelines
           (id, novel_id, task_id, status, steps, error, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(id) DO UPDATE SET
             novel_id = excluded.novel_id,
             task_id = excluded.task_id,
             status = excluded.status,
             steps = excluded.steps,
             error = excluded.error,
             created_at = excluded.created_at,
             updated_at = CURRENT_TIMESTAMP""",
        (
            pipeline_id,
            info.get("novel_id"),
            info.get("task_id"),
            info.get("status", "unknown"),
            json.dumps(info.get("steps", []), ensure_ascii=False),
            info.get("error"),
            info.get("created_at", 0),
        ),
    )


async def _load_pipeline(pipeline_id: str) -> dict | None:
    if pipeline_id in _pipeline_store:
        return _pipeline_store[pipeline_id]
    row = await async_fetch_one(
        "SELECT * FROM generation_pipelines WHERE id = ?",
        (pipeline_id,),
    )
    info = _pipeline_row_to_info(row)
    if info:
        _pipeline_store[pipeline_id] = info
    return info


async def _set_pipeline_fields(pipeline_id: str, **fields) -> None:
    info = _pipeline_store.setdefault(pipeline_id, _default_pipeline_info())
    for key, value in fields.items():
        info[key] = value
    await _persist_pipeline(pipeline_id)


async def _append_pipeline_step(pipeline_id: str, step: dict) -> None:
    info = _pipeline_store.setdefault(pipeline_id, _default_pipeline_info())
    info.setdefault("steps", []).append(step)
    await _persist_pipeline(pipeline_id)


def _pipeline_has_step(info: dict, step_name: str) -> bool:
    return any(step.get("step") == step_name for step in info.get("steps", []))


def _pipeline_next_actions(status: str, novel_id: str | None) -> list[dict]:
    if status == "completed":
        actions = []
        self_check_action = _pipeline_self_check_action(novel_id)
        if self_check_action:
            actions.append(self_check_action)
        actions.extend([
            {
                "action": "publish_readiness",
                "method": "GET",
                "target": f"/api/novels/{novel_id}/publish-readiness",
                "description": "运行发布前硬性检查，确认完整度、质量门槛和规则审计结果。",
            },
            {
                "action": "export",
                "method": "GET",
                "target": f"/api/novels/{novel_id}/publish-export?format=txt",
                "description": "发布检查通过后导出 TXT；未通过时不会下载半成品。",
            },
        ])
        return actions
    if status == "completed_with_issues":
        return [
            {
                "action": "review_failed_chapters",
                "method": "GET",
                "target": f"/api/novels/health/{novel_id}",
                "description": "查看缺失或失败章节，修复后再运行发布检查。",
            },
            {
                "action": "resume_or_regenerate",
                "method": "POST",
                "target": "/api/generator/resume/{task_id}",
                "description": "如存在检查点，恢复生成；否则针对失败章节重新生成。",
            },
        ]
    if status in {"failed", "cancelled"}:
        return [
            {
                "action": "inspect_checkpoint",
                "method": "GET",
                "target": "/api/generator/checkpoints",
                "description": "检查是否有可恢复断点。",
            }
        ]
    return []


def _pipeline_self_check_action(novel_id: str | None) -> dict | None:
    if not novel_id:
        return None
    try:
        from web.api.services.chapter_self_check_plan import build_self_check_plan

        plan = build_self_check_plan(novel_id)
    except Exception as exc:
        logger.warning(f"生成后自检队列预览失败: {exc}")
        return None

    summary = plan.get("summary") or {}
    chapter_action_count = (
        int(summary.get("missing_count") or 0)
        + int(summary.get("invalid_count") or 0)
        + int(summary.get("low_score_count") or 0)
    )
    if chapter_action_count <= 0:
        return None

    return {
        "action": "self_check_queue",
        "method": "GET",
        "target": f"/api/chapters/self-check-queue/{novel_id}?action_type=all&limit=20",
        "description": "发布检查前预览生成后自检队列；这里只做 dry-run，真正执行仍需显式确认 LLM。",
        "summary": {
            "missing_count": int(summary.get("missing_count") or 0),
            "invalid_count": int(summary.get("invalid_count") or 0),
            "low_score_count": int(summary.get("low_score_count") or 0),
            "coverage_pct": float(summary.get("coverage_pct") or 0),
        },
    }


async def _sync_pipeline_with_generation_task(pipeline_id: str, info: dict, task_status: dict | None) -> dict | None:
    if not task_status:
        return None

    task_state = task_status.get("status")
    if task_state in {"completed", "completed_with_issues"}:
        failed_count = int(task_status.get("failed_chapters") or 0)
        status = "completed_with_issues" if task_state == "completed_with_issues" or failed_count else "completed"
        step_status = "warning" if failed_count else "done"
        if info.get("status") != status:
            if not _pipeline_has_step(info, "generation_complete"):
                await _append_pipeline_step(
                    pipeline_id,
                    {
                        "step": "generation_complete",
                        "status": step_status,
                        "completed_chapters": task_status.get("completed_chapters", 0),
                        "failed_chapters": failed_count,
                    },
                )
            await _set_pipeline_fields(pipeline_id, status=status, error=None)
    elif task_state in {"failed", "cancelled"} and info.get("status") != task_state:
        if not _pipeline_has_step(info, "generation_complete"):
            await _append_pipeline_step(
                pipeline_id,
                {
                    "step": "generation_complete",
                    "status": task_state,
                    "completed_chapters": task_status.get("completed_chapters", 0),
                    "failed_chapters": task_status.get("failed_chapters", 0),
                },
            )
        await _set_pipeline_fields(
            pipeline_id,
            status=task_state,
            error=task_status.get("error_message") or info.get("error"),
        )

    return await _load_pipeline(pipeline_id)


def _cleanup_pipeline_store():
    import time
    now = time.time()
    expired = [k for k, v in _pipeline_store.items()
               if now - v.get("created_at", 0) > _pipeline_max_age]
    for k in expired:
        del _pipeline_store[k]


@router.post("/one-click")
async def one_click_generate(request: OneClickRequest, background_tasks: BackgroundTasks):
    """
    一键全流程生成小说
    
    只需一个请求，系统自动完成：
    1. 创建小说（自动填充世界观模板）
    2. 创建角色（根据模板自动生成主角/反派/配角）
    3. 生成大纲（注入剧情结构+爽点节奏+写作风格）
    4. 保存大纲到数据库
    5. 启动章节生成引擎
    
    所有自定义选项均可选，不填则根据题材自动推荐。
    """
    try:
        pipeline_id = str(uuid.uuid4())
        _pipeline_store[pipeline_id] = _default_pipeline_info()
        await _persist_pipeline(pipeline_id)

        _cleanup_pipeline_store()

        detected_genre = detect_genre(request.genre)

        ws_template = WORLD_SETTING_TEMPLATES.get(detected_genre, {})
        world_setting = request.world_setting or ws_template.get("template", "")

        writing_style = request.writing_style
        if not writing_style:
            style_genre_map = {
                "玄幻": "热血爽文", "仙侠": "唯美文艺", "都市": "沉稳厚黑",
                "悬疑": "硬核写实", "言情": "唯美文艺", "末世": "暗黑压抑",
                "科幻": "硬核写实", "无限流": "热血爽文", "纪实": "纪实白描"
            }
            writing_style = style_genre_map.get(detected_genre, "热血爽文")

        plot_structure = request.plot_structure or ("七卷编年" if detected_genre == "纪实" else "三幕式")
        thrill_density = request.thrill_density or ("纪实舒缓" if detected_genre == "纪实" else "标准节奏")
        quality_threshold = request.quality_threshold or ("纪实严格" if detected_genre == "纪实" else "标准模式")

        variant_desc = ""
        if request.selected_variant:
            sv = request.selected_variant
            writing_style = sv.get("tone", writing_style)
            variant_desc = (
                f"\n\n【用户选择的创意方向】\n"
                f"- 方案名：{sv.get('variant_name', '')}\n"
                f"- 核心概念：{sv.get('core_concept', '')}\n"
                f"- 核心冲突：{sv.get('main_conflict', '')}\n"
                f"- 主角类型：{sv.get('protagonist_type', '')}\n"
                f"- 故事走向：{sv.get('story_arc', '')}\n"
                f"- 开篇钩子：{sv.get('hook', '')}\n"
                f"- 独特卖点：{sv.get('unique_element', '')}"
            )

        novel_id = str(uuid.uuid4())
        enhanced_description = request.description + variant_desc if variant_desc else request.description
        await async_execute_query(
            """INSERT INTO novels 
               (id, title, author, genre, description, target_chapters, chapter_length,
                writing_style, world_setting, plot_structure, thrill_density,
                quality_threshold, custom_rules)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (novel_id, request.title, request.author, request.genre, enhanced_description,
             request.total_chapters, request.chapter_length, writing_style, world_setting,
             plot_structure, thrill_density, quality_threshold, request.custom_rules)
        )
        await _set_pipeline_fields(pipeline_id, novel_id=novel_id)
        await _append_pipeline_step(pipeline_id, {
            "step": "create_novel", "status": "done",
            "novel_id": novel_id,
            "auto_filled": {
                "world_setting": bool(world_setting and not (hasattr(request, 'world_setting') and request.world_setting)),
                "writing_style": writing_style,
                "plot_structure": plot_structure,
                "thrill_density": thrill_density,
                "quality_threshold": quality_threshold
            }
        })
        await _set_pipeline_fields(pipeline_id, status="creating_characters")
        logger.info(f"[一键全流程] 步骤1完成: 小说创建 novel_id={novel_id}")

        default_templates = ["废柴逆袭", "腹黑反派", "忠诚伙伴"]
        template_keys = request.character_templates or default_templates
        char_names = request.character_names or []
        char_overrides = request.character_overrides or {}

        created_chars = []
        for i, tk in enumerate(template_keys):
            tpl = CHARACTER_TEMPLATES.get(tk)
            if not tpl:
                continue
            char_data = dict(tpl["template"])
            name = char_names[i] if i < len(char_names) else f"角色{i+1}"
            char_data["name"] = name
            char_data["role"] = tpl["role"]

            override_key = tk
            if override_key in char_overrides:
                for k, v in char_overrides[override_key].items():
                    if k in char_data:
                        char_data[k] = v

            char_id = str(uuid.uuid4())
            await async_execute_query(
                """INSERT INTO characters 
                   (id, novel_id, name, role, personality, background,
                    surface_goal, stage_goal, deep_obsession, arc_type,
                    speech_habits, speech_examples)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (char_id, novel_id, char_data["name"], char_data["role"],
                 char_data.get("personality", ""), char_data.get("background", ""),
                 char_data.get("surface_goal", ""), char_data.get("stage_goal", ""),
                 char_data.get("deep_obsession", ""), char_data.get("arc_type", ""),
                 char_data.get("speech_habits", ""), char_data.get("speech_examples", ""))
            )
            created_chars.append({"id": char_id, "name": name, "template": tk, "role": tpl["role"]})

        await _append_pipeline_step(pipeline_id, {
            "step": "create_characters", "status": "done",
            "characters": created_chars
        })
        await _set_pipeline_fields(pipeline_id, status="generating_outline")
        logger.info(f"[一键全流程] 步骤2完成: 角色创建 {len(created_chars)}个")

        background_tasks.add_task(
            _pipeline_generate_outline_and_start,
            pipeline_id, novel_id, request
        )

        return {
            "success": True,
            "data": {
                "pipeline_id": pipeline_id,
                "novel_id": novel_id,
                "message": "一键全流程已启动，后续步骤在后台执行",
                "completed_steps": ["create_novel", "create_characters"],
                "pending_steps": ["generate_outline", "save_outline", "start_generation"],
                "auto_config": {
                    "genre": detected_genre,
                    "writing_style": writing_style,
                    "plot_structure": plot_structure,
                    "thrill_density": thrill_density,
                    "quality_threshold": quality_threshold,
                    "world_setting_auto": bool(world_setting),
                    "characters_created": len(created_chars)
                }
            }
        }

    except Exception as e:
        logger.error(f"一键全流程启动失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="操作失败，请查看服务端日志")


async def _pipeline_generate_outline_and_start(
    pipeline_id: str, novel_id: str, request: OneClickRequest
):
    """后台执行：生成大纲 → 保存大纲 → 启动引擎"""
    try:
        await _set_pipeline_fields(pipeline_id, status="generating_outline")
        logger.info(f"[一键全流程] 步骤3: 生成大纲 novel_id={novel_id}")

        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
        characters = await async_fetch_all("SELECT * FROM characters WHERE novel_id = ?", (novel_id,))

        genre = novel.get('genre', '玄幻')
        genre_rules = get_genre_rules_block(genre)

        main_char, world_setting, structure_block, thrill_block, style_block, custom_block = _build_customization_blocks(
            novel, characters
        )

        prompt = OUTLINE_GENERATION_PROMPT.format(
            genre=genre,
            title=novel.get('title', '未命名'),
            theme=novel.get('description', '暂无'),
            world_setting=world_setting,
            main_character=main_char or '暂无主角设定',
            chapter_count=request.total_chapters,
            genre_rules_block=genre_rules
        )
        from web.api.services.chapter_outline_quality import (
            analyze_outline_text,
            outline_generation_requirements,
        )
        from web.api.services.chapter_result_contract import save_chapter_plan_contract_async

        prompt += "\n\n" + outline_generation_requirements()

        if structure_block or thrill_block or style_block or custom_block:
            prompt += "\n\n## 自定义配置（必须遵循）\n"
            prompt += structure_block + thrill_block + style_block + custom_block

        from llm_client import LLMClient
        llm = LLMClient()
        outline_text = await llm.async_generate_text(
                prompt=prompt,
                system_prompt="你是一位资深网文大纲策划师，擅长设计让读者欲罢不能的节奏和伏笔。严格按照用户选择的结构模板和节奏预设来设计大纲。输出简洁高效的大纲，每章只需标题+核心事件+钩子。",
                temperature=0.8,
                max_tokens=4000
            )

        if not outline_text:
            await _set_pipeline_fields(pipeline_id, status="failed", error="大纲生成返回为空")
            logger.error(f"[一键全流程] 大纲生成失败: 返回为空")
            return

        await _append_pipeline_step(pipeline_id, {
            "step": "generate_outline", "status": "done",
            "outline_length": len(outline_text)
        })
        await _set_pipeline_fields(pipeline_id, status="saving_outline")
        logger.info(f"[一键全流程] 步骤3完成: 大纲生成 {len(outline_text)}字")

        analysis = analyze_outline_text(
            outline_text,
            novel_id=novel_id,
            expected_chapters=request.total_chapters,
        )
        sections = analysis["sections"]
        outline_quality = analysis["report"]
        if not outline_quality.get("passed"):
            await _append_pipeline_step(pipeline_id, {
                "step": "outline_quality_gate",
                "status": "blocked",
                "outline_quality": outline_quality,
            })
            await _set_pipeline_fields(
                pipeline_id,
                status="failed",
                error="大纲质量闸门阻断：逐章细纲缺少写前契约核心字段",
            )
            logger.error("[一键全流程] 大纲质量闸门阻断")
            return

        saved = 0
        for section in sections:
            ch_num = int(section["chapter_number"])
            ch_title = str(section["title"]).strip()[:100]
            ch_outline = str(section["outline"]).strip()
            existing = await async_fetch_one(
                "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, ch_num)
            )
            if existing:
                await async_execute_query(
                    "UPDATE chapter_outlines SET title = ?, outline = ? WHERE novel_id = ? AND chapter_number = ?",
                    (ch_title, ch_outline, novel_id, ch_num)
                )
            else:
                outline_id = str(uuid.uuid4())
                await async_execute_query(
                    "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
                    (outline_id, novel_id, ch_num, ch_title, ch_outline)
                )
            await save_chapter_plan_contract_async(
                novel_id=novel_id,
                chapter_number=ch_num,
                title=ch_title,
                outline_text=ch_outline,
            )
            saved += 1

        await _append_pipeline_step(pipeline_id, {
            "step": "save_outline", "status": "done",
            "saved_chapters": saved,
            "outline_quality": outline_quality,
        })
        await _set_pipeline_fields(pipeline_id, status="starting_generation")
        logger.info(f"[一键全流程] 步骤4完成: 大纲保存 {saved}章")

        scale = None
        if request.scale:
            try:
                scale = NovelScale(request.scale)
            except ValueError:
                pass

        sequential = request.sequential_generation
        if sequential is None:
            sequential = request.total_chapters > 50 or (scale is not None and scale in [NovelScale.LONG_NOVEL, NovelScale.EPIC])

        config = GenerationConfig(
            novel_id=novel_id,
            total_chapters=request.total_chapters,
            chapter_length=request.chapter_length,
            creativity=request.creativity,
            max_concurrent=request.max_concurrent,
            enable_quality_check=request.enable_quality_check,
            auto_retry=request.auto_retry,
            max_retries=request.max_retries,
            api_rate_limit=request.api_rate_limit,
            scale=scale,
            sequential_generation=sequential,
            context_window=request.context_window,
            enable_volume_summary=request.enable_volume_summary,
            chapter_timeout_seconds=request.chapter_timeout_seconds
        )

        task_id = await task_manager.start_full_novel_generation(config)

        await _append_pipeline_step(pipeline_id, {
            "step": "start_generation", "status": "done",
            "task_id": task_id
        })
        await _set_pipeline_fields(pipeline_id, task_id=task_id, status="generating")
        logger.info(f"[一键全流程] 步骤5完成: 引擎启动 task_id={task_id}")

    except Exception as e:
        await _set_pipeline_fields(pipeline_id, status="failed", error=str(e))
        logger.error(f"[一键全流程] 后台步骤失败: {e}", exc_info=True)


@router.get("/pipeline/{pipeline_id}")
async def get_pipeline_status(pipeline_id: str):
    """查询一键全流程进度"""
    info = await _load_pipeline(pipeline_id)
    if not info:
        raise HTTPException(status_code=404, detail="流水线不存在")

    task_status = None
    if info.get("task_id"):
        task_status = await task_manager.get_task_status(info["task_id"])
        synced = await _sync_pipeline_with_generation_task(pipeline_id, info, task_status)
        if synced:
            info = synced

    result = {
        "pipeline_id": pipeline_id,
        "status": info["status"],
        "novel_id": info["novel_id"],
        "steps": info["steps"],
        "error": info.get("error"),
        "next_actions": _pipeline_next_actions(info["status"], info["novel_id"]),
    }

    if task_status:
        result["generation_progress"] = task_status

    return {"success": True, "data": result}


class TKGExtractRequest(BaseModel):
    novel_id: str
    chapter_number: int


@router.get("/tkg/statistics/{novel_id}")
async def get_tkg_statistics(novel_id: str):
    try:
        from web.api.services.memory_system import NovelMemorySystem
        memory = NovelMemorySystem(novel_id)
        stats = memory.get_tkg_statistics()
        return {"success": True, "data": stats}
    except Exception as e:
        logger.error(f"获取知识图谱统计失败: {e}")
        raise HTTPException(status_code=500, detail="获取知识图谱统计失败")


@router.get("/tkg/conflicts/{novel_id}")
async def get_tkg_conflicts(novel_id: str):
    try:
        from web.api.services.memory_system import NovelMemorySystem
        memory = NovelMemorySystem(novel_id)
        conflicts = memory.get_tkg_conflicts()
        return {"success": True, "data": {"conflicts": conflicts, "count": len(conflicts)}}
    except Exception as e:
        logger.error(f"获取知识图谱冲突失败: {e}")
        raise HTTPException(status_code=500, detail="获取知识图谱冲突失败")


@router.get("/tkg/visualization/{novel_id}")
async def get_tkg_visualization(novel_id: str):
    try:
        from web.api.services.memory_system import NovelMemorySystem
        memory = NovelMemorySystem(novel_id)
        viz = memory.get_tkg_visualization()
        return {"success": True, "data": viz}
    except Exception as e:
        logger.error(f"获取知识图谱可视化失败: {e}")
        raise HTTPException(status_code=500, detail="获取知识图谱可视化失败")


@router.post("/tkg/extract")
async def tkg_extract_from_chapter(request: TKGExtractRequest):
    try:
        from web.api.services.temporal_knowledge_graph import (
            TemporalKnowledgeGraph, extract_tkg_from_chapter, ensure_tkg_table
        )
        from llm_client import get_router

        ensure_tkg_table()

        chapter = await async_fetch_one(
            "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (request.novel_id, request.chapter_number)
        )
        if not chapter or not chapter.get('content'):
            raise HTTPException(status_code=404, detail="章节不存在")

        llm_router = get_router()
        new_edges = await extract_tkg_from_chapter(
            chapter['content'], request.chapter_number, request.novel_id,
            llm_client=llm_router.get_client("monitoring")
        )

        tkg = TemporalKnowledgeGraph(request.novel_id)
        added = tkg.add_edges_batch(new_edges, request.chapter_number)

        return {"success": True, "data": {"extracted": len(new_edges), "added": added}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"提取知识图谱失败: {e}")
        raise HTTPException(status_code=500, detail="提取知识图谱失败")


@router.get("/tkg/causal-chain/{novel_id}")
async def get_causal_chain(novel_id: str, event: str, max_depth: int = 5):
    try:
        from web.api.services.temporal_knowledge_graph import (
            TemporalKnowledgeGraph, ensure_tkg_table
        )
        ensure_tkg_table()

        tkg = TemporalKnowledgeGraph(novel_id)
        chain = tkg.get_causal_chain(event, max_depth=max_depth)
        return {"success": True, "data": {"event": event, "chain": chain}}
    except Exception as e:
        logger.error(f"获取因果链失败: {e}")
        raise HTTPException(status_code=500, detail="获取因果链失败")


@router.get("/tkg/foreshadow-chain/{novel_id}")
async def get_foreshadow_chain(novel_id: str, event: str):
    try:
        from web.api.services.temporal_knowledge_graph import (
            TemporalKnowledgeGraph, ensure_tkg_table
        )
        ensure_tkg_table()

        tkg = TemporalKnowledgeGraph(novel_id)
        result = tkg.get_foreshadow_chain(event)
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"获取伏笔链失败: {e}")
        raise HTTPException(status_code=500, detail="获取伏笔链失败")


class DirectorExpandRequest(BaseModel):
    user_input: str
    input_type: Optional[str] = None
    novel_id: Optional[str] = None
    chapter_number: Optional[int] = 0
    genre: Optional[str] = ""
    context: Optional[str] = ""


@router.post("/director/expand")
async def director_expand(request: DirectorExpandRequest):
    from web.api.services.director_mode import DirectorModeEngine
    from llm_client import get_router

    llm_router = get_router()
    engine = DirectorModeEngine(llm_client=llm_router.get_client("chapter_generation"))

    if request.novel_id:
        result = await engine.expand_with_context(
            user_input=request.user_input,
            novel_id=request.novel_id,
            chapter_number=request.chapter_number or 0,
            input_type=request.input_type,
        )
    else:
        result = await engine.expand(
            user_input=request.user_input,
            input_type=request.input_type,
            genre=request.genre or "",
            context=request.context or "",
        )

    if result.get("success"):
        return {"success": True, "data": result}
    else:
        raise HTTPException(status_code=500, detail=result.get("error", "扩展失败"))


@router.post("/director/classify")
async def director_classify(request: DirectorExpandRequest):
    try:
        from web.api.services.director_mode import DirectorModeEngine

        engine = DirectorModeEngine()
        result = engine.classify_input(request.user_input)
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"导演模式分类失败: {e}")
        raise HTTPException(status_code=500, detail="导演模式分类失败")


@router.get("/director/input-types")
async def director_input_types():
    try:
        from web.api.services.director_mode import DirectorModeEngine

        engine = DirectorModeEngine()
        types = engine.get_input_types()
        return {"success": True, "data": types}
    except Exception as e:
        logger.error(f"获取输入类型失败: {e}")
        raise HTTPException(status_code=500, detail="获取输入类型失败")


@router.get("/director/suggestions")
async def director_suggestions(genre: str = ""):
    try:
        from web.api.services.director_mode import DirectorModeEngine

        engine = DirectorModeEngine()
        suggestions = engine.get_suggestions(genre=genre)
        return {"success": True, "data": suggestions}
    except Exception as e:
        logger.error(f"获取导演建议失败: {e}")
        raise HTTPException(status_code=500, detail="获取导演建议失败")


class ChecklistRequest(BaseModel):
    novel_id: str
    chapter_number: int
    use_ai: bool = False


class ChecklistCheckRequest(BaseModel):
    novel_id: str
    chapter_number: int
    checklist: Optional[List[Dict]] = None


@router.post("/checklist/generate")
async def generate_checklist(request: ChecklistRequest):
    try:
        from web.api.services.writing_checklist import WritingChecklist
        from web.api.services.memory_system import NovelMemorySystem
        from web.database import fetch_one

        novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (request.novel_id,))
        genre = novel.get("genre", "") if novel else ""

        outline = await async_fetch_one(
            "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
            (request.novel_id, request.chapter_number)
        )

        memory = NovelMemorySystem(request.novel_id)
        truth_files = memory.get_all_truth_files()

        if request.use_ai:
            from llm_client import get_router
            llm_router = get_router()
            engine = WritingChecklist(llm_client=llm_router.get_client("monitoring"))
            outline_text = outline.get("outline", "") if outline else ""
            checklist = await engine.ai_generate_checklist(
                request.chapter_number, genre=genre,
                outline_text=outline_text, truth_files=truth_files
            )
        else:
            engine = WritingChecklist()
            checklist = engine.generate_chapter_checklist(
                request.chapter_number, genre=genre, truth_files=truth_files
            )

        return {"success": True, "data": {"checklist": checklist}}
    except Exception as e:
        logger.error(f"生成写作清单失败: {e}")
        raise HTTPException(status_code=500, detail="生成写作清单失败")


@router.post("/checklist/check")
async def check_checklist(request: ChecklistCheckRequest):
    try:
        from web.api.services.writing_checklist import WritingChecklist
        from web.database import fetch_one

        chapter = await async_fetch_one(
            "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (request.novel_id, request.chapter_number)
        )
        if not chapter or not chapter.get("content"):
            raise HTTPException(status_code=404, detail="章节不存在")

        engine = WritingChecklist()

        if request.checklist:
            checked = engine.check_completed(chapter["content"], request.checklist)
        else:
            novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (request.novel_id,))
            genre = novel.get("genre", "") if novel else ""
            from web.api.services.memory_system import NovelMemorySystem
            memory = NovelMemorySystem(request.novel_id)
            truth_files = memory.get_all_truth_files()
            checklist = engine.generate_chapter_checklist(
                request.chapter_number, genre=genre, truth_files=truth_files
            )
            checked = engine.check_completed(chapter["content"], checklist)

        report = engine.get_completion_report(checked)

        return {"success": True, "data": {"checklist": checked, "report": report}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"检查写作清单失败: {e}")
        raise HTTPException(status_code=500, detail="检查写作清单失败")


class RoughOutlineRequest(BaseModel):
    seed_concept: str
    genre: str = "玄幻"
    total_chapters: int = 50
    protagonist: str = ""
    world_setting: str = ""


class StageOutlineRequest(BaseModel):
    novel_id: str
    volume_number: int
    genre: str = ""


class ChapterBeatsRequest(BaseModel):
    novel_id: str
    chapter_number: int
    genre: str = ""


class OutlineAdaptationRequest(BaseModel):
    novel_id: str
    chapter_number: int


@router.post("/outline/generate-rough")
async def generate_rough_outline(request: RoughOutlineRequest):
    try:
        from web.api.services.dynamic_outline import DynamicOutlineManager
        from llm_client import get_router
        router = get_router()
        mgr = DynamicOutlineManager(llm_client=router.get_client("chapter_generation"))
        result = await mgr.generate_rough_outline(
            seed_concept=request.seed_concept,
            genre=request.genre,
            total_chapters=request.total_chapters,
            protagonist=request.protagonist,
            world_setting=request.world_setting
        )
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"生成粗略大纲失败: {e}")
        raise HTTPException(status_code=500, detail="生成粗略大纲失败")


@router.post("/outline/expand-stage")
async def expand_stage_outline(request: StageOutlineRequest):
    try:
        from web.api.services.dynamic_outline import DynamicOutlineManager
        from web.database import fetch_one, fetch_all
        from llm_client import get_router

        novel = await async_fetch_one("SELECT genre, outline FROM novels WHERE id = ?", (request.novel_id,))
        if not novel:
            raise HTTPException(status_code=404, detail="小说不存在")

        genre = request.genre or novel.get('genre', '玄幻')
        rough_outline = {}
        if novel.get('outline'):
            try:
                rough_outline = json.loads(novel['outline'])
            except (json.JSONDecodeError, TypeError):
                rough_outline = {}

        chapters = await async_fetch_all(
            "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
            (request.novel_id,)
        )
        written = [{"chapter_number": c['chapter_number'], "title": c['title'],
                    "summary": c.get('content', '')[:100]} for c in chapters] if chapters else []

        llm_router = get_router()
        mgr = DynamicOutlineManager(llm_client=llm_router.get_client("chapter_generation"))
        result = await mgr.expand_stage_outline(
            volume_number=request.volume_number,
            rough_outline=rough_outline,
            written_chapters=written,
            genre=genre
        )
        return {"success": True, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"扩展阶段大纲失败: {e}")
        raise HTTPException(status_code=500, detail="扩展阶段大纲失败")


@router.post("/outline/chapter-beats")
async def generate_chapter_beats(request: ChapterBeatsRequest):
    try:
        from web.api.services.dynamic_outline import DynamicOutlineManager
        from web.database import fetch_one
        from llm_client import get_router

        novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (request.novel_id,))
        genre = request.genre or (novel.get('genre', '') if novel else '')

        prev_ch = await async_fetch_one(
            "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (request.novel_id, request.chapter_number - 1)
        )
        prev_summary = prev_ch.get('content', '')[:200] if prev_ch and prev_ch.get('content') else ""

        llm_router = get_router()
        mgr = DynamicOutlineManager(llm_client=llm_router.get_client("chapter_generation"))
        result = await mgr.generate_chapter_beats(
            chapter_number=request.chapter_number,
            stage_outline={"chapters": [{"chapter_number": request.chapter_number}]},
            prev_chapter_summary=prev_summary,
            genre=genre
        )
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"生成章节节拍失败: {e}")
        raise HTTPException(status_code=500, detail="生成章节节拍失败")


@router.post("/outline/check-adaptation")
async def check_outline_adaptation(request: OutlineAdaptationRequest):
    try:
        from web.api.services.dynamic_outline import DynamicOutlineManager
        from web.database import fetch_one
        from llm_client import get_router

        chapter = await async_fetch_one(
            "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (request.novel_id, request.chapter_number)
        )
        if not chapter or not chapter.get('content'):
            raise HTTPException(status_code=404, detail="章节不存在")

        llm_router = get_router()
        mgr = DynamicOutlineManager(llm_client=llm_router.get_client("monitoring"))
        result = await mgr.check_outline_adaptation(
            chapter_number=request.chapter_number,
            written_content=chapter['content'],
            stage_outline={"chapters": []},
            rough_outline={}
        )
        return {"success": True, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"检查大纲适配失败: {e}")
        raise HTTPException(status_code=500, detail="检查大纲适配失败")


@router.get("/lifecycle/{novel_id}/{chapter_number}")
async def get_chapter_lifecycle(novel_id: str, chapter_number: int):
    from web.api.services.chapter_task_registry import ChapterTaskRegistry
    task_id = ChapterTaskRegistry.make_task_id(novel_id, chapter_number)
    engine = task_manager.get_engine(task_id)
    if engine is None:
        lifecycle = task_manager.get_latest_lifecycle(novel_id, chapter_number)
        if lifecycle:
            return {"success": True, "data": lifecycle}
        raise HTTPException(status_code=404, detail="未找到该章节的生命周期记录")
    lifecycle = engine.get_lifecycle(task_id)
    if lifecycle:
        return {"success": True, "data": lifecycle}
    raise HTTPException(status_code=404, detail="该章节尚未生成生命周期记录")


@router.get("/tasks/{task_id}/phase-overview")
async def get_task_phase_overview(task_id: str):
    """获取生成任务的阶段概览 — 六阶段时间线 + 失败原因"""
    overview = await task_manager.get_phase_overview(task_id)
    if overview is None:
        raise HTTPException(status_code=404, detail="任务不存在或进度不可用")
    return {"success": True, "data": overview}


# ====== 批次生成 API (M144) ======

BATCH_MAX_ITEMS = 5
BATCH_MAX_TOTAL_CHAPTERS = 500
BATCH_MAX_ESTIMATED_TOKENS = 3_600_000
BATCH_LARGE_CHAPTER_THRESHOLD = 20
BATCH_LARGE_TOKEN_THRESHOLD = 60_000
BATCH_MIN_CHAPTERS = 1
BATCH_MAX_CHAPTERS_PER_ITEM = 500
BATCH_MIN_CHAPTER_LENGTH = 500
BATCH_MAX_CHAPTER_LENGTH = 8000
BATCH_MIN_TIMEOUT_SECONDS = 60
BATCH_MAX_TIMEOUT_SECONDS = 3600
BATCH_MIN_CHECKPOINT_INTERVAL = 1
BATCH_MAX_CHECKPOINT_INTERVAL = 50
BATCH_MIN_RUNTIME_INTEGRITY_CHECK_INTERVAL = 1
BATCH_MAX_RUNTIME_INTEGRITY_CHECK_INTERVAL = 50
BATCH_EXPORT_FORMATS = {"txt", "markdown", "json"}


class CreateBatchRequest(BaseModel):
    name: str = ""
    concurrency: int = 1
    items: list[dict] = Field(default_factory=list)
    confirm_large_batch: bool = False
    dry_run: bool = False


class BatchItemConfig(BaseModel):
    novel_id: str
    total_chapters: int = 10
    chapter_length: int = 3000
    checkpoint_interval: int = 1
    runtime_integrity_check_interval: int = 1
    chapter_timeout_seconds: int = 600
    scale: str = "medium"


class CleanupBatchesRequest(BaseModel):
    keep_latest_terminal: int = 20


def _safe_int(
    value: Any,
    default: int,
    *,
    min_value: int | None = None,
    max_value: int | None = None,
) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = int(default)
    if min_value is not None:
        parsed = max(min_value, parsed)
    if max_value is not None:
        parsed = min(max_value, parsed)
    return parsed


def _safe_scale(value: Any) -> str:
    scale = str(value or "medium").strip()
    scale = re.sub(r"[^a-zA-Z0-9_-]", "", scale)
    return (scale or "medium")[:40]


async def _normalize_batch_items(raw_items: list[dict]) -> list[dict[str, Any]]:
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("请至少选择一部小说")

    normalized: list[dict[str, Any]] = []
    invalid_items: list[str] = []

    for idx, item_data in enumerate(raw_items):
        if not isinstance(item_data, dict):
            invalid_items.append(f"第{idx + 1}项格式无效")
            continue

        novel_id = str(item_data.get("novel_id", "") or "").strip()
        if not novel_id:
            invalid_items.append(f"第{idx + 1}项缺少 novel_id")
            continue

        novel = await async_fetch_one("SELECT id FROM novels WHERE id = ?", (novel_id,))
        if not novel:
            invalid_items.append(novel_id)
            continue

        total_chapters = _safe_int(
            item_data.get("total_chapters", 10),
            10,
            min_value=BATCH_MIN_CHAPTERS,
            max_value=BATCH_MAX_CHAPTERS_PER_ITEM,
        )
        chapter_length = _safe_int(
            item_data.get("chapter_length", 3000),
            3000,
            min_value=BATCH_MIN_CHAPTER_LENGTH,
            max_value=BATCH_MAX_CHAPTER_LENGTH,
        )
        checkpoint_interval = _safe_int(
            item_data.get("checkpoint_interval", 1),
            1,
            min_value=BATCH_MIN_CHECKPOINT_INTERVAL,
            max_value=BATCH_MAX_CHECKPOINT_INTERVAL,
        )
        runtime_integrity_check_interval = _safe_int(
            item_data.get("runtime_integrity_check_interval", 1),
            1,
            min_value=BATCH_MIN_RUNTIME_INTEGRITY_CHECK_INTERVAL,
            max_value=BATCH_MAX_RUNTIME_INTEGRITY_CHECK_INTERVAL,
        )
        chapter_timeout_seconds = _safe_int(
            item_data.get("chapter_timeout_seconds", 600),
            600,
            min_value=BATCH_MIN_TIMEOUT_SECONDS,
            max_value=BATCH_MAX_TIMEOUT_SECONDS,
        )

        normalized.append({
            "novel_id": novel_id,
            "config": {
                "total_chapters": total_chapters,
                "chapter_length": chapter_length,
                "checkpoint_interval": checkpoint_interval,
                "runtime_integrity_check_interval": runtime_integrity_check_interval,
                "chapter_timeout_seconds": chapter_timeout_seconds,
                "scale": _safe_scale(item_data.get("scale", "medium")),
            },
        })

    if invalid_items:
        preview = ", ".join(invalid_items[:5])
        suffix = "..." if len(invalid_items) > 5 else ""
        raise ValueError(f"批次包含不可用小说: {preview}{suffix}")
    if not normalized:
        raise ValueError("没有可创建的小说条目")
    return normalized


def _estimate_batch_plan(items: list[dict[str, Any]]) -> dict[str, Any]:
    total_chapters = 0
    estimated_words = 0

    for item in items:
        cfg = item.get("config", {})
        chapters = _safe_int(cfg.get("total_chapters", 10), 10, min_value=1)
        chapter_length = _safe_int(cfg.get("chapter_length", 3000), 3000, min_value=1)
        total_chapters += chapters
        estimated_words += chapters * chapter_length

    estimated_tokens = int(round(estimated_words * 1.8))
    item_count = len(items)
    writing_calls = total_chapters
    monitoring_calls = item_count
    total_calls = writing_calls + monitoring_calls
    warnings: list[str] = []
    hard_violations: list[str] = []

    if item_count > BATCH_MAX_ITEMS:
        hard_violations.append(f"作品数 {item_count} 超过上限 {BATCH_MAX_ITEMS}")
    if total_chapters > BATCH_MAX_TOTAL_CHAPTERS:
        hard_violations.append(f"预计章节数 {total_chapters} 超过上限 {BATCH_MAX_TOTAL_CHAPTERS}")
    if estimated_tokens > BATCH_MAX_ESTIMATED_TOKENS:
        hard_violations.append(
            f"估算 token {estimated_tokens} 超过上限 {BATCH_MAX_ESTIMATED_TOKENS}"
        )

    large_reasons: list[str] = []
    if total_chapters > BATCH_LARGE_CHAPTER_THRESHOLD:
        large_reasons.append(f"预计章节数超过 {BATCH_LARGE_CHAPTER_THRESHOLD}")
    if estimated_tokens > BATCH_LARGE_TOKEN_THRESHOLD:
        large_reasons.append(f"估算 token 超过 {BATCH_LARGE_TOKEN_THRESHOLD}")
    if large_reasons:
        warnings.append("批次规模较大，创建前需要显式确认: " + "；".join(large_reasons))
    warnings.extend(hard_violations)

    return {
        "item_count": item_count,
        "total_chapters": total_chapters,
        "estimated_words": estimated_words,
        "estimated_tokens": estimated_tokens,
        "estimated_writing_calls": writing_calls,
        "estimated_monitoring_calls": monitoring_calls,
        "estimated_total_calls": total_calls,
        "requires_confirmation": bool(large_reasons),
        "limit_exceeded": bool(hard_violations),
        "warnings": warnings,
        "limits": {
            "max_items": BATCH_MAX_ITEMS,
            "max_total_chapters": BATCH_MAX_TOTAL_CHAPTERS,
            "max_estimated_tokens": BATCH_MAX_ESTIMATED_TOKENS,
            "large_chapter_threshold": BATCH_LARGE_CHAPTER_THRESHOLD,
            "large_token_threshold": BATCH_LARGE_TOKEN_THRESHOLD,
            "max_chapters_per_item": BATCH_MAX_CHAPTERS_PER_ITEM,
            "chapter_length_range": [BATCH_MIN_CHAPTER_LENGTH, BATCH_MAX_CHAPTER_LENGTH],
        },
    }


def _raise_batch_guardrail_error(
    message: str,
    estimate: dict[str, Any],
) -> None:
    raise HTTPException(
        status_code=400,
        detail={
            "message": message,
            "cost_estimate": estimate,
        },
    )


def _enforce_batch_guardrails(
    estimate: dict[str, Any],
    *,
    confirm_large_batch: bool,
    preflight: dict[str, Any] | None = None,
) -> None:
    if preflight and not preflight.get("passed", False):
        raise HTTPException(
            status_code=400,
            detail={
                "message": "批次本地预检未通过，请先修复后再创建",
                "cost_estimate": estimate,
                "preflight": preflight,
            },
        )
    if estimate.get("limit_exceeded"):
        _raise_batch_guardrail_error("批次超过安全上限，请拆分后再创建", estimate)
    if estimate.get("requires_confirmation") and not confirm_large_batch:
        _raise_batch_guardrail_error("批次规模较大，请确认后再创建", estimate)


def _build_batch_preflight() -> dict[str, Any]:
    from web.api.services.long_chain_regression import run_long_chain_regression_suite

    long_chain = run_long_chain_regression_suite()
    passed = bool(long_chain.get("passed"))
    return {
        "passed": passed,
        "llm_calls": False,
        "content_included": False,
        "secret_values_exposed": False,
        "long_chain_regression": {
            "status": "ready" if passed else "blocked",
            "passed": passed,
            "summary": dict(long_chain.get("summary") or {}),
            "failed_cases": [
                {
                    "case_id": case.get("case_id") or "",
                    "observed_codes": list(case.get("observed_codes") or []),
                    "missing_expected_codes": list(case.get("missing_expected_codes") or []),
                }
                for case in list(long_chain.get("cases") or [])
                if not case.get("expectation_met")
            ][:5],
        },
    }


def _batch_export_target(novel_id: str, export_format: str) -> str:
    return f"/api/novels/{novel_id}/publish-export?format={export_format}"


def _batch_export_reason(item: dict[str, Any]) -> str:
    status = item.get("status") or ""
    export_status = item.get("export_status") or ""
    if status == "failed":
        return "generation_failed"
    if status == "cancelled":
        return "generation_cancelled"
    if export_status == "blocked":
        return "publish_blocked"
    if export_status == "warnings":
        return "publish_warnings"
    if export_status == "ready":
        return "ready"
    if status not in {"completed", "completed_with_issues"}:
        return "generation_not_finished"
    return "publish_status_unknown"


def _batch_export_action(reason: str) -> str:
    actions = {
        "ready": "download_export",
        "publish_warnings": "inspect_publish_warnings",
        "publish_blocked": "fix_publish_blockers",
        "generation_failed": "retry_failed_item",
        "generation_cancelled": "restart_or_retry_batch",
        "generation_not_finished": "wait_for_completion",
        "publish_status_unknown": "rerun_publish_readiness",
    }
    return actions.get(reason, "inspect_item")


def _build_batch_export_summary(
    batch: dict[str, Any],
    items: list[dict[str, Any]],
    *,
    export_format: str = "txt",
) -> dict[str, Any]:
    if export_format not in BATCH_EXPORT_FORMATS:
        raise ValueError("format 必须是 txt/markdown/json")

    export_items: list[dict[str, Any]] = []
    exportable_count = 0
    warning_count = 0
    blocked_count = 0
    failed_count = 0

    for item in items:
        status = item.get("status") or ""
        export_status = item.get("export_status") or ""
        reason = _batch_export_reason(item)
        is_exportable = status in {"completed", "completed_with_issues"} and export_status == "ready"
        if is_exportable:
            exportable_count += 1
        if export_status == "warnings":
            warning_count += 1
        if export_status == "blocked":
            blocked_count += 1
        if status == "failed":
            failed_count += 1

        novel_id = str(item.get("novel_id") or "")
        export_items.append({
            "item_id": item.get("item_id") or "",
            "novel_id": novel_id,
            "status": status,
            "export_status": export_status,
            "publish_readiness_score": item.get("publish_readiness_score"),
            "exportable": is_exportable,
            "export_target": _batch_export_target(novel_id, export_format) if is_exportable else None,
            "reason": reason,
            "recommended_action": _batch_export_action(reason),
        })

    next_actions: list[dict[str, Any]] = []
    ready_targets = [
        item["export_target"] for item in export_items
        if item.get("export_target")
    ]
    if ready_targets:
        next_actions.append({
            "action": "download_ready_exports",
            "label": f"下载可发布导出 ({len(ready_targets)})",
            "method": "GET",
            "targets": ready_targets,
        })
    if blocked_count:
        next_actions.append({
            "action": "inspect_blockers",
            "label": f"检查发布阻断 ({blocked_count})",
        })
    if warning_count:
        next_actions.append({
            "action": "inspect_warnings",
            "label": f"复核发布警告 ({warning_count})",
        })
    if failed_count:
        next_actions.append({
            "action": "retry_failed",
            "label": f"重试失败作品 ({failed_count})",
            "method": "POST",
            "target": f"/api/generator/batches/{batch['batch_id']}/retry-failed",
        })

    return {
        "batch_id": batch["batch_id"],
        "batch_status": batch["status"],
        "format": export_format,
        "exportable_count": exportable_count,
        "blocked_count": blocked_count,
        "warning_count": warning_count,
        "failed_count": failed_count,
        "items": export_items,
        "next_actions": next_actions,
        "content_included": False,
        "secret_values_exposed": False,
    }


def _safe_float_ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def _build_batch_cost_report(batch: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    estimate = batch.get("cost_estimate") or (batch.get("metadata") or {}).get("cost_estimate") or {}
    estimated_total_chapters = int(estimate.get("total_chapters") or 0)
    estimated_total_calls = int(estimate.get("estimated_total_calls") or 0)

    completed_chapters = sum(int(item.get("completed_chapter_count") or 0) for item in items)
    failed_chapters = sum(int(item.get("failed_chapter_count") or 0) for item in items)
    completed_items = sum(1 for item in items if item.get("status") in {"completed", "completed_with_issues"})
    failed_items = sum(1 for item in items if item.get("status") == "failed")

    actual_total_chapters = completed_chapters + failed_chapters
    recommendations: list[str] = []
    if failed_items or failed_chapters:
        recommendations.append("retry_failed_items")
    if estimated_total_chapters and actual_total_chapters < estimated_total_chapters:
        recommendations.append("check_unfinished_items")
    if not recommendations:
        recommendations.append("review_publish_exports")

    return {
        "batch_id": batch["batch_id"],
        "batch_status": batch["status"],
        "estimate": estimate,
        "actual": {
            "item_count": len(items),
            "completed_items": completed_items,
            "failed_items": failed_items,
            "completed_chapters": completed_chapters,
            "failed_chapters": failed_chapters,
            "observed_total_chapters": actual_total_chapters,
            "estimated_total_calls": estimated_total_calls,
        },
        "variance": {
            "chapter_completion_rate": _safe_float_ratio(completed_chapters, estimated_total_chapters),
            "failed_chapter_rate": _safe_float_ratio(failed_chapters, max(actual_total_chapters, estimated_total_chapters)),
            "completion_delta_chapters": completed_chapters - estimated_total_chapters,
        },
        "recommendations": recommendations,
        "content_included": False,
        "secret_values_exposed": False,
    }


@router.post("/batches/estimate")
async def estimate_batch(request: CreateBatchRequest):
    try:
        normalized_items = await _normalize_batch_items(request.items)
        estimate = _estimate_batch_plan(normalized_items)
        preflight = _build_batch_preflight()
        return {"success": True, "data": {"cost_estimate": estimate, "preflight": preflight}}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"估算批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="估算批次失败")


@router.post("/batches")
async def create_batch(request: CreateBatchRequest):
    try:
        normalized_items = await _normalize_batch_items(request.items)
        estimate = _estimate_batch_plan(normalized_items)
        preflight = _build_batch_preflight()
        if request.dry_run:
            return {
                "success": True,
                "data": {"dry_run": True, "cost_estimate": estimate, "preflight": preflight},
            }
        _enforce_batch_guardrails(
            estimate,
            confirm_large_batch=bool(request.confirm_large_batch),
            preflight=preflight,
        )

        store = GenerationBatchStore()
        batch = store.create_batch(
            request.name,
            concurrency=request.concurrency,
            metadata={
                "cost_estimate": estimate,
                "preflight": preflight,
                "guardrails": {
                    "confirmed_large_batch": bool(request.confirm_large_batch),
                },
            },
        )
        for idx, item_data in enumerate(normalized_items):
            store.add_item(
                batch["batch_id"],
                item_data["novel_id"],
                order_index=idx,
                config=item_data["config"],
            )
        executor = get_batch_executor()
        batch_status = await executor.get_batch_status(batch["batch_id"])
        if batch_status is not None:
            batch_status["cost_estimate"] = estimate
        return {
            "success": True,
            "data": batch_status,
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"创建批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="创建批次失败")


@router.get("/batches")
async def list_batches(status: Optional[str] = None, limit: int = 50):
    try:
        store = GenerationBatchStore()
        batches = store.list_batches(status=status, limit=limit)
        return {"success": True, "data": batches}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"列出批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="列出批次失败")


@router.post("/batches/cleanup")
async def cleanup_batches(request: CleanupBatchesRequest):
    try:
        store = GenerationBatchStore()
        result = store.cleanup_terminal_batches(keep_latest=request.keep_latest_terminal)
        return {"success": True, "data": result}
    except Exception as e:
        logger.error(f"cleanup generation batches failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="cleanup generation batches failed")


@router.delete("/batches/{batch_id}")
async def delete_batch(batch_id: str):
    try:
        store = GenerationBatchStore()
        deleted = store.delete_batch(batch_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="batch not found")
        return {"success": True, "data": {"deleted": True, "batch_id": batch_id}}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"delete generation batch failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="delete generation batch failed")


@router.get("/batches/{batch_id}")
async def get_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.get_batch_status(batch_id)
        if batch is None:
            raise HTTPException(status_code=404, detail="批次不存在")
        return {"success": True, "data": batch}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取批次失败")


@router.post("/batches/{batch_id}/start")
async def start_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.start_batch(batch_id)
        return {"success": True, "data": batch}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"启动批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="启动批次失败")


@router.post("/batches/{batch_id}/pause")
async def pause_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.pause_batch(batch_id)
        return {"success": True, "data": batch}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"暂停批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="暂停批次失败")


@router.post("/batches/{batch_id}/resume")
async def resume_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.resume_batch(batch_id)
        return {"success": True, "data": batch}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"恢复批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="恢复批次失败")


@router.post("/batches/{batch_id}/cancel")
async def cancel_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.cancel_batch(batch_id)
        return {"success": True, "data": batch}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"取消批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="取消批次失败")


@router.post("/batches/{batch_id}/retry-failed")
async def retry_failed_batch(batch_id: str):
    try:
        executor = get_batch_executor()
        batch = await executor.retry_failed(batch_id)
        return {"success": True, "data": batch}
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except BatchRetryBlocked as e:
        raise HTTPException(
            status_code=409,
            detail={"message": str(e), "retry_guard": e.payload},
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"重试失败批次失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="重试失败批次失败")


@router.get("/batches/{batch_id}/events")
async def get_batch_events(batch_id: str, limit: int = 100):
    try:
        store = GenerationBatchStore()
        batch = store.get_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="批次不存在")
        events = store.list_events(batch_id, limit=limit)
        return {"success": True, "data": events}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取批次事件失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取批次事件失败")


@router.get("/batches/{batch_id}/export-summary")
async def get_batch_export_summary(batch_id: str, format: str = "txt"):
    try:
        store = GenerationBatchStore()
        batch = store.get_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="batch not found")
        items = store.list_items(batch_id)
        data = _build_batch_export_summary(batch, items, export_format=format)
        return {"success": True, "data": data}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"get batch export summary failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="get batch export summary failed")


@router.get("/batches/{batch_id}/cost-report")
async def get_batch_cost_report(batch_id: str):
    try:
        store = GenerationBatchStore()
        batch = store.get_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="batch not found")
        items = store.list_items(batch_id)
        data = _build_batch_cost_report(batch, items)
        return {"success": True, "data": data}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"get batch cost report failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="get batch cost report failed")


def _batch_item_error_category(item: dict[str, Any], task_status: dict[str, Any] | None) -> str:
    if item.get("failed_chapters"):
        return "failed_chapters"
    if item.get("status") == "failed":
        return "task_failed"
    if item.get("export_status") == "blocked":
        return "publish_blocked"
    if item.get("status") == "completed_with_issues":
        return "completed_with_issues"
    if task_status and task_status.get("is_stale"):
        return "stale_task"
    return "ok"


def _batch_item_error_summary(
    item: dict[str, Any],
    task_status: dict[str, Any] | None,
    category: str,
) -> str:
    if item.get("error_summary"):
        return redact_sensitive_text(str(item.get("error_summary") or ""))[:300]
    if task_status and task_status.get("error_summary"):
        return redact_sensitive_text(str(task_status.get("error_summary") or ""))[:300]
    if category == "failed_chapters":
        failed = item.get("failed_chapters") or []
        return f"失败章节: {', '.join(str(ch) for ch in failed[:20])}"
    if category == "publish_blocked":
        return "发布就绪检查存在 blocker"
    if category == "stale_task":
        return "任务长时间未更新"
    if category == "task_failed":
        return "生成任务失败"
    return ""


def _batch_item_recommended_actions(
    batch_id: str,
    item: dict[str, Any],
    *,
    is_resumable: bool,
    category: str,
) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []
    task_id = item.get("task_id") or ""
    if item.get("status") == "failed" or category in {"failed_chapters", "task_failed"}:
        actions.append({
            "code": "retry_failed_item",
            "label": "重试失败作品",
            "method": "POST",
            "target": f"/api/generator/batches/{batch_id}/retry-failed",
        })
    if is_resumable and task_id:
        actions.append({
            "code": "resume_checkpoint",
            "label": "从断点恢复",
            "method": "POST",
            "target": f"/api/generator/resume/{task_id}",
        })
    if item.get("export_status") in {"blocked", "warnings"}:
        actions.append({
            "code": "inspect_publish_readiness",
            "label": "查看发布就绪",
            "method": "GET",
            "target": f"/api/novels/{item.get('novel_id')}/publish-readiness",
            "novel_id": str(item.get("novel_id") or ""),
        })
    return actions


@router.get("/batches/{batch_id}/diagnostics")
async def get_batch_diagnostics(batch_id: str):
    try:
        store = GenerationBatchStore()
        batch = store.get_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="批次不存在")
        items = store.list_items(batch_id)

        diagnostic_items: list[dict[str, Any]] = []
        summary = {
            "total_items": len(items),
            "failed_items": 0,
            "completed_with_issues": 0,
            "resumable_items": 0,
            "blocked_exports": 0,
            "warning_exports": 0,
            "stale_tasks": 0,
        }

        for item in items:
            task_id = item.get("task_id") or ""
            task_status = None
            if task_id:
                try:
                    task_status = await task_manager.get_task_status(task_id)
                except Exception as exc:
                    logger.warning(f"读取批次任务状态失败 {task_id}: {exc}")
                    task_status = None

            category = _batch_item_error_category(item, task_status)
            has_checkpoint = bool(task_status and task_status.get("has_checkpoint"))
            is_resumable = bool(
                task_status and task_status.get("is_resumable")
            ) or bool(
                has_checkpoint and item.get("status") in {"failed", "completed_with_issues", "cancelled", "paused"}
            )
            if item.get("status") == "failed":
                summary["failed_items"] += 1
            if item.get("status") == "completed_with_issues":
                summary["completed_with_issues"] += 1
            if is_resumable:
                summary["resumable_items"] += 1
            if item.get("export_status") == "blocked":
                summary["blocked_exports"] += 1
            if item.get("export_status") == "warnings":
                summary["warning_exports"] += 1
            if category == "stale_task":
                summary["stale_tasks"] += 1

            diagnostic_items.append({
                "item_id": item.get("item_id") or "",
                "novel_id": item.get("novel_id") or "",
                "task_id": task_id,
                "status": item.get("status") or "",
                "failed_chapters": item.get("failed_chapters") or [],
                "completed_chapters": item.get("completed_chapters") or [],
                "error_category": category,
                "error_summary": _batch_item_error_summary(item, task_status, category),
                "is_resumable": is_resumable,
                "has_checkpoint": has_checkpoint,
                "checkpoint_completed_chapters": int(
                    (task_status or {}).get("checkpoint_completed_chapters") or 0
                ),
                "checkpoint_total_chapters": int(
                    (task_status or {}).get("checkpoint_total_chapters")
                    or item.get("config", {}).get("total_chapters")
                    or 0
                ),
                "publish_readiness_score": item.get("publish_readiness_score"),
                "export_status": item.get("export_status") or "",
                "recommended_actions": _batch_item_recommended_actions(
                    batch_id,
                    item,
                    is_resumable=is_resumable,
                    category=category,
                ),
            })

        return {
            "success": True,
            "data": {
                "batch_id": batch_id,
                "batch_status": batch["status"],
                "summary": summary,
                "items": diagnostic_items,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取批次诊断失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取批次诊断失败")


@router.get("/batches/{batch_id}/readiness-summary")
async def get_batch_readiness_summary(batch_id: str):
    try:
        store = GenerationBatchStore()
        batch = store.get_batch(batch_id)
        if not batch:
            raise HTTPException(status_code=404, detail="批次不存在")
        items = store.list_items(batch_id)

        total_completed = 0
        publishable = 0
        with_warnings = 0
        with_blockers = 0
        failed = 0
        scores = []

        for item in items:
            if item["status"] in ("completed", "completed_with_issues"):
                total_completed += 1
                es = item.get("export_status", "")
                if es == "ready":
                    publishable += 1
                elif es == "warnings":
                    with_warnings += 1
                elif es == "blocked":
                    with_blockers += 1
                else:
                    with_warnings += 1
                score = item.get("publish_readiness_score")
                if score is not None:
                    scores.append(float(score))
            elif item["status"] == "failed":
                failed += 1

        avg_score = round(sum(scores) / len(scores), 1) if scores else None

        next_actions = []
        if publishable > 0:
            export_targets = [
                _batch_export_target(it["novel_id"], "txt") for it in items
                if it.get("export_status") == "ready"
            ]
            next_actions.append({
                "action": "export_all_passed",
                "label": f"导出全部已通过作品 ({publishable})",
                "novel_ids": [
                    it["novel_id"] for it in items
                    if it.get("export_status") == "ready"
                ],
                "export_targets": export_targets,
            })
        if failed > 0:
            next_actions.append({
                "action": "retry_failed",
                "label": f"重试失败作品 ({failed})",
                "novel_ids": [
                    it["novel_id"] for it in items
                    if it["status"] == "failed"
                ],
            })
        if with_warnings > 0:
            next_actions.append({
                "action": "view_warnings",
                "label": f"查看 warning 作品 ({with_warnings})",
                "novel_ids": [
                    it["novel_id"] for it in items
                    if it.get("export_status") == "warnings"
                ],
            })
        if with_blockers > 0:
            next_actions.append({
                "action": "view_blockers",
                "label": f"查看 blocker 作品 ({with_blockers})",
                "novel_ids": [
                    it["novel_id"] for it in items
                    if it.get("export_status") == "blocked"
                ],
            })

        return {
            "success": True,
            "data": {
                "batch_id": batch_id,
                "batch_status": batch["status"],
                "total_completed": total_completed,
                "publishable": publishable,
                "with_warnings": with_warnings,
                "with_blockers": with_blockers,
                "failed": failed,
                "average_score": avg_score,
                "next_actions": next_actions,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取批次发布就绪汇总失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="获取批次发布就绪汇总失败")
