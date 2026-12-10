"""
一键生成长篇小说 - 专业完整版架构设计

核心组件：
1. BackgroundTaskManager - 后台任务管理器
2. ProgressTracker - 进度追踪器
3. ChapterGenerationEngine - 章节生成引擎
4. CheckpointManager - 断点续传管理器
5. QualityChecker - 质量检查器
6. WebSocketProgressPusher - WebSocket实时推送
"""

import asyncio
import inspect
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Callable
from enum import Enum
from pydantic import BaseModel, Field
import uuid

logger = logging.getLogger(__name__)


def _model_to_dict(model: BaseModel) -> dict:
    return model.model_dump(mode="json")


# ==================== 数据模型 ====================

class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"           # 等待中
    RUNNING = "running"           # 运行中
    PAUSED = "paused"             # 已暂停
    COMPLETED = "completed"       # 已完成
    COMPLETED_WITH_ISSUES = "completed_with_issues"
    FAILED = "failed"             # 失败
    CANCELLED = "cancelled"       # 已取消


class QualityIssue(BaseModel):
    category: str = Field(description="5大类之一：characterization/factual/plot/timeline/world_rule")
    subcategory: str = Field(description="19子类之一")
    severity: str = Field(description="critical/warning/info")
    description: str = Field(description="问题描述")
    evidence: str = Field(default="", description="原文证据片段")
    suggestion: str = Field(default="", description="修复建议")


class TextPatch(BaseModel):
    search_text: str = Field(description="需要查找的原文片段")
    replace_text: str = Field(description="替换后的新文本")
    reason: str = Field(default="", description="修改原因")


class PatchResult(BaseModel):
    original_content: str = Field(description="原始内容")
    patched_content: str = Field(description="修改后内容")
    applied_patches: List[TextPatch] = Field(default_factory=list, description="成功应用的Patch")
    failed_patches: List[TextPatch] = Field(default_factory=list, description="匹配失败的Patch")
    diff_summary: str = Field(default="", description="修改摘要")


class ChapterQuality(BaseModel):
    """章节质量评估"""
    ai_score: float = Field(ge=0, le=100, description="自然度规则评分（0-100，越高越自然；非检测概率）")
    coherence_score: float = Field(ge=0, le=100, description="连贯性评分")
    consistency_score: float = Field(ge=0, le=100, description="一致性评分")
    overall_score: float = Field(ge=0, le=100, description="综合评分")
    issues: List[str] = Field(default_factory=list, description="发现的问题")
    detailed_issues: List[QualityIssue] = Field(default_factory=list, description="证据驱动的问题详情")
    readability: Dict = Field(default_factory=dict, description="追读力评分")


class NovelScale(str, Enum):
    """小说规模枚举"""
    SHORT_STORY = "short_story"
    NOVELLA = "novella"
    NOVEL = "novel"
    LONG_NOVEL = "long_novel"
    EPIC = "epic"
    OBSERVATION_210 = "observation_210"


SCALE_PRESETS = {
    NovelScale.SHORT_STORY: {
        "label": "短故事（20万字）",
        "total_words": 200000,
        "total_chapters": 67,
        "chapter_length": 3000,
        "volumes": 3,
        "chapters_per_volume": 22,
    },
    NovelScale.NOVELLA: {
        "label": "中篇（50万字）",
        "total_words": 500000,
        "total_chapters": 125,
        "chapter_length": 4000,
        "volumes": 5,
        "chapters_per_volume": 25,
    },
    NovelScale.NOVEL: {
        "label": "长篇（80万字）",
        "total_words": 800000,
        "total_chapters": 200,
        "chapter_length": 4000,
        "volumes": 6,
        "chapters_per_volume": 33,
    },
    NovelScale.LONG_NOVEL: {
        "label": "超长篇（100万字）",
        "total_words": 1000000,
        "total_chapters": 250,
        "chapter_length": 4000,
        "volumes": 8,
        "chapters_per_volume": 31,
    },
    NovelScale.EPIC: {
        "label": "史诗巨著（200万字+）",
        "total_words": 2000000,
        "total_chapters": 500,
        "chapter_length": 4000,
        "volumes": 10,
        "chapters_per_volume": 50,
    },
    NovelScale.OBSERVATION_210: {
        "label": "观察录（210篇）",
        "total_words": 630000,
        "total_chapters": 210,
        "chapter_length": 3000,
        "volumes": 7,
        "chapters_per_volume": 30,
    },
}


class VolumeConfig(BaseModel):
    """卷/篇配置"""
    volume_number: int
    title: str = ""
    outline: str = ""
    start_chapter: int = 0
    end_chapter: int = 0
    # 纪实七卷本支撑：卷级结构化设定（网文卷默认空，不影响原逻辑）
    core_positioning: str = ""
    story_types: str = ""
    volume_theme: str = ""


