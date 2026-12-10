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


class BatchIntegrityFuseTripped(RuntimeError):
    """批量生成因稿件完整性 blocker 触发熔断。"""

    def __init__(self, reason: str, payload: dict[str, Any]):
        self.payload = payload
        super().__init__(reason)


class BatchRetryBlocked(RuntimeError):
    """失败项重试被本地预检或稿件完整性 blocker 阻断。"""

    def __init__(self, reason: str, payload: dict[str, Any]):
        self.payload = payload
        super().__init__(reason)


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
        failed_items = [it for it in items if it["status"] == "failed"]
        if not failed_items:
            return batch

        retry_guard = self._build_retry_guard_payload(batch_id, failed_items)
        if retry_guard.get("blocked"):
            reason = str(retry_guard.get("reason") or "重试前预检阻断，禁止重试失败项。")
            self._store.record_event(
                batch_id,
                "batch_retry_blocked",
                severity="error",
                message=reason,
                payload=retry_guard,
            )
            raise BatchRetryBlocked(reason, retry_guard)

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
            message=f"重试 {len(failed_items)} 个失败 item",
            payload=retry_guard,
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
                except BatchIntegrityFuseTripped as exc:
                    reason = str(exc)[:200]
                    cancelled_pending_items = self._cancel_pending_items(batch_id, reason)
                    event_payload = {
                        **exc.payload,
                        "cancelled_pending_items": cancelled_pending_items,
                    }
                    event_message = reason
                    if cancelled_pending_items > 0:
                        event_message = f"{reason} 已取消剩余 {cancelled_pending_items} 个待生成条目。"
                    self._store.update_batch_status(
                        batch_id,
                        "completed_with_issues",
                        error_summary=reason,
                    )
                    self._store.record_event(
                        batch_id,
                        "batch_integrity_fuse_tripped",
                        novel_id=item["novel_id"],
                        severity="error",
                        message=event_message,
                        payload=event_payload,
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
        runtime_integrity_check_interval = self._runtime_integrity_check_interval(
            config_dict.get("runtime_integrity_check_interval", 1)
        )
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

        last_fuse_check_completed_count = 0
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
            completed_count = len(completed)
            terminal_reached = bool(task_status.get("is_done")) or status in {
                "completed",
                "completed_with_issues",
                "failed",
                "cancelled",
            }

            self._store.update_item_status(
                item["item_id"],
                "running",
                completed_chapters=completed,
                failed_chapters=failed,
            )

            should_check_integrity_fuse = (
                completed_count > 0
                and completed_count != last_fuse_check_completed_count
                and (
                    completed_count - last_fuse_check_completed_count >= runtime_integrity_check_interval
                    or terminal_reached
                )
            )
            if should_check_integrity_fuse:
                last_fuse_check_completed_count = completed_count
                fuse_payload = self._integrity_fuse_payload(item["novel_id"])
                if fuse_payload:
                    fuse_payload = {
                        **fuse_payload,
                        "trigger_chapter_number": max(completed) if completed else None,
                        "completed_chapter_count": completed_count,
                        "runtime_integrity_check_interval": runtime_integrity_check_interval,
                    }
                    reason = fuse_payload["reason"]
                    await self._cancel_underlying_task(task_id)
                    self._store.update_item_status(
                        item["item_id"],
                        "failed",
                        completed_chapters=completed,
                        failed_chapters=failed,
                        export_status="blocked",
                        error_summary=reason,
                    )
                    self._store.record_event(
                        batch_id,
                        "item_integrity_fuse_tripped",
                        novel_id=item["novel_id"],
                        task_id=task_id,
                        severity="error",
                        message=reason,
                        payload=fuse_payload,
                    )
                    raise BatchIntegrityFuseTripped(reason, fuse_payload)

            if terminal_reached:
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

    @staticmethod
    def _runtime_integrity_check_interval(value: Any) -> int:
        try:
            interval = int(value)
        except (TypeError, ValueError):
            interval = 1
        return min(50, max(1, interval))

    def _build_retry_guard_payload(
        self,
        batch_id: str,
        failed_items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        retry_policy = {
            "auto_retry": False,
            "manual_retry": True,
            "preflight_required": True,
            "integrity_fuse_required": True,
        }
        payload: dict[str, Any] = {
            "batch_id": batch_id,
            "failed_item_count": len(failed_items),
            "retry_policy": retry_policy,
            "blocked": False,
            "llm_calls": False,
            "content_included": False,
        }
        try:
            from web.api.routes.generator import _build_batch_preflight

            preflight = _build_batch_preflight()
        except Exception as exc:
            payload.update(
                {
                    "blocked": True,
                    "reason": "重试前本地预检执行失败，禁止重试失败项。",
                    "preflight": {
                        "passed": False,
                        "status": "error",
                        "error_type": type(exc).__name__,
                        "llm_calls": False,
                        "content_included": False,
                    },
                }
            )
            return payload

        payload["preflight"] = self._compact_preflight_payload(preflight)
        if not isinstance(preflight, dict) or not preflight.get("passed", False):
            payload.update(
                {
                    "blocked": True,
                    "reason": "批次本地预检未通过，禁止重试失败项。",
                }
            )
            return payload

        blocked_novels = []
        for item in failed_items:
            novel_id = str(item.get("novel_id") or "")
            if not novel_id:
                continue
            fuse_payload = self._integrity_fuse_payload(novel_id)
            if not fuse_payload:
                continue
            blocked_novels.append(
                {
                    "novel_id": novel_id,
                    "blocker_count": int(fuse_payload.get("blocker_count") or 0),
                    "score": fuse_payload.get("score"),
                    "issues": self._safe_issue_summaries(fuse_payload.get("issues") or []),
                    "repair_plan_target": (
                        f"/api/novels/{novel_id}/longform-repair-plan?long_serial_mode=true"
                    ),
                }
            )

        if blocked_novels:
            payload.update(
                {
                    "blocked": True,
                    "reason": f"重试前完整性预检阻断：{len(blocked_novels)} 部失败作品仍有结构性 blocker。",
                    "blocked_novels": blocked_novels[:10],
                }
            )
        return payload

    @staticmethod
    def _compact_preflight_payload(preflight: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(preflight, dict):
            return {
                "passed": False,
                "status": "invalid",
                "llm_calls": False,
                "content_included": False,
            }
        long_chain = preflight.get("long_chain_regression")
        compact = {
            "passed": bool(preflight.get("passed", False)),
            "llm_calls": bool(preflight.get("llm_calls", False)),
            "content_included": bool(preflight.get("content_included", False)),
            "secret_values_exposed": bool(preflight.get("secret_values_exposed", False)),
        }
        if isinstance(long_chain, dict):
            failed_cases = long_chain.get("failed_cases") or []
            if not isinstance(failed_cases, list):
                failed_cases = []
            compact["long_chain_regression"] = {
                "status": long_chain.get("status") or "",
                "passed": bool(long_chain.get("passed", False)),
                "summary": dict(long_chain.get("summary") or {}),
                "failed_cases": [
                    {
                        "case_id": case.get("case_id") or "",
                        "observed_codes": list(case.get("observed_codes") or []),
                        "missing_required_codes": list(case.get("missing_required_codes") or []),
                    }
                    for case in failed_cases[:10]
                    if isinstance(case, dict)
                ],
            }
        return compact

    @staticmethod
    def _safe_issue_summaries(issues: Any) -> list[dict[str, Any]]:
        if not isinstance(issues, list):
            return []
        return [
            {
                "code": str(issue.get("code") or ""),
                "severity": str(issue.get("severity") or ""),
                "chapter_number": issue.get("chapter_number"),
            }
            for issue in issues[:5]
            if isinstance(issue, dict)
        ]

    async def _cancel_underlying_task(self, task_id: str) -> None:
        cancel = getattr(self._tm, "cancel_task", None)
        if not callable(cancel):
            return
        try:
            result = cancel(task_id)
            if asyncio.iscoroutine(result):
                await result
        except Exception as exc:
            logger.warning("完整性熔断取消底层任务失败: %s", exc)

    def _cancel_pending_items(self, batch_id: str, reason: str) -> int:
        cancelled_count = 0
        for item in self._store.list_items(batch_id):
            if item["status"] in ITEM_TERMINAL_STATUSES:
                continue
            self._store.update_item_status(
                item["item_id"],
                "cancelled",
                completed_chapters=item.get("completed_chapters") or [],
                failed_chapters=item.get("failed_chapters") or [],
                error_summary=reason,
            )
            cancelled_count += 1
        return cancelled_count

    @staticmethod
    def _integrity_fuse_payload(novel_id: str) -> dict[str, Any] | None:
        try:
            from web.api.services.publish_readiness import (
                ReadinessOptions,
                evaluate_novel_publish_readiness,
            )

            readiness = evaluate_novel_publish_readiness(
                novel_id,
                ReadinessOptions(
                    min_progress_pct=0.0,
                    min_overall_health=0.0,
                    require_self_checks=False,
                ),
            )
        except Exception as exc:
            logger.warning("读取稿件完整性熔断状态失败: %s", exc)
            return None

        issues = [
            {
                "code": issue.get("code", ""),
                "severity": issue.get("severity", ""),
                "message": issue.get("message", ""),
                "suggestion": issue.get("suggestion", ""),
                "chapter_number": issue.get("chapter_number"),
                "evidence": issue.get("evidence", ""),
            }
            for issue in readiness.get("issues", [])
            if issue.get("severity") == "blocker"
            and str(issue.get("code") or "").startswith(("manuscript.", "chapter_contract."))
        ]
        if not issues:
            return None
        return {
            "reason": f"稿件结构熔断：发现 {len(issues)} 个结构性 blocker，已停止当前批次。",
            "score": readiness.get("score"),
            "blocker_count": len(issues),
            "issues": issues[:5],
            "repair_plan_target": (
                f"/api/novels/{novel_id}/longform-repair-plan?long_serial_mode=true"
            ),
            "llm_calls": False,
            "content_included": False,
        }


batch_executor: GenerationBatchExecutor | None = None


def get_batch_executor() -> GenerationBatchExecutor:
    global batch_executor
    if batch_executor is None:
        from web.api.services.task_manager import task_manager
        batch_executor = GenerationBatchExecutor(task_manager)
    return batch_executor
