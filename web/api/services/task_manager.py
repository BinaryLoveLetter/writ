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
    VolumeConfig
)
from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.websocket_service import websocket_manager

logger = logging.getLogger(__name__)


class BackgroundTaskManager:
    """后台任务管理器"""
    
    def __init__(self):
        self._tasks: Dict[str, asyncio.Task] = {}
        self._checkpoint_manager = CheckpointManager()
        self._running = True
    
    async def start_full_novel_generation(
        self,
        config: GenerationConfig
    ) -> str:
        """
        启动整部小说生成任务
        
        Args:
            config: 生成配置
        
        Returns:
            任务ID
        """
        task_id = generate_task_id()
        
        logger.info(f"🚀 启动小说生成任务: {task_id}")
        logger.info(f"   小说ID: {config.novel_id}")
        logger.info(f"   总章节数: {config.total_chapters}")
        logger.info(f"   并发数: {config.max_concurrent}")
        
        # 创建进度追踪
        await progress_tracker.create_progress(task_id, config.total_chapters)
        
        # 检查是否有断点
        checkpoint = self._checkpoint_manager.load_checkpoint(task_id)
        if checkpoint:
            logger.info(f"发现断点，准备恢复任务...")
            # TODO: 实现断点恢复逻辑
        
        # 创建后台任务
        task = asyncio.create_task(
            self._execute_generation(task_id, config)
        )
        
        self._tasks[task_id] = task
        
        # 注册进度回调（用于WebSocket推送）
        progress_tracker.register_callback(
            task_id,
            lambda progress: self._on_progress_update(task_id, progress)
        )
        
        return task_id
    
    async def _execute_generation(
        self,
        task_id: str,
        config: GenerationConfig
    ):
        """执行生成任务"""
        try:
            await progress_tracker.update_progress(
                task_id,
                current_chapter=0,
                status=TaskStatus.RUNNING
            )
            
            if config.volumes:
                await self._execute_volume_generation(task_id, config)
            elif config.sequential_generation:
                await self._execute_sequential_generation(task_id, config)
            else:
                await self._execute_concurrent_generation(task_id, config)
            
        except asyncio.CancelledError:
            logger.warning(f"⚠️ 任务 {task_id} 被取消")
            await progress_tracker.update_progress(
                task_id,
                current_chapter=None,
                status=TaskStatus.CANCELLED
            )
        
        except Exception as e:
            logger.error(f"❌ 任务 {task_id} 失败: {e}", exc_info=True)
            await progress_tracker.fail_task(task_id, str(e))
            
            await self._save_generation_report(task_id, {
                "success": False,
                "error": str(e)
            })
    
    async def _execute_volume_generation(
        self,
        task_id: str,
        config: GenerationConfig
    ):
        """分卷顺序生成（适合百万字长篇）"""
        engine = ChapterGenerationEngine(config)
        total_successful = 0
        total_failed = 0
        
        for volume in config.volumes:
            if not self._running:
                break
            
            logger.info(f"📖 开始生成第{volume.volume_number}卷《{volume.title}》")
            
            await self._save_volumes_to_db(config.novel_id, [volume])
            
            for chapter_num in range(volume.start_chapter, volume.end_chapter + 1):
                if not self._running:
                    break
                
                result = await engine.generate_single_chapter(
                    chapter_number=chapter_num,
                    novel_id=config.novel_id
                )
                
                if result:
                    total_successful += 1
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_completed=chapter_num
                    )
                else:
                    total_failed += 1
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_failed=chapter_num
                    )
                
                if chapter_num % 5 == 0:
                    self._save_checkpoint_sync(task_id, engine)
            
            if config.enable_volume_summary:
                logger.info(f"📝 生成第{volume.volume_number}卷摘要...")
                await engine.generate_volume_summary(
                    config.novel_id, volume.volume_number
                )
        
        stats = engine.get_statistics()
        await progress_tracker.complete_task(task_id)
        self._checkpoint_manager.delete_checkpoint(task_id)
        
        logger.info(f"✅ 分卷生成完成: {total_successful}章成功, {total_failed}章失败")
        
        await self._save_generation_report(task_id, {
            "success": True,
            "chapters_generated": total_successful,
            "chapters_failed": total_failed,
            "statistics": stats
        })
    
    async def _execute_sequential_generation(
        self,
        task_id: str,
        config: GenerationConfig
    ):
        """顺序生成（适合20万字以上作品）"""
        engine = ChapterGenerationEngine(config)
        total_successful = 0
        total_failed = 0
        
        for chapter_num in range(1, config.total_chapters + 1):
            if not self._running:
                break
            
            result = await engine.generate_single_chapter(
                chapter_number=chapter_num,
                novel_id=config.novel_id
            )
            
            if result:
                total_successful += 1
                await progress_tracker.update_progress(
                    task_id,
                    current_chapter=chapter_num,
                    chapter_completed=chapter_num
                )
            else:
                total_failed += 1
                await progress_tracker.update_progress(
                    task_id,
                    current_chapter=chapter_num,
                    chapter_failed=chapter_num
                )
            
            if chapter_num % 5 == 0:
                self._save_checkpoint_sync(task_id, engine)
        
        stats = engine.get_statistics()
        await progress_tracker.complete_task(task_id)
        self._checkpoint_manager.delete_checkpoint(task_id)
        
        logger.info(f"✅ 顺序生成完成: {total_successful}章成功, {total_failed}章失败")
        
        await self._save_generation_report(task_id, {
            "success": True,
            "chapters_generated": total_successful,
            "chapters_failed": total_failed,
            "statistics": stats
        })
    
    async def _execute_concurrent_generation(
        self,
        task_id: str,
        config: GenerationConfig
    ):
        """并发生成（适合短篇作品）"""
        engine = ChapterGenerationEngine(config)
        semaphore = asyncio.Semaphore(config.max_concurrent)
        
        async def generate_with_semaphore(chapter_num: int):
            async with semaphore:
                if not self._running:
                    return None
                
                result = await engine.generate_single_chapter(
                    chapter_number=chapter_num,
                    novel_id=config.novel_id
                )
                
                if result:
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_completed=chapter_num
                    )
                else:
                    await progress_tracker.update_progress(
                        task_id,
                        current_chapter=chapter_num,
                        chapter_failed=chapter_num
                    )
                
                if chapter_num % 5 == 0:
                    self._save_checkpoint_sync(task_id, engine)
                
                return result
        
        chapter_numbers = list(range(1, config.total_chapters + 1))
        
        tasks = [
            generate_with_semaphore(num)
            for num in chapter_numbers
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        successful = sum(1 for r in results if r and not isinstance(r, Exception))
        failed = config.total_chapters - successful
        
        stats = engine.get_statistics()
        await progress_tracker.complete_task(task_id)
        self._checkpoint_manager.delete_checkpoint(task_id)
        
        logger.info(f"✅ 并发生成完成: {successful}章成功, {failed}章失败")
        
        await self._save_generation_report(task_id, {
            "success": True,
            "chapters_generated": successful,
            "chapters_failed": failed,
            "statistics": stats
        })
    
    async def _save_volumes_to_db(self, novel_id: str, volumes: list):
        """保存卷结构到数据库"""
        from web.database import get_connection
        import uuid
        
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            for vol in volumes:
                vol_id = str(uuid.uuid4())
                cursor.execute("""
                    INSERT OR REPLACE INTO volumes (id, novel_id, volume_number, title, outline, start_chapter, end_chapter)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (vol_id, novel_id, vol.volume_number, vol.title, vol.outline, vol.start_chapter, vol.end_chapter))
            conn.commit()
        finally:
            conn.close()
    
    def _save_checkpoint_sync(self, task_id: str, engine: ChapterGenerationEngine):
        """同步保存检查点"""
        try:
            loop = asyncio.get_event_loop()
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
                "engine_stats": engine.get_statistics(),
                "quality_results": {
                    k: v.dict() for k, v in engine.quality_results.items()
                }
            }
            
            self._checkpoint_manager.save_checkpoint(task_id, progress, context)
    
    async def _on_progress_update(self, task_id: str, progress: TaskProgress):
        """进度更新回调（用于WebSocket推送）"""
        # 通过WebSocket推送进度
        progress_data = {
            "task_id": task_id,
            "status": progress.status.value,
            "progress_percent": progress.progress_percent,
            "current_chapter": progress.current_chapter,
            "total_chapters": progress.total_chapters,
            "completed_chapters": len(progress.completed_chapters),
            "failed_chapters": len(progress.failed_chapters),
            "estimated_time_remaining": progress.estimated_time_remaining,
        }
        
        await websocket_manager.send_progress_update(task_id, progress_data)
        
        logger.debug(
            f"进度更新: {task_id} - "
            f"{progress.progress_percent:.1f}% "
            f"({len(progress.completed_chapters)}/{progress.total_chapters})"
        )
    
    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        progress = await progress_tracker.get_progress(task_id)
        
        if not progress:
            return None
        
        return {
            "task_id": task_id,
            "status": progress.status.value,
            "progress_percent": progress.progress_percent,
            "current_chapter": progress.current_chapter,
            "total_chapters": progress.total_chapters,
            "completed_chapters": len(progress.completed_chapters),
            "failed_chapters": len(progress.failed_chapters),
            "estimated_time_remaining": progress.estimated_time_remaining,
            "started_at": progress.started_at.isoformat() if progress.started_at else None,
            "completed_at": progress.completed_at.isoformat() if progress.completed_at else None
        }
    
    async def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        
        if not task.done():
            task.cancel()
            logger.info(f"任务 {task_id} 已取消")
            return True
        
        return False
    
    async def pause_task(self, task_id: str) -> bool:
        """暂停任务（TODO: 实现）"""
        # 需要更复杂的逻辑来暂停正在运行的协程
        logger.warning("暂停功能暂未实现")
        return False
    
    async def resume_task(self, task_id: str) -> bool:
        """恢复任务（TODO: 实现）"""
        logger.warning("恢复功能暂未实现")
        return False
    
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
