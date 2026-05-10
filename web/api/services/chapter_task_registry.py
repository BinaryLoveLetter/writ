"""In-memory task registry for chapter generation."""

from __future__ import annotations

from datetime import datetime
from typing import Any


class ChapterTaskRegistry:
    def __init__(self) -> None:
        self._active_tasks: dict[str, dict[str, Any]] = {}

    @staticmethod
    def make_task_id(novel_id: str, chapter_number: int) -> str:
        return f"{novel_id}_ch{chapter_number}"

    def register(self, task_id: str, chapter_number: int, novel_id: str) -> None:
        self._active_tasks[task_id] = {
            "chapter_number": chapter_number,
            "novel_id": novel_id,
            "status": "init",
            "started_at": datetime.now().isoformat(),
            "phase": "created",
        }

    def update_phase(self, task_id: str, phase: str) -> None:
        if task_id in self._active_tasks:
            self._active_tasks[task_id]["phase"] = phase
            self._active_tasks[task_id]["status"] = "running"

    def cleanup(self, task_id: str) -> None:
        self._active_tasks.pop(task_id, None)

    def snapshot(self) -> dict[str, dict[str, Any]]:
        return dict(self._active_tasks)