class GenerationConfig(BaseModel):
    """生成配置"""
    novel_id: str
    total_chapters: int = Field(ge=1, le=5000, description="总章节数")
    chapter_length: int = Field(ge=1000, le=10000, default=3000, description="每章字数")
    creativity: float = Field(ge=0, le=1, default=0.7, description="创意度")
    max_concurrent: int = Field(ge=1, le=10, default=3, description="最大并发数")
    enable_quality_check: bool = Field(default=True, description="启用质量检查")
    strict_publish_gate: bool = Field(default=False, description="启用发布前严格闸门")
    long_serial_mode: bool = Field(default=False, description="启用千万字长篇生产模式")
    auto_retry: bool = Field(default=True, description="自动重试失败章节")
    max_retries: int = Field(ge=0, le=5, default=2, description="最大重试次数")
    api_rate_limit: int = Field(ge=1, le=100, default=10, description="API调用频率限制（每分钟）")
    scale: Optional[NovelScale] = Field(default=None, description="小说规模预设")
    volumes: List[VolumeConfig] = Field(default_factory=list, description="卷/篇结构")
    sequential_generation: bool = Field(default=False, description="是否顺序生成（长篇推荐）")
    context_window: int = Field(ge=1, le=20, default=5, description="上下文窗口（最近N章摘要）")
    enable_volume_summary: bool = Field(default=True, description="启用卷级摘要（长篇推荐）")
    checkpoint_interval: int = Field(ge=1, le=100, default=5, description="每隔N章保存一次检查点")
    chapter_timeout_seconds: int = Field(
        ge=60,
        le=3600,
        default=600,
        description="Per-chapter generation timeout in seconds",
    )


class TaskProgress(BaseModel):
    """任务进度"""
    task_id: str
    status: TaskStatus
    current_chapter: int = 0
    total_chapters: int = 0
    completed_chapters: List[int] = Field(default_factory=list)
    failed_chapters: List[int] = Field(default_factory=list)
    progress_percent: float = 0.0
    estimated_time_remaining: Optional[int] = None  # 秒
    started_at: Optional[datetime] = None
    last_update_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class GenerationResult(BaseModel):
    """生成结果"""
    success: bool
    chapters_generated: int = 0
    chapters_failed: int = 0
    total_tokens_used: int = 0
    estimated_cost: float = 0.0  # 预估成本（元）
    quality_summary: Optional[Dict] = None
    error_details: Optional[List[Dict]] = None


# ==================== 进度追踪器 ====================

class ProgressTracker:
    """进度追踪器 - 线程安全"""
    
    def __init__(self):
        self._progresses: Dict[str, TaskProgress] = {}
        self._callbacks: Dict[str, List[Callable]] = {}
        self._lock = asyncio.Lock()
    
    async def create_progress(self, task_id: str, total_chapters: int) -> TaskProgress:
        """创建进度追踪"""
        progress = TaskProgress(
            task_id=task_id,
            status=TaskStatus.PENDING,
            total_chapters=total_chapters,
            started_at=datetime.now(),
            last_update_at=datetime.now()
        )
        async with self._lock:
            self._progresses[task_id] = progress
        return progress
    
    async def update_progress(
        self,
        task_id: str,
        current_chapter: int,
        status: Optional[TaskStatus] = None,
        chapter_completed: Optional[int] = None,
        chapter_failed: Optional[int] = None
    ):
        """更新进度"""
        async with self._lock:
            if task_id not in self._progresses:
                raise ValueError(f"Task {task_id} not found")
            
            progress = self._progresses[task_id]
            progress.last_update_at = datetime.now()
            
            if current_chapter is not None:
                progress.current_chapter = current_chapter
            
            if status is not None:
                progress.status = status
            
            if chapter_completed is not None:
                if chapter_completed not in progress.completed_chapters:
                    progress.completed_chapters.append(chapter_completed)
                if chapter_completed in progress.failed_chapters:
                    progress.failed_chapters.remove(chapter_completed)
            
            if chapter_failed is not None:
                if chapter_failed not in progress.failed_chapters:
                    progress.failed_chapters.append(chapter_failed)
                if chapter_failed in progress.completed_chapters:
                    progress.completed_chapters.remove(chapter_failed)
            
            # 计算进度百分比
            progress.progress_percent = (
                len(progress.completed_chapters) / progress.total_chapters * 100
            )
            
            # 估算剩余时间
            if progress.started_at and progress.current_chapter > 0:
                elapsed = (datetime.now() - progress.started_at).total_seconds()
                avg_time_per_chapter = elapsed / progress.current_chapter
                remaining = progress.total_chapters - len(progress.completed_chapters)
                progress.estimated_time_remaining = int(avg_time_per_chapter * remaining)
        
        # 触发回调
        await self._notify_callbacks(task_id, progress)
    
    async def get_progress(self, task_id: str) -> Optional[TaskProgress]:
        """获取进度"""
        async with self._lock:
            return self._progresses.get(task_id)
    
    async def complete_task(self, task_id: str, status: TaskStatus = TaskStatus.COMPLETED):
        """完成任务"""
        await self.update_progress(
            task_id,
            current_chapter=None,
            status=status
        )
        async with self._lock:
            self._progresses[task_id].completed_at = datetime.now()
    
    async def fail_task(self, task_id: str, error_message: str):
        """任务失败"""
        await self.update_progress(
            task_id,
            current_chapter=None,
            status=TaskStatus.FAILED
        )
        async with self._lock:
            self._progresses[task_id].error_message = error_message
    
    async def register_callback(self, task_id: str, callback: Callable):
        """注册进度回调"""
        async with self._lock:
            if task_id not in self._callbacks:
                self._callbacks[task_id] = []
            self._callbacks[task_id].append(callback)
    
    async def _notify_callbacks(self, task_id: str, progress: TaskProgress):
        """通知回调"""
        if task_id in self._callbacks:
            for callback in self._callbacks[task_id]:
                try:
                    result = callback(progress)
                    if inspect.isawaitable(result):
                        await result
                except Exception as e:
                    logger.error(f"Callback error: {e}")


