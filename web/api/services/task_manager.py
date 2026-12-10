"""
后台任务管理器 - 一键生成长篇小说

核心功能：
1. 任务队列管理
2. 并发生成控制
3. 断点续传
4. 实时进度推送
"""

import asyncio
import logging
from typing import Optional, Dict, List
from datetime import datetime
from uuid import uuid4

from web.api.services.novel_generator import (
    TaskStatus,
    TaskProgress,
    GenerationConfig,
    GenerationResult,
    progress_tracker,
    CheckpointManager,
    generate_task_id,
    SCALE_PRESETS,
    NovelScale,
    VolumeConfig,
    _model_to_dict
)
from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.generation_task_store import (
    GENERATION_TASK_LEASE_SECONDS,
    GenerationTaskStore,
)
from web.api.services.websocket_service import websocket_manager

logger = logging.getLogger(__name__)


CHAPTER_GENERATION_TIMEOUT = 600
TASK_STALE_AFTER_SECONDS = 900
TASK_LEASE_HEARTBEAT_SECONDS = 30


class BackgroundTaskManager:
    """后台任务管理器"""
    
    def __init__(self):
        self._tasks: Dict[str, asyncio.Task] = {}
        self._checkpoint_manager = CheckpointManager()
        self._running = True
        self._pause_events: Dict[str, asyncio.Event] = {}
        self._task_engines: Dict[str, ChapterGenerationEngine] = {}
        self._task_configs: Dict[str, GenerationConfig] = {}
        self._task_store = GenerationTaskStore()
        self._task_lease_owners: Dict[str, str] = {}
        self._task_lease_heartbeats: Dict[str, asyncio.Task] = {}
        self._completed_lifecycles: Dict[str, dict] = {}

    def get_engine(self, task_id: str):
        return self._task_engines.get(task_id)

    def get_latest_lifecycle(self, novel_id: str, chapter_number: int) -> dict | None:
        from web.api.services.chapter_task_registry import ChapterTaskRegistry
        key = ChapterTaskRegistry.make_task_id(novel_id, chapter_number)
        return self._completed_lifecycles.get(key)

    def _stash_lifecycle(self, task_id: str, lifecycle: dict | None):
        if lifecycle:
            self._completed_lifecycles[task_id] = lifecycle

    @staticmethod
    def _chapter_timeout_seconds(config: GenerationConfig) -> float:
        timeout = getattr(config, "chapter_timeout_seconds", CHAPTER_GENERATION_TIMEOUT)
        try:
            timeout_value = float(timeout)
        except (TypeError, ValueError):
            return float(CHAPTER_GENERATION_TIMEOUT)
        timeout_value = max(1.0, timeout_value)
        return int(timeout_value) if timeout_value.is_integer() else timeout_value
    
    async def start_full_novel_generation(
        self,
        config: GenerationConfig,
        *,
        task_id: Optional[str] = None,
        start_chapter: int = 1,
        initial_completed_chapters: Optional[List[int]] = None,
        initial_failed_chapters: Optional[List[int]] = None,
    ) -> str:
        """
        启动整部小说生成任务
        
        Args:
            config: 生成配置
        
        Returns:
            任务ID
        """
        task_id = task_id or generate_task_id()
        start_chapter = max(1, start_chapter)
        
        logger.info(f"🚀 启动小说生成任务: {task_id}")
        logger.info(f"   小说ID: {config.novel_id}")
        logger.info(f"   总章节数: {config.total_chapters}")
        logger.info(f"   并发数: {config.max_concurrent}")

        existing_task = self._tasks.get(task_id)
        if existing_task and not existing_task.done():
            raise RuntimeError("generation task is already running in this process")
        existing_snapshot = self._task_store.get_task(task_id)
        if (
            existing_snapshot
            and existing_snapshot.get("status") not in {
                TaskStatus.COMPLETED.value,
                TaskStatus.COMPLETED_WITH_ISSUES.value,
                TaskStatus.FAILED.value,
                TaskStatus.CANCELLED.value,
            }
            and (existing_snapshot.get("lease") or {}).get("leased")
        ):
            raise RuntimeError("generation task is already leased")
        
        self._task_configs[task_id] = config

        # 创建进度追踪
        progress = await progress_tracker.create_progress(task_id, config.total_chapters)

        # 注册进度回调（用于WebSocket推送与数据库快照）
        await progress_tracker.register_callback(
            task_id,
            lambda progress: self._on_progress_update(task_id, progress)
        )
        await self._persist_task_progress(task_id, progress)
        lease_owner = f"generation-{uuid4().hex}"
        if not self._task_store.acquire_task_lease(task_id, lease_owner=lease_owner):
            self._task_configs.pop(task_id, None)
            async with progress_tracker._lock:
                progress_tracker._progresses.pop(task_id, None)
                progress_tracker._callbacks.pop(task_id, None)
            raise RuntimeError("generation task is already leased")
        self._task_lease_owners[task_id] = lease_owner
        self._task_lease_heartbeats[task_id] = asyncio.create_task(
            self._heartbeat_task_lease(task_id, lease_owner)
        )
        await self._record_task_event(
            task_id,
            "task_started",
            message="生成任务已创建。",
            payload={
                "total_chapters": config.total_chapters,
                "chapter_length": config.chapter_length,
                "sequential_generation": config.sequential_generation,
                "start_chapter": start_chapter,
                "chapter_timeout_seconds": self._chapter_timeout_seconds(config),
            },
        )

        completed = sorted(set(initial_completed_chapters or []))
        failed = sorted(set(initial_failed_chapters or []))
        seeded_current = max([start_chapter - 1, *completed, *failed], default=0)
        for chapter_num in completed:
            await progress_tracker.update_progress(
                task_id,
                current_chapter=seeded_current,
                chapter_completed=chapter_num,
            )
        for chapter_num in failed:
            if chapter_num in completed:
                continue
            await progress_tracker.update_progress(
                task_id,
                current_chapter=seeded_current,
                chapter_failed=chapter_num,
            )
        if completed or failed:
            await self._record_task_event(
                task_id,
                "task_resumed",
                message="任务从断点恢复。",
                payload={
                    "completed_chapters": completed,
                    "failed_chapters": failed,
                    "start_chapter": start_chapter,
                },
            )
        
        self._pause_events[task_id] = asyncio.Event()
        self._pause_events[task_id].set()
        
        # 创建后台任务
        task = asyncio.create_task(
            self._execute_generation(task_id, config, start_chapter)
        )
        
        self._tasks[task_id] = task
        
        return task_id
    
    async def _execute_generation(
        self,
        task_id: str,
        config: GenerationConfig,
        start_chapter: int = 1
    ):
        """执行生成任务"""
        try:
            await progress_tracker.update_progress(
                task_id,
                current_chapter=max(start_chapter - 1, 0),
                status=TaskStatus.RUNNING
            )
            await self._record_task_event(
                task_id,
                "task_running",
                message="生成任务进入运行状态。",
                payload={
                    "start_chapter": start_chapter,
                    "chapter_timeout_seconds": self._chapter_timeout_seconds(config),
                },
            )
            
            if config.volumes:
                await self._execute_volume_generation(task_id, config, start_chapter)
            elif config.sequential_generation:
                await self._execute_sequential_generation(task_id, config, start_chapter)
            else:
                await self._execute_concurrent_generation(task_id, config, start_chapter)
            
        except asyncio.CancelledError:
            logger.warning(f"⚠️ 任务 {task_id} 被取消")
            await progress_tracker.update_progress(
                task_id,
                current_chapter=None,
                status=TaskStatus.CANCELLED
            )
            await self._persist_task_progress(task_id)
            engine = self._task_engines.get(task_id)
            if engine:
                await self._async_save_checkpoint(task_id, engine)
            await self._record_task_event(
                task_id,
                "task_cancelled",
                severity="warning",
                message="任务已取消，已尝试保存最近断点。",
            )
        
        except Exception as e:
            logger.error(f"❌ 任务 {task_id} 失败: {e}", exc_info=True)
            await progress_tracker.fail_task(task_id, str(e))
            await self._persist_task_progress(task_id)
            await self._record_task_event(
                task_id,
                "task_failed",
                severity="error",
                message=str(e),
                payload={"error_category": self._classify_error(e)},
            )
            
            await self._save_generation_report(task_id, {
                "success": False,
                "error": str(e)
            })
        finally:
            self._task_engines.pop(task_id, None)
            await self._release_task_lease(task_id)

    async def _wait_if_paused(self, task_id: str):
        pause_event = self._pause_events.get(task_id)
        if pause_event:
            await pause_event.wait()
    
    async def _execute_volume_generation(
        self,
        task_id: str,
        config: GenerationConfig,
        start_chapter: int = 1
    ):
        """分卷顺序生成（适合百万字长篇）"""
        engine = ChapterGenerationEngine(config)
        self._task_engines[task_id] = engine
        total_successful = 0
        total_failed = 0
        
        completed_chapters = await self._get_completed_chapters(task_id)
        chapter_timeout = self._chapter_timeout_seconds(config)

        for volume in config.volumes:
            if not self._running:
                break
            
            vol_start = max(volume.start_chapter, start_chapter)
            if vol_start > volume.end_chapter:
                continue
            
            logger.info(f"📖 开始生成第{volume.volume_number}卷《{volume.title}》")
            
            await self._save_volumes_to_db(config.novel_id, [volume])
            
            for chapter_num in range(vol_start, volume.end_chapter + 1):
                if chapter_num in completed_chapters:
                    continue

                if not self._running:
                    break
                
                await self._wait_if_paused(task_id)
                
                try:
                    result = await asyncio.wait_for(
                        engine.generate_single_chapter(
                            chapter_number=chapter_num,
                            novel_id=config.novel_id
                        ),
                        timeout=chapter_timeout
                    )
                except asyncio.TimeoutError:
                    logger.error(f"第{chapter_num}章生成超时（{chapter_timeout:g}秒），跳过")
                    result = None
                
                if result:
                    completed_chapters.add(chapter_num)
                    self._stash_lifecycle(
                        f"{config.novel_id}_ch{chapter_num}",
                        result.get("lifecycle")
                    )
                    total_successful += 1
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_completed=chapter_num
                    )
                    await self._record_task_event(
                        task_id,
                        "chapter_completed",
                        chapter_number=chapter_num,
                        message=f"第{chapter_num}章生成完成。",
                        payload=self._chapter_completed_payload(result),
                    )
                else:
                    total_failed += 1
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_failed=chapter_num
                    )
                    await self._record_task_event(
                        task_id,
                        "chapter_failed",
                        severity="warning",
                        chapter_number=chapter_num,
                        message=f"第{chapter_num}章生成失败。",
                        payload={
                            "error_category": "timeout_or_empty_result",
                            "chapter_timeout_seconds": chapter_timeout,
                        },
                    )
                
                if self._should_save_checkpoint(chapter_num, config):
                    await self._async_save_checkpoint(task_id, engine)
            
            if config.enable_volume_summary:
                logger.info(f"📝 生成第{volume.volume_number}卷摘要...")
                await engine.generate_volume_summary(
                    config.novel_id, volume.volume_number
                )
        
        stats = engine.get_statistics()
        await self._finish_generation_task(
            task_id,
            engine,
            chapters_generated=total_successful,
            chapters_failed=total_failed,
            statistics=stats,
            completion_message="分卷生成任务已完成。",
        )
        
        logger.info(f"✅ 分卷生成完成: {total_successful}章成功, {total_failed}章失败")
        
    async def _execute_sequential_generation(
        self,
        task_id: str,
        config: GenerationConfig,
        start_chapter: int = 1
    ):
        """顺序生成（适合20万字以上作品）"""
        engine = ChapterGenerationEngine(config)
        self._task_engines[task_id] = engine
        total_successful = 0
        total_failed = 0
        
        completed_chapters = await self._get_completed_chapters(task_id)
        chapter_timeout = self._chapter_timeout_seconds(config)

        for chapter_num in range(start_chapter, config.total_chapters + 1):
            if chapter_num in completed_chapters:
                continue

            if not self._running:
                break
            
            await self._wait_if_paused(task_id)
            
            try:
                result = await asyncio.wait_for(
                    engine.generate_single_chapter(
                        chapter_number=chapter_num,
                        novel_id=config.novel_id
                    ),
                    timeout=chapter_timeout
                )
            except asyncio.TimeoutError:
                logger.error(f"第{chapter_num}章生成超时（{chapter_timeout:g}秒），跳过")
                result = None
            
            if result:
                completed_chapters.add(chapter_num)
                self._stash_lifecycle(
                    f"{config.novel_id}_ch{chapter_num}",
                    result.get("lifecycle")
                )
                total_successful += 1
                await progress_tracker.update_progress(
                    task_id,
                    current_chapter=chapter_num,
                    chapter_completed=chapter_num
                )
                await self._record_task_event(
                    task_id,
                    "chapter_completed",
                    chapter_number=chapter_num,
                    message=f"第{chapter_num}章生成完成。",
                    payload=self._chapter_completed_payload(result),
                )
            else:
                total_failed += 1
                await progress_tracker.update_progress(
                    task_id,
                    current_chapter=chapter_num,
                    chapter_failed=chapter_num
                )
                await self._record_task_event(
                    task_id,
                    "chapter_failed",
                    severity="warning",
                    chapter_number=chapter_num,
                    message=f"第{chapter_num}章生成失败或超时。",
                    payload={
                        "error_category": "timeout_or_empty_result",
                        "chapter_timeout_seconds": chapter_timeout,
                    },
                )
            
            if self._should_save_checkpoint(chapter_num, config):
                await self._async_save_checkpoint(task_id, engine)
        
        stats = engine.get_statistics()
        await self._finish_generation_task(
            task_id,
            engine,
            chapters_generated=total_successful,
            chapters_failed=total_failed,
            statistics=stats,
            completion_message="顺序生成任务已完成。",
        )
        
        logger.info(f"✅ 顺序生成完成: {total_successful}章成功, {total_failed}章失败")
        
    async def _execute_concurrent_generation(
        self,
        task_id: str,
        config: GenerationConfig,
        start_chapter: int = 1
    ):
        """并发生成（适合短篇作品）"""
        engine = ChapterGenerationEngine(config)
        self._task_engines[task_id] = engine
        semaphore = asyncio.Semaphore(config.max_concurrent)
        completed_chapters = await self._get_completed_chapters(task_id)
        chapter_timeout = self._chapter_timeout_seconds(config)
        
        async def generate_with_semaphore(chapter_num: int):
            async with semaphore:
                if chapter_num in completed_chapters:
                    return "skipped"

                if not self._running:
                    return None

                await self._wait_if_paused(task_id)
                
                try:
                    result = await asyncio.wait_for(
                        engine.generate_single_chapter(
                            chapter_number=chapter_num,
                            novel_id=config.novel_id
                        ),
                        timeout=chapter_timeout
                    )
                except asyncio.TimeoutError:
                    logger.error(f"第{chapter_num}章生成超时（{chapter_timeout:g}秒），跳过")
                    result = None
                
                if result:
                    completed_chapters.add(chapter_num)
                    self._stash_lifecycle(
                        f"{config.novel_id}_ch{chapter_num}",
                        result.get("lifecycle")
                    )
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_completed=chapter_num
                    )
                    await self._record_task_event(
                        task_id,
                        "chapter_completed",
                        chapter_number=chapter_num,
                        message=f"第{chapter_num}章生成完成。",
                        payload=self._chapter_completed_payload(result),
                    )
                else:
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_failed=chapter_num
                    )
                    await self._record_task_event(
                        task_id,
                        "chapter_failed",
                        severity="warning",
                        chapter_number=chapter_num,
                        message=f"第{chapter_num}章生成失败或超时。",
                        payload={
                            "error_category": "timeout_or_empty_result",
                            "chapter_timeout_seconds": chapter_timeout,
                        },
                    )
                
                if self._should_save_checkpoint(chapter_num, config):
                    await self._async_save_checkpoint(task_id, engine)
                
                return result
        
        chapter_numbers = list(range(start_chapter, config.total_chapters + 1))
        
        tasks = [
            generate_with_semaphore(num)
            for num in chapter_numbers
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        successful = sum(1 for r in results if r and not isinstance(r, Exception) and r != "skipped")
        failed = sum(1 for r in results if not r or isinstance(r, Exception))
        
        stats = engine.get_statistics()
        await self._finish_generation_task(
            task_id,
            engine,
            chapters_generated=successful,
            chapters_failed=failed,
            statistics=stats,
            completion_message="并发生成任务已完成。",
        )
        
        logger.info(f"✅ 并发生成完成: {successful}章成功, {failed}章失败")
        
    async def _get_completed_chapters(self, task_id: str) -> set[int]:
        progress = await progress_tracker.get_progress(task_id)
        if not progress:
            return set()
        return set(progress.completed_chapters)

    async def _finish_generation_task(
        self,
        task_id: str,
        engine: ChapterGenerationEngine,
        *,
        chapters_generated: int,
        chapters_failed: int,
        statistics: Dict,
        completion_message: str,
    ):
        progress = await progress_tracker.get_progress(task_id)
        failed_numbers = sorted(set(progress.failed_chapters if progress else []))
        completed_numbers = sorted(set(progress.completed_chapters if progress else []))
        has_failed_chapters = bool(failed_numbers)
        final_status = (
            TaskStatus.COMPLETED_WITH_ISSUES
            if has_failed_chapters
            else TaskStatus.COMPLETED
        )

        await progress_tracker.complete_task(task_id, status=final_status)
        await self._persist_task_progress(task_id)

        payload = {
            "chapters_generated": chapters_generated,
            "chapters_failed": chapters_failed,
            "completed_chapter_numbers": completed_numbers,
            "failed_chapter_numbers": failed_numbers,
        }
        await self._record_task_event(
            task_id,
            "task_completed_with_issues" if has_failed_chapters else "task_completed",
            severity="warning" if has_failed_chapters else "info",
            message=(
                f"{completion_message} 仍有失败章节，可从断点恢复后重试。"
                if has_failed_chapters
                else completion_message
            ),
            payload=payload,
        )

        if has_failed_chapters:
            await self._async_save_checkpoint(task_id, engine)
        else:
            self._checkpoint_manager.delete_checkpoint(task_id)

        await self._save_generation_report(task_id, {
            "success": not has_failed_chapters,
            "status": final_status.value,
            "chapters_generated": chapters_generated,
            "chapters_failed": chapters_failed,
            "completed_chapter_numbers": completed_numbers,
            "failed_chapter_numbers": failed_numbers,
            "statistics": statistics,
        })

    @staticmethod
    def _should_save_checkpoint(chapter_num: int, config: GenerationConfig) -> bool:
        return chapter_num % config.checkpoint_interval == 0
    
    async def _save_volumes_to_db(self, novel_id: str, volumes: list):
        """保存卷结构到数据库"""
        from web.database import get_connection
        import uuid
        
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                for vol in volumes:
                    vol_id = str(uuid.uuid4())
                    # 纪实七卷本支撑：core_positioning/story_types/volume_theme 用 getattr 兜底，
                    # 老调用方传 dict 或无此字段的 VolumeConfig 时回退空字符串，网文卷不受影响
                    core_positioning = getattr(vol, 'core_positioning', '') or ''
                    story_types = getattr(vol, 'story_types', '') or ''
                    volume_theme = getattr(vol, 'volume_theme', '') or ''
                    cursor.execute("""
                        INSERT OR REPLACE INTO volumes (id, novel_id, volume_number, title, outline, start_chapter, end_chapter, core_positioning, story_types, volume_theme)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (vol_id, novel_id, vol.volume_number, vol.title, vol.outline, vol.start_chapter, vol.end_chapter, core_positioning, story_types, volume_theme))
        except Exception as e:
            logger.error(f"保存卷信息失败: {e}")

    def _save_checkpoint_sync(self, task_id: str, engine: ChapterGenerationEngine):
        """同步保存检查点"""
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                asyncio.create_task(self._async_save_checkpoint(task_id, engine))
            else:
                loop.run_until_complete(self._async_save_checkpoint(task_id, engine))
        except RuntimeError:
            pass
    
    async def _async_save_checkpoint(self, task_id: str, engine: ChapterGenerationEngine):
        """异步保存检查点"""
        progress = await progress_tracker.get_progress(task_id)
        
        if progress:
            context = {
                "novel_id": engine.config.novel_id,
                "config": _model_to_dict(engine.config),
                "engine_stats": engine.get_statistics(),
                "quality_results": {
                    k: _model_to_dict(v) for k, v in engine.quality_results.items()
                }
            }
            
            self._checkpoint_manager.save_checkpoint(task_id, progress, context)
    
    async def _on_progress_update(self, task_id: str, progress: TaskProgress):
        """进度更新回调（用于WebSocket推送）"""
        await self._persist_task_progress(task_id, progress)

        # 通过WebSocket推送进度
        progress_data = {
            "task_id": task_id,
            "status": progress.status.value,
            "progress_percent": progress.progress_percent,
            "current_chapter": progress.current_chapter,
            "total_chapters": progress.total_chapters,
            "completed_chapters": len(progress.completed_chapters),
            "failed_chapters": len(progress.failed_chapters),
            "completed_chapter_numbers": progress.completed_chapters,
            "failed_chapter_numbers": progress.failed_chapters,
            "estimated_time_remaining": progress.estimated_time_remaining,
        }
        
        await websocket_manager.send_progress_update(task_id, progress_data)
        
        logger.debug(
            f"进度更新: {task_id} - "
            f"{progress.progress_percent:.1f}% "
            f"({len(progress.completed_chapters)}/{progress.total_chapters})"
        )

    async def _persist_task_progress(self, task_id: str, progress: Optional[TaskProgress] = None):
        """Persist a safe task snapshot to SQLite."""
        progress = progress or await progress_tracker.get_progress(task_id)
        if not progress:
            return
        try:
            self._task_store.upsert_task_snapshot(
                task_id,
                self._task_configs.get(task_id),
                progress,
            )
            lease_owner = self._task_lease_owners.get(task_id)
            if lease_owner:
                self._task_store.refresh_task_lease(task_id, lease_owner=lease_owner)
        except Exception as exc:
            logger.warning(f"持久化生成任务快照失败: {task_id} {exc}")

    async def _heartbeat_task_lease(self, task_id: str, lease_owner: str):
        """Refresh a generation task lease while long LLM calls are in flight."""

        while True:
            await asyncio.sleep(TASK_LEASE_HEARTBEAT_SECONDS)
            refreshed = self._task_store.refresh_task_lease(
                task_id,
                lease_owner=lease_owner,
            )
            if not refreshed:
                return

    async def _release_task_lease(self, task_id: str):
        heartbeat = self._task_lease_heartbeats.pop(task_id, None)
        if heartbeat:
            heartbeat.cancel()
            await asyncio.gather(heartbeat, return_exceptions=True)
        lease_owner = self._task_lease_owners.pop(task_id, None)
        if lease_owner:
            try:
                self._task_store.release_task_lease(task_id, lease_owner=lease_owner)
            except Exception as exc:
                logger.warning(f"释放生成任务租约失败: {task_id} {exc}")

    async def _record_task_event(
        self,
        task_id: str,
        event_type: str,
        *,
        severity: str = "info",
        chapter_number: Optional[int] = None,
        message: str = "",
        payload: Optional[Dict] = None,
    ):
        config = self._task_configs.get(task_id)
        try:
            self._task_store.record_event(
                task_id,
                event_type,
                novel_id=config.novel_id if config else None,
                severity=severity,
                chapter_number=chapter_number,
                message=message,
                payload=payload or {},
            )
        except Exception as exc:
            logger.warning(f"记录生成任务事件失败: {task_id} {event_type} {exc}")

    @staticmethod
    def _chapter_completed_payload(result: Dict) -> Dict:
        payload: Dict = {}
        story_scale_quality = result.get("story_scale_quality") if result else None
        if story_scale_quality:
            payload["story_scale_quality"] = story_scale_quality
        publish_compliance = result.get("publish_compliance") if result else None
        if publish_compliance:
            payload["publish_compliance"] = publish_compliance
        manuscript_integrity = result.get("manuscript_integrity") if result else None
        if manuscript_integrity:
            payload["manuscript_integrity"] = manuscript_integrity
        chapter_result_contract = result.get("chapter_result_contract") if result else None
        if chapter_result_contract:
            payload["chapter_result_contract"] = chapter_result_contract
        chapter_plan_contract = result.get("chapter_plan_contract") if result else None
        if chapter_plan_contract:
            payload["chapter_plan_contract"] = chapter_plan_contract
        return payload

    @staticmethod
    def _classify_error(error: BaseException) -> str:
        text = str(error).lower()
        if isinstance(error, asyncio.TimeoutError) or "timeout" in text or "超时" in text:
            return "timeout"
        if "rate" in text or "429" in text or "频繁" in text:
            return "rate_limit"
        if "api" in text or "llm" in text or "provider" in text:
            return "provider"
        if "database" in text or "sqlite" in text:
            return "database"
        return "unknown"
    
    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        progress = await progress_tracker.get_progress(task_id)
        
        if not progress:
            persisted = self._task_store.get_task(task_id)
            if not persisted:
                return None
            persisted.update(self._task_reliability_fields_from_snapshot(task_id, persisted))
            persisted.update(self._task_store.event_summary(task_id))
            return persisted
        status = progress.status.value
        task = self._tasks.get(task_id)
        
        return {
            "task_id": task_id,
            "novel_id": self._task_configs.get(task_id).novel_id if task_id in self._task_configs else None,
            "status": status,
            "is_done": status in {
                TaskStatus.COMPLETED.value,
                TaskStatus.COMPLETED_WITH_ISSUES.value,
                TaskStatus.FAILED.value,
                TaskStatus.CANCELLED.value,
            },
            "can_control": bool(task and not task.done()),
            "persisted": bool(self._task_store.get_task(task_id)),
            "recovered_from_db": False,
            "progress_percent": progress.progress_percent,
            "current_chapter": progress.current_chapter,
            "total_chapters": progress.total_chapters,
            "completed_chapters": len(progress.completed_chapters),
            "failed_chapters": len(progress.failed_chapters),
            "completed_chapter_numbers": progress.completed_chapters,
            "failed_chapter_numbers": progress.failed_chapters,
            "estimated_time_remaining": progress.estimated_time_remaining,
            "started_at": progress.started_at.isoformat() if progress.started_at else None,
            **self._task_reliability_fields(task_id, progress, status),
            "completed_at": progress.completed_at.isoformat() if progress.completed_at else None,
                "error_message": progress.error_message,
            **self._task_store.event_summary(task_id),
        }
    
    async def get_all_tasks(self) -> list:
        """获取所有任务列表"""
        tasks = []
        seen_task_ids = set()
        for task_id, task in self._tasks.items():
            seen_task_ids.add(task_id)
            task_done = task.done() if task else True
            progress = await progress_tracker.get_progress(task_id)
            status = progress.status.value if progress else ("completed" if task_done else "running")
            task_config = self._task_configs.get(task_id)
            tasks.append({
                "task_id": task_id,
                "novel_id": task_config.novel_id if task_config else None,
                "status": status,
                "is_done": task_done,
                "can_control": not task_done,
                "persisted": bool(self._task_store.get_task(task_id)),
                "recovered_from_db": False,
                "progress_percent": progress.progress_percent if progress else 100.0 if task_done else 0.0,
                "current_chapter": progress.current_chapter if progress else 0,
                "total_chapters": progress.total_chapters if progress else 0,
                "completed_chapters": len(progress.completed_chapters) if progress else 0,
                "failed_chapters": len(progress.failed_chapters) if progress else 0,
                "completed_chapter_numbers": progress.completed_chapters if progress else [],
                "failed_chapter_numbers": progress.failed_chapters if progress else [],
                "estimated_time_remaining": progress.estimated_time_remaining if progress else None,
                "started_at": progress.started_at.isoformat() if progress and progress.started_at else None,
                **self._task_reliability_fields(task_id, progress, status),
                "completed_at": progress.completed_at.isoformat() if progress and progress.completed_at else None,
                "error_message": progress.error_message if progress else None,
                **self._task_store.event_summary(task_id),
            })
        for persisted in self._task_store.list_tasks():
            task_id = persisted["task_id"]
            if task_id in seen_task_ids:
                continue
            persisted.update(self._task_reliability_fields_from_snapshot(task_id, persisted))
            persisted.update(self._task_store.event_summary(task_id))
            tasks.append(persisted)
        return tasks

    async def get_phase_overview(self, task_id: str) -> Optional[Dict]:
        """获取生成任务的阶段概览 — 基于 lifecycle tracker 和 task registry"""
        progress = await progress_tracker.get_progress(task_id)
        if not progress:
            return None
        config = self._task_configs.get(task_id)
        novel_id = config.novel_id if config else None

        current_chapter = progress.current_chapter or 0
        total_chapters = progress.total_chapters or 0
        status = progress.status.value if hasattr(progress.status, 'value') else str(progress.status)
        story_scale_health_check = None
        try:
            from web.api.services.story_scale_health_schedule import build_story_scale_health_schedule
            story_scale_health_check = build_story_scale_health_schedule(
                current_chapter=current_chapter or 1,
                total_chapters=total_chapters or 1,
                long_serial_mode=bool(getattr(config, "long_serial_mode", False)),
                volumes=list(getattr(config, "volumes", []) or []),
            )
        except Exception as exc:
            logger.warning(f"生成阶段体检调度建议失败: {task_id} {exc}")

        phase_label_map = {
            "prepare_context": "准备上下文",
            "generate": "AI 生成",
            "rule_audit": "规则审查",
            "quality_check": "质量检查",
            "postprocess": "后处理",
            "save": "保存完成",
        }

        phases = []
        error_summary = None
        retry_count = 0
        quality_score = None
        phase_review_gate = None

        if novel_id:
            from web.api.services.chapter_task_registry import ChapterTaskRegistry
            key = ChapterTaskRegistry.make_task_id(novel_id, current_chapter)

            engine = self.get_engine(task_id)
            active_lifecycle = engine.get_lifecycle(key) if engine else None
            completed_lifecycle = self._completed_lifecycles.get(key)
            lifecycle = active_lifecycle or completed_lifecycle

            lifecycle_phase_states = {}
            lifecycle_phase_details = {}
            active_phase = None

            if lifecycle and lifecycle.get("timeline"):
                retry_count = lifecycle.get("retry_count", 0)
                for evt in lifecycle["timeline"]:
                    ph = evt.get("phase", "")
                    st = evt.get("status", "")
                    if ph in phase_label_map:
                        if st in {"completed", "failed"}:
                            lifecycle_phase_states[ph] = st
                        elif st == "started":
                            lifecycle_phase_states[ph] = "active"
                        if st == "failed":
                            err = evt.get("error_summary", "")
                            if err and not error_summary:
                                error_summary = err
                        score = evt.get("overall_score")
                        if score is not None:
                            quality_score = score
                        if st in {"completed", "failed", "started"}:
                            detail = lifecycle_phase_details.setdefault(ph, {})
                            duration_ms = evt.get("duration_ms")
                            if duration_ms is not None:
                                detail["duration_ms"] = duration_ms
                            for score_field in (
                                "overall_score",
                                "ai_score",
                                "coherence_score",
                                "consistency_score",
                            ):
                                score_value = evt.get(score_field)
                                if score_value is not None:
                                    detail[score_field] = score_value

            if engine:
                phase_aliases = {
                    "rate_limited": "prepare_context",
                    "context_fork": "prepare_context",
                    "generating": "generate",
                    "quality_check": "quality_check",
                    "saving": "save",
                    "completed": "save",
                }
                active_tasks = engine.get_active_tasks()
                for task_data in active_tasks.values():
                    if task_data.get("chapter_number") == current_chapter:
                        active_phase = phase_aliases.get(task_data.get("phase"), task_data.get("phase"))
                        if active_phase and active_phase not in lifecycle_phase_states:
                            lifecycle_phase_states[active_phase] = "active"
                        break

            phase_order = list(phase_label_map.keys())
            past_completed = True
            for ph in phase_order:
                state = lifecycle_phase_states.get(ph, "pending")
                phase_item = {
                    "phase": ph,
                    "label": phase_label_map[ph],
                    "status": state if state in {"completed", "failed", "active"} else "pending",
                }
                phase_item.update(lifecycle_phase_details.get(ph, {}))
                if state == "completed":
                    phases.append(phase_item)
                elif state == "failed":
                    phases.append(phase_item)
                    past_completed = False
                elif state == "active":
                    phases.append(phase_item)
                    past_completed = False
                else:
                    phases.append(phase_item)

            if not lifecycle:
                phases = [{"phase": ph, "label": phase_label_map[ph], "status": "pending"} for ph in phase_order]

        recent_events = []
        try:
            recent_events = self._task_store.list_events(task_id, limit=20)
        except Exception as exc:
            logger.warning(f"读取生成任务事件失败: {task_id} {exc}")

        try:
            phase_review_completed = None
            task_started = None
            for event in recent_events:
                event_type = event.get("event_type")
                if event_type == "phase_review_completed" and not phase_review_completed:
                    phase_review_completed = event
                elif event_type == "task_started" and not task_started:
                    task_started = event

            if phase_review_completed:
                payload = phase_review_completed.get("payload") or {}
                completed_ids = payload.get("completed_item_ids") or []
                phase_review_gate = {
                    "status": "released",
                    "label": "阶段复核已完成，已放行下一批",
                    "message": "阶段闸门已通过，后端已允许继续扩大下一批。",
                    "start_chapter": int(payload.get("start_chapter") or 0),
                    "end_chapter": int(payload.get("end_chapter") or 0),
                    "completed": True,
                    "released": True,
                    "required": False,
                    "completed_count": len(completed_ids) if isinstance(completed_ids, list) else 0,
                    "required_count": int(payload.get("required_count") or 5),
                    "completed_item_ids": completed_ids if isinstance(completed_ids, list) else [],
                    "event_created_at": phase_review_completed.get("created_at") or "",
                    "content_included": False,
                    "llm_calls": False,
                }
            elif task_started:
                payload = task_started.get("payload") or {}
                try:
                    start_chapter = int(payload.get("start_chapter") or 1)
                except (TypeError, ValueError):
                    start_chapter = 1
                try:
                    end_chapter = int(payload.get("total_chapters") or total_chapters or current_chapter or 0)
                except (TypeError, ValueError):
                    end_chapter = int(total_chapters or current_chapter or 0)
                try:
                    chapter_length = int(
                        payload.get("chapter_length")
                        or getattr(config, "chapter_length", 3000)
                        or 3000
                    )
                except (TypeError, ValueError):
                    chapter_length = 3000
                try:
                    target_total_chapters = max(
                        end_chapter,
                        int(getattr(config, "total_chapters", None) or total_chapters or end_chapter or 1),
                    )
                except (TypeError, ValueError):
                    target_total_chapters = max(end_chapter, int(total_chapters or end_chapter or 1))
                long_serial_mode = bool(
                    payload.get("long_serial_mode", getattr(config, "long_serial_mode", False))
                )
                from web.api.services.generation_run_strategy import build_generation_run_strategy

                strategy = build_generation_run_strategy(
                    total_chapters=target_total_chapters,
                    written_chapters=min(max(end_chapter, 0), max(target_total_chapters, 1)),
                    chapter_length=chapter_length,
                    long_serial_mode=long_serial_mode,
                )
                manual_review_every = int(strategy.get("manual_review_every_chapters") or 0)
                terminal = status in {"completed", "completed_with_issues", "failed", "cancelled"}
                phase_gate_due = (
                    terminal
                    and strategy.get("mode") in {"long_form", "mega_serial"}
                    and manual_review_every > 0
                    and end_chapter > 0
                    and end_chapter < target_total_chapters
                    and end_chapter % manual_review_every == 0
                )
                if phase_gate_due:
                    phase_review_gate = {
                        "status": "pending",
                        "label": "待阶段复核",
                        "message": "已到达阶段闸门，需完成人物状态、伏笔债务、主线漂移、失败恢复和发布合规复核。",
                        "start_chapter": start_chapter,
                        "end_chapter": end_chapter,
                        "completed": False,
                        "released": False,
                        "required": True,
                        "completed_count": 0,
                        "required_count": 5,
                        "completed_item_ids": [],
                        "event_created_at": "",
                        "content_included": False,
                        "llm_calls": False,
                    }
        except Exception as exc:
            logger.warning(f"读取阶段复核闸门状态失败: {task_id} {exc}")

        story_scale_quality_events = []
        try:
            for event in recent_events:
                payload = event.get("payload") or {}
                story_scale_quality = payload.get("story_scale_quality") or {}
                warning_count = int(story_scale_quality.get("warning_count") or 0)
                if warning_count <= 0:
                    continue
                story_scale_quality_events.append({
                    "chapter_number": event.get("chapter_number"),
                    "mode": story_scale_quality.get("mode", ""),
                    "label": story_scale_quality.get("label", ""),
                    "stage": story_scale_quality.get("stage", ""),
                    "warning_count": warning_count,
                    "issues": [
                        {
                            "type": issue.get("type", ""),
                            "severity": issue.get("severity", "warning"),
                            "description": issue.get("description", ""),
                            "suggestion": issue.get("suggestion", ""),
                        }
                        for issue in list(story_scale_quality.get("issues") or [])[:3]
                        if isinstance(issue, dict)
                    ],
                })
                if len(story_scale_quality_events) >= 5:
                    break
        except Exception as exc:
            logger.warning(f"读取分型质量事件失败: {task_id} {exc}")

        return {
            "task_id": task_id,
            "status": status,
            "current_chapter": current_chapter,
            "total_chapters": total_chapters,
            "completed_chapters": len(progress.completed_chapters),
            "failed_chapters": len(progress.failed_chapters),
            "retry_count": retry_count,
            "quality_score": quality_score,
            "error_summary": error_summary,
            "phases": phases,
            "story_scale_quality_events": story_scale_quality_events,
            "story_scale_health_check": story_scale_health_check,
            "phase_review_gate": phase_review_gate,
        }

    def _task_reliability_fields(self, task_id: str, progress: Optional[TaskProgress], status: str) -> Dict:
        now = datetime.now()
        last_update = progress.last_update_at if progress and progress.last_update_at else None
        started_at = progress.started_at if progress and progress.started_at else None
        completed_at = progress.completed_at if progress and progress.completed_at else None
        seconds_since_update = int((now - last_update).total_seconds()) if last_update else None
        runtime_end = completed_at or now
        runtime_seconds = int((runtime_end - started_at).total_seconds()) if started_at else None
        is_stale = (
            status in {TaskStatus.PENDING.value, TaskStatus.RUNNING.value}
            and seconds_since_update is not None
            and seconds_since_update > TASK_STALE_AFTER_SECONDS
        )
        checkpoint = self._checkpoint_manager.load_checkpoint(task_id)
        checkpoint_summary = self._checkpoint_summary(checkpoint)
        is_resumable = self._is_resumable_status(status, checkpoint_summary["has_checkpoint"])
        recovery_hint = self._recovery_hint(status, is_stale, checkpoint_summary["has_checkpoint"])
        persisted = self._task_store.get_task(task_id) or {}
        return {
            "last_update_at": last_update.isoformat() if last_update else None,
            "seconds_since_update": seconds_since_update,
            "runtime_seconds": runtime_seconds,
            "stale_after_seconds": TASK_STALE_AFTER_SECONDS,
            "lease": persisted.get("lease") or {"leased": False, "expires_at": ""},
            "lease_seconds": GENERATION_TASK_LEASE_SECONDS,
            "is_stale": is_stale,
            "has_checkpoint": checkpoint_summary["has_checkpoint"],
            "is_resumable": is_resumable,
            "checkpoint_saved_at": checkpoint_summary["saved_at"],
            "checkpoint_completed_chapters": checkpoint_summary["completed_chapters"],
            "checkpoint_total_chapters": checkpoint_summary["total_chapters"],
            "recovery_hint": recovery_hint,
        }

    def _task_reliability_fields_from_snapshot(self, task_id: str, snapshot: Dict) -> Dict:
        now = datetime.now()
        last_update = self._parse_datetime(snapshot.get("last_update_at") or snapshot.get("updated_at"))
        started_at = self._parse_datetime(snapshot.get("started_at"))
        completed_at = self._parse_datetime(snapshot.get("completed_at"))
        status = snapshot.get("status") or "unknown"
        seconds_since_update = int((now - last_update).total_seconds()) if last_update else None
        runtime_end = completed_at or now
        runtime_seconds = int((runtime_end - started_at).total_seconds()) if started_at else None
        is_stale = (
            status in {TaskStatus.PENDING.value, TaskStatus.RUNNING.value, TaskStatus.PAUSED.value}
            and seconds_since_update is not None
            and seconds_since_update > TASK_STALE_AFTER_SECONDS
        )
        checkpoint = self._checkpoint_manager.load_checkpoint(task_id)
        checkpoint_summary = self._checkpoint_summary(checkpoint)
        is_resumable = self._is_resumable_status(status, checkpoint_summary["has_checkpoint"])
        recovery_hint = self._recovery_hint(status, is_stale, checkpoint_summary["has_checkpoint"])
        return {
            "seconds_since_update": seconds_since_update,
            "runtime_seconds": runtime_seconds,
            "stale_after_seconds": TASK_STALE_AFTER_SECONDS,
            "lease_seconds": GENERATION_TASK_LEASE_SECONDS,
            "is_stale": is_stale,
            "has_checkpoint": checkpoint_summary["has_checkpoint"],
            "is_resumable": is_resumable,
            "checkpoint_saved_at": checkpoint_summary["saved_at"],
            "checkpoint_completed_chapters": checkpoint_summary["completed_chapters"],
            "checkpoint_total_chapters": checkpoint_summary["total_chapters"],
            "recovery_hint": recovery_hint,
        }

    @staticmethod
    def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            normalized = value.replace("Z", "+00:00")
            parsed = datetime.fromisoformat(normalized)
            if parsed.tzinfo:
                return parsed.astimezone().replace(tzinfo=None)
            return parsed
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _is_resumable_status(status: str, has_checkpoint: bool) -> bool:
        return bool(
            has_checkpoint
            and status in {
                TaskStatus.PENDING.value,
                TaskStatus.RUNNING.value,
                TaskStatus.PAUSED.value,
                TaskStatus.COMPLETED_WITH_ISSUES.value,
                TaskStatus.FAILED.value,
                TaskStatus.CANCELLED.value,
            }
        )

    @staticmethod
    def _checkpoint_summary(checkpoint: Optional[Dict]) -> Dict:
        if not checkpoint:
            return {
                "has_checkpoint": False,
                "saved_at": None,
                "completed_chapters": 0,
                "total_chapters": 0,
            }
        progress = checkpoint.get("progress", {}) or {}
        completed = progress.get("completed_chapters", [])
        if isinstance(completed, int):
            completed_count = max(completed, 0)
        elif isinstance(completed, list):
            completed_count = len(completed)
        else:
            completed_count = 0
        return {
            "has_checkpoint": True,
            "saved_at": checkpoint.get("saved_at"),
            "completed_chapters": completed_count,
            "total_chapters": int(progress.get("total_chapters") or 0),
        }

    @staticmethod
    def _recovery_hint(status: str, is_stale: bool, has_checkpoint: bool) -> str:
        if is_stale and has_checkpoint:
            return "任务心跳超时，可优先使用最近断点恢复。"
        if is_stale:
            return "任务心跳超时，建议检查服务日志后决定是否重新生成。"
        if status == TaskStatus.PAUSED.value and has_checkpoint:
            return "任务已暂停，可继续任务或从断点恢复。"
        if status == TaskStatus.COMPLETED_WITH_ISSUES.value and has_checkpoint:
            return "任务已完成但存在失败章节，可从断点恢复后重试失败章节。"
        if status in {TaskStatus.FAILED.value, TaskStatus.CANCELLED.value} and has_checkpoint:
            return "任务未完成但存在断点，可恢复后继续生成。"
        if has_checkpoint:
            return "存在断点，可作为恢复保险。"
        return ""
    
    async def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        
        if not task.done():
            task.cancel()
            await progress_tracker.update_progress(
                task_id,
                current_chapter=None,
                status=TaskStatus.CANCELLED,
            )
            await self._persist_task_progress(task_id)
            await self._record_task_event(
                task_id,
                "task_cancel_requested",
                severity="warning",
                message="用户请求取消任务。",
            )
            logger.info(f"任务 {task_id} 已取消")
            return True
        
        return False
    
    async def pause_task(self, task_id: str) -> bool:
        """暂停任务"""
        if task_id not in self._tasks or task_id not in self._pause_events:
            return False
        
        task = self._tasks[task_id]
        if task.done():
            return False
        
        self._pause_events[task_id].clear()
        await progress_tracker.update_progress(
            task_id,
            current_chapter=None,
            status=TaskStatus.PAUSED,
        )
        await self._record_task_event(
            task_id,
            "task_paused",
            severity="warning",
            message="任务已暂停。",
        )
        logger.info(f"任务 {task_id} 已暂停")
        return True
    
    async def resume_task(self, task_id: str) -> bool:
        """恢复任务"""
        if task_id not in self._tasks or task_id not in self._pause_events:
            return False

        task = self._tasks[task_id]
        if task.done():
            return False
        
        self._pause_events[task_id].set()
        await progress_tracker.update_progress(
            task_id,
            current_chapter=None,
            status=TaskStatus.RUNNING,
        )
        await self._record_task_event(
            task_id,
            "task_continued",
            message="任务已继续运行。",
        )
        logger.info(f"任务 {task_id} 已恢复")
        return True

    async def get_task_events(self, task_id: str, limit: int = 50) -> Optional[Dict]:
        """Get diagnostic events for one task."""
        if not await self.get_task_status(task_id):
            return None
        return {
            "task_id": task_id,
            "events": self._task_store.list_events(task_id, limit=limit),
            "summary": self._task_store.event_summary(task_id),
            "content_included": False,
        }
    
    async def _save_generation_report(self, task_id: str, report: Dict):
        """保存生成报告"""
        import json
        import os
        
        report_dir = "data/generation_reports"
        os.makedirs(report_dir, exist_ok=True)
        
        report_file = f"{report_dir}/{task_id}.json"
        
        report_data = {
            "task_id": task_id,
            "generated_at": datetime.now().isoformat(),
            **report
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"生成报告已保存: {report_file}")


# 全局任务管理器实例
task_manager = BackgroundTaskManager()
