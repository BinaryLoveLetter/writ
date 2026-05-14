"""批次生成执行器。

包装 BackgroundTaskManager，实现 batch-level 调度：
- 顺序执行 batch items（并发 1）
- 单 item 失败隔离（不影响其他 item）
- 协作式暂停/取消
- 状态全量落库（可从数据库恢复）
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)

from web.api.services.novel_generator import (
    GenerationConfig,
    TaskStatus,
    TaskProgress,
    progress_tracker,
)
from web.api.services.generation_batch_store import (
    BATCH_TERMINAL_STATUSES,
    ITEM_TERMINAL_STATUSES,
    GenerationBatchStore,
)


class GenerationBatchExecutor:
    """批次生成执行器。"""

    def __init__(self, task_manager: Any) -> None:
        from web.api.services.task_manager import BackgroundTaskManager

        self._tm: BackgroundTaskManager = task_manager
        self._store = GenerationBatchStore()
        self._active_batches: dict[str, asyncio.Task] = {}
        self._batch_pause_events: dict[str, asyncio.Event] = {}

    def get_store(self) -> GenerationBatchStore:
        return self._store

    async def start_batch(self, batch_id: str) -> dict[str, Any]:
        batch = self._store.get_batch(batch_id)
        if not batch:
            raise LookupError(f"批次不存在: {batch_id}")
        if batch["status"] not in ("pending", "paused"):
            raise ValueError(f"批次状态不可启动: {batch['status']}")
        existing = self._active_batches.get(batch_id)
        if existing and not existing.done():
            raise RuntimeError("批次已在运行中")

        self._store.update_batch_status(batch_id, "running")
        self._batch_pause_events[batch_id] = asyncio.Event()
        self._batch_pause_events[batch_id].set()
        task = asyncio.create_task(self._execute_batch(batch_id))
        self._active_batches[batch_id] = task
        return self._store.get_batch(batch_id) or {}

    async def pause_batch(self, batch_id: str) -> dict[str, Any]:
        batch = self._store.get_batch(batch_id)
        if not batch:
            raise LookupError(f"批次不存在: {batch_id}")
        if batch["status"] != "running":
            raise ValueError(f"批次状态不可暂停: {batch['status']}")
        event = self._batch_pause_events.get(batch_id)
        if event:
            event.clear()
        await self._control_active_items(batch_id, "pause_task", target_status="paused")
        self._store.update_batch_status(batch_id, "paused")
        self._store.record_event(
            batch_id, "batch_paused", message="批次已暂停。"
        )
        return self._store.get_batch(batch_id) or {}

    async def resume_batch(self, batch_id: str) -> dict[str, Any]:
        batch = self._store.get_batch(batch_id)
        if not batch:
            raise LookupError(f"批次不存在: {batch_id}")
        if batch["status"] != "paused":
            raise ValueError(f"批次状态不可恢复: {batch['status']}")
        event = self._batch_pause_events.get(batch_id)
        if event:
            event.set()
        await self._control_active_items(batch_id, "resume_task", target_status="running")
        existing = self._active_batches.get(batch_id)
        if existing and not existing.done():
            self._store.update_batch_status(batch_id, "running")
            self._store.record_event(
                batch_id, "batch_resumed", message="批次已恢复。"
            )
            return self._store.get_batch(batch_id) or {}
        return await self.start_batch(batch_id)

    async def cancel_batch(self, batch_id: str) -> dict[str, Any]:
        batch = self._store.get_batch(batch_id)
        if not batch:
            raise LookupError(f"批次不存在: {batch_id}")
        if batch["status"] in BATCH_TERMINAL_STATUSES:
            raise ValueError(f"批次已终止: {batch['status']}")
        self._store.update_batch_status(batch_id, "cancelling")
        self._store.record_event(
            batch_id, "batch_cancelling", severity="warning", message="批次正在取消..."
        )
        await self._control_active_items(batch_id, "cancel_task", target_status="cancelled")
        bg_task = self._active_batches.get(batch_id)
        if bg_task and not bg_task.done():
            bg_task.cancel()
        else:
            for item in self._store.list_items(batch_id):
                if item["status"] not in ITEM_TERMINAL_STATUSES:
                    self._store.update_item_status(
                        item["item_id"],
                        "cancelled",
                        error_summary="批次取消",
                    )
            self._store.update_batch_status(batch_id, "cancelled")
            self._store.record_event(
                batch_id, "batch_cancelled",
                severity="warning", message="批次已取消。"
            )
        return self._store.get_batch(batch_id) or {}

    async def retry_failed(self, batch_id: str) -> dict[str, Any]:
        batch = self._store.get_batch(batch_id)
        if not batch:
            raise LookupError(f"批次不存在: {batch_id}")
        if batch["status"] not in ("completed_with_issues", "failed", "cancelled", "completed"):
            raise ValueError(f"批次状态不可重试: {batch['status']}")
        items = self._store.list_items(batch_id)
        has_failed = any(it["status"] == "failed" for it in items)
        if not has_failed:
            return batch
        for item in items:
            if item["status"] == "failed":
                self._store.update_item_status(
                    item["item_id"], "pending",
                    error_summary="",
                    completed_chapters=[],
                    failed_chapters=[],
                )
        self._store.update_batch_status(batch_id, "pending")
        self._store.record_event(
            batch_id,
            "batch_retry",
            message=f"重试 {sum(1 for it in items if it['status'] == 'failed')} 个失败 item",
        )
        return await self.start_batch(batch_id)

    async def get_batch_status(self, batch_id: str) -> dict[str, Any] | None:
        batch = self._store.get_batch(batch_id)
        if not batch:
            return None
        items = self._store.list_items(batch_id)
        active = batch_id in self._active_batches and not self._active_batches[batch_id].done()
        return {
            **batch,
            "is_active": active,
            "active_in_process": active and batch_id in self._active_batches,
            "items": items,
            "events": self._store.list_events(batch_id, limit=20),
        }

    async def _control_active_items(
        self,
        batch_id: str,
        method_name: str,
        *,
        target_status: str | None = None,
    ) -> None:
        control = getattr(self._tm, method_name, None)
        for item in self._store.list_items(batch_id):
            if item["status"] not in {"running", "paused"}:
                continue
            task_id = item.get("task_id")
            if not task_id:
                continue
            if callable(control):
                try:
                    result = control(task_id)
                    if asyncio.iscoroutine(result):
                        await result
                except Exception as exc:
                    logger.warning(
                        "批次 item %s 控制底层任务 %s 失败: %s",
                        item["item_id"],
                        method_name,
                        exc,
                    )
            if target_status:
                self._store.update_item_status(
                    item["item_id"],
                    target_status,
                    completed_chapters=item.get("completed_chapters") or [],
                    failed_chapters=item.get("failed_chapters") or [],
                    error_summary="批次取消" if target_status == "cancelled" else "",
                )

    async def _execute_batch(self, batch_id: str) -> None:
        self._store.update_batch_status(batch_id, "running")
        self._store.record_event(
            batch_id, "batch_started", message="批次开始执行。"
        )
        try:
            items = self._store.list_items(batch_id)
            pending_items = [it for it in items if it["status"] not in ITEM_TERMINAL_STATUSES]

            for item in pending_items:
                event = self._batch_pause_events.get(batch_id)
                if event:
                    await event.wait()

                batch_status = self._store.get_batch(batch_id)
                if batch_status and batch_status["status"] in ("cancelling", "cancelled"):
                    break

                self._store.update_item_status(item["item_id"], "running")
                self._store.record_event(
                    batch_id,
                    "item_started",
                    novel_id=item["novel_id"],
                    message=f"开始处理小说: {item['novel_id']}",
                )
                try:
                    await self._execute_item(batch_id, item)
                except asyncio.CancelledError:
                    self._store.update_item_status(
                        item["item_id"], "cancelled",
                        error_summary="批次取消",
                    )
                    self._store.update_batch_status(batch_id, "cancelled")
                    self._store.record_event(
                        batch_id, "batch_cancelled",
                        severity="warning", message="批次已取消。"
                    )
                    return
                except Exception as exc:
                    logger.error(f"批次 item {item['item_id']} 执行失败: {exc}", exc_info=True)
                    self._store.update_item_status(
                        item["item_id"], "failed",
                        error_summary=str(exc)[:200],
                    )
                    self._store.record_event(
                        batch_id, "item_failed",
                        novel_id=item["novel_id"],
                        severity="error",
                        message=f"小说 {item['novel_id']} 生成失败: {str(exc)[:100]}",
                    )
                else:
                    pass

            final_batch = self._store.get_batch(batch_id)
            if final_batch and final_batch["status"] in BATCH_TERMINAL_STATUSES:
                return

            all_items = self._store.list_items(batch_id)
            failed_count = sum(1 for it in all_items if it["status"] == "failed")
            if failed_count > 0:
                completion_status = "completed_with_issues"
            else:
                completion_status = "completed"
            self._store.update_batch_status(
                batch_id, completion_status,
                error_summary=f"{failed_count} 部小说生成失败" if failed_count else "",
            )
            self._store.record_event(
                batch_id,
                "batch_completed",
                severity="warning" if failed_count else "info",
                message=f"批次完成。成功: {len(all_items) - failed_count}, 失败: {failed_count}",
            )
        except asyncio.CancelledError:
            self._store.update_batch_status(batch_id, "cancelled")
            self._store.record_event(
                batch_id, "batch_cancelled",
                severity="warning", message="批次已取消。"
            )
        except Exception as exc:
            logger.error(f"批次 {batch_id} 执行失败: {exc}", exc_info=True)
            self._store.update_batch_status(batch_id, "failed", error_summary=str(exc)[:200])
            self._store.record_event(
                batch_id, "batch_failed",
                severity="error", message=f"批次执行异常: {str(exc)[:100]}",
            )
        finally:
            self._active_batches.pop(batch_id, None)
            self._batch_pause_events.pop(batch_id, None)

    async def _execute_item(self, batch_id: str, item: dict[str, Any]) -> None:
        config_dict = item.get("config", {})
        total_chapters = int(config_dict.get("total_chapters", 10) or 10)
        chapter_length = int(config_dict.get("chapter_length", 3000) or 3000)
        task_id = str(item.get("task_id") or "")
        existing_task_status = await self._tm.get_task_status(task_id) if task_id else None

        if existing_task_status:
            self._store.update_item_status(
                item["item_id"], "running", task_id=task_id
            )
            self._store.record_event(
                batch_id, "item_task_resumed",
                novel_id=item["novel_id"], task_id=task_id,
                message=f"继续监控生成任务: {task_id}",
            )
        else:
            generation_config = GenerationConfig(
                novel_id=item["novel_id"],
                total_chapters=total_chapters,
                chapter_length=chapter_length,
                checkpoint_interval=config_dict.get("checkpoint_interval", 1),
                max_concurrent=1,
                sequential_generation=True,
                chapter_timeout_seconds=config_dict.get("chapter_timeout_seconds", 600),
            )

            task_id = await self._tm.start_full_novel_generation(
                generation_config,
            )

            self._store.update_item_status(
                item["item_id"], "running", task_id=task_id
            )
            self._store.record_event(
                batch_id, "item_task_created",
                novel_id=item["novel_id"], task_id=task_id,
                message=f"创建生成任务: {task_id}",
            )

        while True:
            event = self._batch_pause_events.get(batch_id)
            if event:
                await event.wait()
            task_status = await self._tm.get_task_status(task_id)
            if not task_status:
                await asyncio.sleep(1)
                continue
            status = task_status.get("status", "")
            completed = task_status.get("completed_chapter_numbers", [])
            failed = task_status.get("failed_chapter_numbers", [])

            self._store.update_item_status(
                item["item_id"],
                "running",
                completed_chapters=completed,
                failed_chapters=failed,
            )

            if task_status.get("is_done") or status in {"completed", "completed_with_issues", "failed", "cancelled"}:
                break
            await asyncio.sleep(2)

        final_status = await self._tm.get_task_status(task_id)
        if not final_status:
            raise RuntimeError("无法获取最终任务状态")

        terminal = final_status.get("status", "failed")
        all_completed = final_status.get("completed_chapter_numbers", [])
        all_failed = final_status.get("failed_chapter_numbers", [])

        if terminal in ("completed", "completed_with_issues"):
            item_status = "completed_with_issues" if all_failed else "completed"
        elif terminal == "cancelled":
            item_status = "cancelled"
        else:
            item_status = "failed"

        publish_score = None
        export_status_str = ""
        if item_status in ("completed", "completed_with_issues"):
            try:
                from web.api.services.publish_readiness import evaluate_novel_publish_readiness
                readiness = evaluate_novel_publish_readiness(item["novel_id"])
                publish_score = readiness.get("score")
                if readiness.get("passed"):
                    export_status_str = "ready"
                else:
                    summary = readiness.get("summary", {})
                    if summary.get("blockers", 0) > 0:
                        export_status_str = "blocked"
                    else:
                        export_status_str = "warnings"
            except Exception as exc:
                logger.warning(f"读取发布就绪分数失败: {exc}")
                export_status_str = "unknown"

        self._store.update_item_status(
            item["item_id"],
            item_status,
            completed_chapters=all_completed,
            failed_chapters=all_failed,
            publish_readiness_score=publish_score,
            export_status=export_status_str,
            error_summary=", ".join(f"第{ch}章失败" for ch in all_failed) if all_failed else "",
        )
        self._store.record_event(
            batch_id, "item_completed",
            novel_id=item["novel_id"], task_id=task_id,
            severity="warning" if item_status == "completed_with_issues" else "info",
            message=f"小说 {item['novel_id']} 完成 (状态: {item_status})",
            payload={
                "completed_chapters": len(all_completed),
                "failed_chapters": len(all_failed),
            },
        )


batch_executor: GenerationBatchExecutor | None = None


def get_batch_executor() -> GenerationBatchExecutor:
    global batch_executor
    if batch_executor is None:
        from web.api.services.task_manager import task_manager
        batch_executor = GenerationBatchExecutor(task_manager)
    return batch_executor