# 全局进度追踪器实例
progress_tracker = ProgressTracker()


# ==================== 断点续传管理器 ====================

class CheckpointManager:
    """断点续传管理器"""
    
    def __init__(self, checkpoint_dir: str = "data/checkpoints"):
        self.checkpoint_dir = checkpoint_dir
        import os
        os.makedirs(checkpoint_dir, exist_ok=True)
    
    def save_checkpoint(self, task_id: str, progress: TaskProgress, context: Dict):
        """保存检查点"""
        checkpoint_file = Path(self.checkpoint_dir) / f"{task_id}.json"
        tmp_file = checkpoint_file.with_name(f".{checkpoint_file.name}.{uuid.uuid4().hex}.tmp")
        
        checkpoint_data = {
            "task_id": task_id,
            "progress": _model_to_dict(progress),
            "context": context,
            "saved_at": datetime.now().isoformat()
        }
        
        try:
            with open(tmp_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            for attempt in range(5):
                try:
                    os.replace(tmp_file, checkpoint_file)
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.05)
        finally:
            if tmp_file.exists():
                tmp_file.unlink()
        
        logger.info(f"Checkpoint saved: {checkpoint_file}")
    
    def load_checkpoint(self, task_id: str) -> Optional[Dict]:
        """加载检查点"""
        checkpoint_file = f"{self.checkpoint_dir}/{task_id}.json"
        
        import os
        if not os.path.exists(checkpoint_file):
            return None
        
        try:
            with open(checkpoint_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load checkpoint: {e}")
            return None
    
    def delete_checkpoint(self, task_id: str):
        """删除检查点"""
        checkpoint_file = f"{self.checkpoint_dir}/{task_id}.json"
        
        import os
        if os.path.exists(checkpoint_file):
            os.remove(checkpoint_file)
            logger.info(f"Checkpoint deleted: {checkpoint_file}")


# ==================== API限流器 ====================

class RateLimiter:
    """API调用限流器"""
    
    def __init__(self, rate_limit: int = 10):
        """
        Args:
            rate_limit: 每分钟允许的请求数
        """
        self.rate_limit = rate_limit
        self.requests = []
        self._lock = asyncio.Lock()
    
    async def acquire(self):
        """获取许可（如果超限则等待）"""
        wait_time = 0
        async with self._lock:
            now = datetime.now()
            
            self.requests = [
                req_time for req_time in self.requests
                if (now - req_time).total_seconds() < 60
            ]
            
            if len(self.requests) >= self.rate_limit:
                oldest_request = min(self.requests)
                wait_time = 60 - (now - oldest_request).total_seconds()
        
        if wait_time > 0:
            logger.info(f"Rate limit reached, waiting {wait_time:.2f}s")
            await asyncio.sleep(wait_time)
        
        async with self._lock:
            self.requests.append(datetime.now())


# ==================== 工具函数 ====================

def generate_task_id() -> str:
    """生成任务ID"""
    return f"task_{uuid.uuid4().hex[:12]}"


def estimate_cost(total_tokens: int, model: str = "abab6.5s-chat") -> float:
    """
    估算API成本
    
    Args:
        total_tokens: 总Token数
        model: 模型名称
    
    Returns:
        预估成本（元）
    """
    # MiniMax abab6.5s-chat 价格（示例）
    prices = {
        "abab6.5s-chat": 0.005,  # 每1000 tokens 0.005元
        "deepseek-chat": 0.002,
        "gpt-3.5-turbo": 0.014,
    }
    
    price_per_1k = prices.get(model, 0.005)
    return (total_tokens / 1000) * price_per_1k

