"""
一键生成长篇小说 - API路由
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import logging

from web.api.services.novel_generator import GenerationConfig, NovelScale, SCALE_PRESETS, VolumeConfig
from web.api.services.task_manager import task_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/generator", tags=["小说生成"])


class VolumeRequest(BaseModel):
    volume_number: int
    title: str = ""
    outline: str = ""
    start_chapter: int = 0
    end_chapter: int = 0


class StartGenerationRequest(BaseModel):
    novel_id: str
    total_chapters: int = 50
    chapter_length: int = 3000
    creativity: float = 0.7
    max_concurrent: int = 3
    enable_quality_check: bool = True
    auto_retry: bool = True
    max_retries: int = 2
    api_rate_limit: int = 10
    scale: Optional[str] = None
    volumes: Optional[List[VolumeRequest]] = None
    sequential_generation: Optional[bool] = None
    context_window: int = 5
    enable_volume_summary: bool = True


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
    - **total_chapters**: 总章节数（1-1000）
    - **chapter_length**: 每章字数（1000-10000）
    - **sequential_generation**: 是否顺序生成（长篇推荐）
    - **volumes**: 卷/篇结构（可选）
    """
    try:
        if request.total_chapters < 1 or request.total_chapters > 1000:
            raise HTTPException(status_code=400, detail="章节数必须在1-1000之间")
        
        if request.chapter_length < 1000 or request.chapter_length > 10000:
            raise HTTPException(status_code=400, detail="每章字数必须在1000-10000之间")
        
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
                    end_chapter=v.end_chapter
                )
                for v in request.volumes
            ]
        
        sequential = request.sequential_generation
        if sequential is None:
            sequential = request.total_chapters > 50 or (scale is not None and scale in [NovelScale.LONG_NOVEL, NovelScale.EPIC])
        
        config = GenerationConfig(
            novel_id=request.novel_id,
            total_chapters=request.total_chapters,
            chapter_length=request.chapter_length,
            creativity=request.creativity,
            max_concurrent=request.max_concurrent,
            enable_quality_check=request.enable_quality_check,
            auto_retry=request.auto_retry,
            max_retries=request.max_retries,
            api_rate_limit=request.api_rate_limit,
            scale=scale,
            volumes=volumes,
            sequential_generation=sequential,
            context_window=request.context_window,
            enable_volume_summary=request.enable_volume_summary
        )
        
        task_id = await task_manager.start_full_novel_generation(config)
        
        scale_label = SCALE_PRESETS.get(scale, {}).get('label', '自定义')
        estimated_hours = request.total_chapters * 3 / 60
        
        return {
            "success": True,
            "task_id": task_id,
            "message": f"已启动生成任务：{scale_label}，共{request.total_chapters}章",
            "scale": request.scale,
            "estimated_time": f"{estimated_hours:.1f}小时",
            "generation_mode": "分卷顺序" if volumes else ("顺序" if sequential else "并发")
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动生成任务失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    status = await task_manager.get_task_status(task_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return status


@router.post("/cancel/{task_id}")
async def cancel_task(task_id: str):
    """取消任务"""
    success = await task_manager.cancel_task(task_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已完成")
    
    return {
        "success": True,
        "message": "任务已取消"
    }


@router.get("/tasks")
async def list_tasks():
    """列出所有任务（TODO: 实现）"""
    return {
        "tasks": [],
        "message": "功能开发中"
    }
