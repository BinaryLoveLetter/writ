"""In-process worker for longform run observation.

只做安全巡检：同步批次状态、标记需恢复、标记待确认下一批或已完成。
不创建生成批次，不启动 LLM。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


class LongformRunWorker:
    """Periodically sweep persisted longform runs."""

    def __init__(self, *, default_interval_seconds: int = 60, default_limit: int = 20) -> None:
        self._task: asyncio.Task | None = None
        self._default_interval_seconds = max(10, int(default_interval_seconds or 60))
        self._default_limit = max(1, min(int(default_limit or 20), 100))

    def start(self, *, interval_seconds: int | None = None, limit: int | None = None) -> bool:
        """Start periodic sweeping if not already running."""

        existing = self._task
        if existing and not existing.done():
            return False
        safe_interval = max(10, int(interval_seconds or self._default_interval_seconds))
        safe_limit = max(1, min(int(limit or self._default_limit), 100))
        self._task = asyncio.create_task(self._run_loop(safe_interval, safe_limit))
        return True

    async def sweep_once(self, *, limit: int | None = None) -> dict[str, Any]:
        """Run one safe sweep. Intended for startup recovery, tests and manual ops."""

        from web.api.services.longform_run_orchestrator import sweep_longform_runs

        return sweep_longform_runs(limit=limit or self._default_limit)

    def is_running(self) -> bool:
        return bool(self._task and not self._task.done())

    async def shutdown(self) -> None:
        task = self._task
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        self._task = None

    async def _run_loop(self, interval_seconds: int, limit: int) -> None:
        while True:
            try:
                result = await self.sweep_once(limit=limit)
                if result.get("changed_count"):
                    logger.info("长跑巡检更新 %s 个 run", result.get("changed_count"))
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("长跑巡检失败: %s", exc, exc_info=True)
            await asyncio.sleep(interval_seconds)


longform_run_worker = LongformRunWorker()
