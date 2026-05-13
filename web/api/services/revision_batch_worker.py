"""In-process worker for persisted low-score revision batches.

The worker keeps orchestration concerns out of routes while the batch state
itself remains persisted in SQLite by chapter_self_check_plan.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from uuid import uuid4

from web.database import fetch_all

logger = logging.getLogger(__name__)

REVISION_BATCH_WORKER_TERMINAL_STATUSES = {"completed", "completed_with_issues", "failed", "cancelled"}


class RevisionBatchWorker:
    """Schedule and recover persisted low-score revision batches."""

    def __init__(self, *, lease_heartbeat_interval: int = 30) -> None:
        self._tasks: dict[str, asyncio.Task] = {}
        self._lease_owners: dict[str, str] = {}
        self._lease_heartbeat_interval = max(5, int(lease_heartbeat_interval or 30))

    def schedule(self, batch_id: str) -> bool:
        """Schedule one batch if it is not already running in this process."""

        existing = self._tasks.get(batch_id)
        if existing and not existing.done():
            return False

        from web.api.services import chapter_self_check_plan

        try:
            status = chapter_self_check_plan.get_low_score_revision_batch(batch_id)
        except LookupError:
            return False
        if status.get("status") in REVISION_BATCH_WORKER_TERMINAL_STATUSES:
            return False
        lease_owner = f"worker-{uuid4().hex}"
        if not chapter_self_check_plan.acquire_revision_batch_lease(
            batch_id,
            lease_owner=lease_owner,
        ):
            return False

        task = asyncio.create_task(self._run(batch_id))
        self._tasks[batch_id] = task
        self._lease_owners[batch_id] = lease_owner
        task.add_done_callback(lambda completed, scheduled_id=batch_id: self._forget(scheduled_id, completed))
        return True

    async def recover_pending_batches(self, *, limit: int = 20) -> list[str]:
        """Schedule pending batches and reset stale running batches before scheduling."""

        safe_limit = max(1, min(int(limit or 20), 100))
        rows = fetch_all(
            """SELECT id
               FROM chapter_revision_batches
               WHERE status IN ('pending', 'running', 'cancel_requested')
               ORDER BY updated_at ASC, created_at ASC
               LIMIT ?""",
            (safe_limit,),
        )
        scheduled: list[str] = []
        from web.api.services import chapter_self_check_plan

        for row in rows:
            batch_id = row.get("id") or ""
            if not batch_id:
                continue
            try:
                status = chapter_self_check_plan.get_low_score_revision_batch(batch_id)
                if status.get("status") == "running":
                    if not status.get("recoverable"):
                        continue
                    chapter_self_check_plan.resume_interrupted_low_score_revision_batch(
                        batch_id,
                        confirm_resume=True,
                    )
                if self.schedule(batch_id):
                    scheduled.append(batch_id)
            except (LookupError, ValueError):
                logger.warning("Skipping unrecoverable revision batch during worker recovery: %s", batch_id)
        return scheduled

    async def wait_for_idle(self) -> None:
        """Wait for currently scheduled tasks. Intended for tests and controlled shutdown."""

        tasks = [task for task in self._tasks.values() if not task.done()]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def shutdown(self) -> None:
        """Cancel in-process work; SQLite state remains recoverable on next startup."""

        tasks = [task for task in self._tasks.values() if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._release_leases()
        self._tasks.clear()
        self._lease_owners.clear()

    def running_batch_ids(self) -> list[str]:
        return [batch_id for batch_id, task in self._tasks.items() if not task.done()]

    async def _run(self, batch_id: str) -> dict[str, Any] | None:
        from web.api.services import chapter_self_check_plan

        lease_owner = self._lease_owners.get(batch_id)
        heartbeat = asyncio.create_task(self._heartbeat_lease(batch_id, lease_owner)) if lease_owner else None
        try:
            return await chapter_self_check_plan.run_prepared_low_score_revision_batch(
                batch_id,
                lease_owner=lease_owner,
            )
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.exception("Revision batch worker failed: %s: %s", batch_id, e)
            return None
        finally:
            if heartbeat:
                heartbeat.cancel()
                await asyncio.gather(heartbeat, return_exceptions=True)

    async def _heartbeat_lease(self, batch_id: str, lease_owner: str) -> None:
        from web.api.services import chapter_self_check_plan

        while True:
            await asyncio.sleep(self._lease_heartbeat_interval)
            refreshed = chapter_self_check_plan.refresh_revision_batch_lease(
                batch_id,
                lease_owner=lease_owner,
            )
            if not refreshed:
                return

    def _forget(self, batch_id: str, task: asyncio.Task) -> None:
        if self._tasks.get(batch_id) is task:
            self._tasks.pop(batch_id, None)
            lease_owner = self._lease_owners.pop(batch_id, None)
            if lease_owner:
                self._release_lease(batch_id, lease_owner)

    def _release_leases(self) -> None:
        for batch_id, lease_owner in list(self._lease_owners.items()):
            self._release_lease(batch_id, lease_owner)

    def _release_lease(self, batch_id: str, lease_owner: str) -> None:
        from web.api.services import chapter_self_check_plan

        try:
            chapter_self_check_plan.release_revision_batch_lease(
                batch_id,
                lease_owner=lease_owner,
            )
        except Exception as e:
            logger.warning("Failed to release revision batch lease: %s: %s", batch_id, e)


revision_batch_worker = RevisionBatchWorker()
