"""
章节生成生命周期追踪器 — metadata-only

追踪每章生成的完整生命周期，不记录正文、prompt、API payload、API Key。
六个阶段：prepare_context → generate → rule_audit → quality_check → postprocess → save
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Optional


PHASES = ("prepare_context", "generate", "rule_audit", "quality_check", "postprocess", "save")


@dataclass
class PhaseEvent:
    phase: str
    status: str  # started | completed | failed
    timestamp: str = ""
    duration_ms: int = 0

    # 仅 quality_check 阶段填充
    overall_score: float | None = None
    ai_score: float | None = None
    coherence_score: float | None = None
    consistency_score: float | None = None

    # 仅失败阶段填充
    error_summary: str = ""


@dataclass
class ChapterLifecycle:
    chapter_number: int
    novel_id: str
    timeline: list[dict] = field(default_factory=list)
    retry_count: int = 0
    retry_reason: str = ""
    started_at: str = ""
    completed_at: str = ""
    success: bool = False
    total_duration_ms: int = 0

    def to_dict(self) -> dict:
        return {
            "chapter_number": self.chapter_number,
            "novel_id": self.novel_id,
            "timeline": self.timeline,
            "retry_count": self.retry_count,
            "retry_reason": self.retry_reason,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "success": self.success,
            "total_duration_ms": self.total_duration_ms,
        }


class ChapterLifecycleTracker:
    """单章生命周期追踪器 — 只记录 metadata"""

    def __init__(self, novel_id: str, chapter_number: int):
        self._novel_id = novel_id
        self._chapter_number = chapter_number
        self._lifecycle = ChapterLifecycle(
            chapter_number=chapter_number,
            novel_id=novel_id,
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        self._phase_starts: dict[str, int] = {}
        self._chapter_start_ns = time.perf_counter_ns()

    # ── 记录操作 ──

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _record(self, event: PhaseEvent):
        self._lifecycle.timeline.append(asdict(event))

    @staticmethod
    def _elapsed_ms(started_at_ns: int | None) -> int:
        if started_at_ns is None:
            return 0
        elapsed_ns = max(0, time.perf_counter_ns() - started_at_ns)
        return elapsed_ns // 1_000_000

    def phase_start(self, phase: str):
        self._phase_starts[phase] = time.perf_counter_ns()
        self._record(PhaseEvent(phase=phase, status="started", timestamp=self._now()))

    def phase_complete(self, phase: str, **kwargs):
        duration = self._elapsed_ms(self._phase_starts.pop(phase, None))
        event = PhaseEvent(phase=phase, status="completed", timestamp=self._now(), duration_ms=duration, **kwargs)
        self._record(event)

    def phase_fail(self, phase: str, error: str):
        duration = self._elapsed_ms(self._phase_starts.pop(phase, None))
        self._record(PhaseEvent(
            phase=phase, status="failed", timestamp=self._now(),
            duration_ms=duration,
            error_summary=self._sanitize_error(error),
        ))

    def set_retry(self, count: int, reason: str):
        self._lifecycle.retry_count = count
        self._lifecycle.retry_reason = self._sanitize_error(reason)

    def finalize(self, success: bool, error: str = ""):
        self._lifecycle.success = success
        self._lifecycle.completed_at = self._now()
        self._lifecycle.total_duration_ms = self._elapsed_ms(self._chapter_start_ns)
        if not success and error:
            self._record(PhaseEvent(
                phase="abort",
                status="failed",
                timestamp=self._now(),
                error_summary=self._sanitize_error(error),
            ))

    # ── 读取 ──

    def snapshot(self) -> dict:
        return self._lifecycle.to_dict()

    # ── 安全脱敏 ──

    @staticmethod
    def _sanitize_error(error: str) -> str:
        if not error:
            return ""
        if len(error) > 300:
            error = error[:297] + "..."
        import re
        error = re.sub(r'sk-[a-zA-Z0-9_-]{5,}', '[API_KEY_REDACTED]', error)
        error = re.sub(r'[A-Za-z]:\\[^\s,;]+', '[LOCAL_PATH_REDACTED]', error)
        error = re.sub(r'/\S+/([^/\s,;]+/\S+)', r'[PATH]/\1', error)
        return error
