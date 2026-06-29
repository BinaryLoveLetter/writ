"""Run a small live MiniMax end-to-end generation exercise.

This script intentionally calls the configured LLM provider. It creates a tiny
test novel, starts generation, cancels after the first chapter to verify a
checkpoint is written, resumes from that checkpoint, exports JSON, and runs the
offline publish-readiness gate with relaxed progress thresholds.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import init_config  # noqa: E402


FAST_TIMEOUT = 20
SLOW_TIMEOUT = 900
SECRET_PATTERNS = [
    re.compile(r"s" r"k-[A-Za-z0-9_\-]{12,}"),
    re.compile("Bearer" + r"\s+[A-Za-z0-9_\-\.]{12,}", re.IGNORECASE),
]


ALLOWED_EXPORT_FORMATS = {"json", "txt", "markdown"}
DRILL_PROFILES = {
    "small": {"chapters": 2, "chapter_length": 1000, "breakpoint_count": 1},
    "medium": {"chapters": 8, "chapter_length": 1200, "breakpoint_count": 2},
    "long": {"chapters": 30, "chapter_length": 2000, "breakpoint_count": 3},
}


def parse_int_csv(value: str | None) -> list[int]:
    if not value:
        return []
    numbers: list[int] = []
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        numbers.append(int(item))
    return numbers


def parse_export_formats(value: str | None) -> list[str]:
    formats = [item.strip() for item in (value or "json").split(",") if item.strip()]
    invalid = [item for item in formats if item not in ALLOWED_EXPORT_FORMATS]
    if invalid:
        raise ValueError(f"Unsupported export format(s): {', '.join(invalid)}")
    return formats or ["json"]


def resolve_breakpoints(chapters: int, breakpoint_count: int, explicit: list[int] | None = None) -> list[int]:
    if chapters < 1:
        raise ValueError("--chapters must be at least 1")
    candidates = explicit if explicit else list(range(1, breakpoint_count + 1))
    resolved: list[int] = []
    seen: set[int] = set()
    for chapter in candidates:
        if chapter < 1 or chapter >= chapters or chapter in seen:
            continue
        seen.add(chapter)
        resolved.append(chapter)
    return resolved


def estimate_token_budget(chapters: int, chapter_length: int) -> dict[str, int]:
    estimated_words = chapters * chapter_length
    prompt_tokens = int(estimated_words * 1.4)
    completion_tokens = int(estimated_words * 1.2)
    return {
        "estimated_words": estimated_words,
        "estimated_prompt_tokens": prompt_tokens,
        "estimated_completion_tokens": completion_tokens,
        "estimated_total_tokens": prompt_tokens + completion_tokens,
        "estimated_writing_calls": chapters,
        "estimated_monitoring_calls": chapters * 2,
    }


def validate_cost_guards(
    *,
    chapters: int,
    estimated_tokens: int,
    max_chapters: int,
    max_estimated_tokens: int,
    allow_large: bool,
) -> None:
    if allow_large:
        return
    if chapters > max_chapters:
        raise ValueError(
            f"Requested chapters ({chapters}) exceed --max-chapters ({max_chapters}). "
            "Pass --allow-large only after confirming cost and quota."
        )
    if estimated_tokens > max_estimated_tokens:
        raise ValueError(
            f"Estimated tokens ({estimated_tokens}) exceed --max-estimated-tokens "
            f"({max_estimated_tokens}). Pass --allow-large only after confirming cost and quota."
        )


class LiveE2E:
    def __init__(
        self,
        root_url: str,
        chapters: int,
        chapter_length: int,
        *,
        keep_data: bool = False,
        breakpoint_count: int = 1,
        breakpoint_chapters: list[int] | None = None,
        export_formats: list[str] | None = None,
        report_output: str | None = None,
        dry_run: bool = False,
        profile: str = "custom",
        max_failures: int = 1,
        chapter_timeout_seconds: int = 600,
        long_serial_mode: bool = False,
        skip_health_check: bool = False,
    ):
        self.root_url = root_url.rstrip("/")
        self.api_url = f"{self.root_url}/api"
        self.chapters = chapters
        self.chapter_length = chapter_length
        self.keep_data = keep_data
        self.breakpoint_chapters = resolve_breakpoints(chapters, breakpoint_count, breakpoint_chapters)
        self.export_formats = export_formats or ["json"]
        self.report_output = Path(report_output) if report_output else None
        self.dry_run = dry_run
        self.profile = profile
        self.max_failures = max_failures
        self.chapter_timeout_seconds = chapter_timeout_seconds
        self.long_serial_mode = long_serial_mode
        self.skip_health_check = skip_health_check
        self.session = requests.Session()
        self.session.trust_env = False
        self.novel_id = ""
        self.task_id = ""
        self.resume_count = 0
        self.last_status: dict[str, Any] = {}
        self.status_poll_count = 0
        self.generation_started_monotonic = 0.0
        self.chapter_observations: dict[int, dict[str, Any]] = {}

    def _reset_session(self) -> None:
        self.session.close()
        self.session = requests.Session()
        self.session.trust_env = False

    def call(
        self,
        method: str,
        path: str,
        *,
        data: dict[str, Any] | None = None,
        timeout: int = FAST_TIMEOUT,
        api: bool = True,
        expect_success: bool = True,
    ) -> dict[str, Any]:
        base = self.api_url if api else self.root_url
        url = f"{base}{path}"
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self.session.request(method, url, json=data, timeout=timeout)
                break
            except requests.RequestException as exc:
                last_error = exc
                self._reset_session()
                if attempt == 2:
                    raise
                time.sleep(1)
        else:
            raise RuntimeError(f"{method} {path} failed: {last_error}")
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text[:300]}
        if response.status_code >= 400 or (expect_success and body.get("success") is False):
            raise RuntimeError(f"{method} {path} failed [{response.status_code}]: {body}")
        return body

    def run(self) -> dict[str, Any]:
        if self.dry_run:
            result = self._dry_run_result()
            self._write_report(result)
            return result

        try:
            self._check_provider()
            if not self.skip_health_check:
                self.call("GET", "/health", api=False)
            self.call("GET", "", api=True)
            self._create_novel()
            self._create_characters()
            self._save_outlines()
            self._start_generation()
            for chapter_number in self.breakpoint_chapters:
                self._cancel_after_chapter(chapter_number)
                self._resume_generation()
            self._wait_for_status({"completed"})
            self._require_clean_completion_checkpoint_removed()
            exports = self._export_formats()
            readiness = self._run_publish_readiness()
            semantic_health = self._semantic_dependency_health()
            result = self._result_payload(
                completed=True,
                exports=exports,
                readiness=readiness,
                semantic_health=semantic_health,
            )
        except Exception as exc:
            result = self._failure_result(exc)
            self._write_report(result)
            raise
        self._write_report(result)
        return result

    def cleanup(self) -> None:
        if self.keep_data or not self.novel_id:
            return
        try:
            self.call("DELETE", f"/novels/{self.novel_id}", expect_success=False)
        except Exception as exc:
            print(f"Cleanup warning: {exc}", file=sys.stderr)

    def _check_provider(self) -> None:
        cfg = init_config()
        if not cfg.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured.")
        print(f"Provider: {cfg.llm_provider}, model: {cfg.llm_model}")

    def _create_novel(self) -> None:
        title = f"Live MiniMax E2E {uuid.uuid4().hex[:6]}"
        body = self.call(
            "POST",
            "/novels/",
            data={
                "title": title,
                "author": "LiveCheck",
                "genre": "玄幻",
                "description": "少年林澈在旧碑前听见裂响，发现守山人隐瞒多年的灵脉真相。",
                "target_chapters": self.chapters,
                "chapter_length": self.chapter_length,
                "writing_style": "热血爽文",
                "world_setting": "青岚山界，修士以灵脉淬体，宗门以试炼选拔弟子。",
                "plot_structure": "三幕式",
                "thrill_density": "密集爽文",
                "quality_threshold": "宽松模式",
            },
        )
        self.novel_id = body["data"]["novel_id"]
        print(f"Novel: {self.novel_id}")

    def _create_characters(self) -> None:
        for character in [
            {"name": "林澈", "role": "protagonist", "personality": "沉稳但敢赌", "speech_habits": "先看清代价"},
            {"name": "顾青禾", "role": "supporting", "personality": "冷静敏锐", "speech_habits": "别急"},
            {"name": "赵砚", "role": "antagonist", "personality": "自负多疑", "speech_habits": "凭你也配"},
        ]:
            self.call("POST", "/characters/", data={**character, "novel_id": self.novel_id})
        print("Characters created")

    def _save_outlines(self) -> None:
        for number in range(1, self.chapters + 1):
            title, outline = self._outline_for_chapter(number)
            self.call(
                "PUT",
                f"/chapters/outlines/{self.novel_id}/{number}",
                data={"title": title, "outline": outline},
            )
        print(f"Outlines saved: {self.chapters}")

    def _outline_for_chapter(self, number: int) -> tuple[str, str]:
        outlines = [
            ("旧碑裂响", "林澈被赵砚逼到旧碑前，意外唤醒灵脉印记，并发现山门试炼被人动过手脚。章尾：碑中传出第二个人的声音。"),
            ("山门夜试", "林澈与顾青禾联手追查试炼阵眼，赵砚暗中封路，林澈用新得印记反制。章尾：阵眼下露出失踪弟子的血字。"),
            ("血字回声", "血字指向守山长老，林澈被迫在公开试炼中自证清白，真正的幕后人露出线索。章尾：长老叫出林澈父亲的名字。"),
            ("封山令下", "守山长老下令封锁山门，林澈必须在天亮前带顾青禾穿过禁林，寻找当年失踪弟子的遗物。章尾：赵砚主动替他们挡下一剑。"),
            ("禁林火线", "禁林灵火暴走，赵砚暴露自己也被幕后人胁迫，三人临时结盟夺回遗物，却发现遗物中藏着宗门密令。章尾：密令上的印记与林澈灵脉相同。"),
            ("密令入局", "林澈带着密令回到试炼台，被迫接受公开问心阵审判；顾青禾用证据撕开长老谎言。章尾：问心阵反噬，显出真正操盘者的影子。"),
            ("问心反噬", "真正操盘者借阵现身，逼林澈交出灵脉印记；林澈以旧碑残音反制，换来短暂主动权。章尾：旧碑要求林澈进入碑中完成第二试。"),
            ("碑中第二试", "林澈在碑中看见父亲当年失败的试炼，必须舍弃捷径救下幻境中的同门，才能获得旧碑承认。章尾：碑外的顾青禾被人带走。"),
            ("青禾失踪", "林澈出碑后发现顾青禾失踪，赵砚留下追踪线索；两人闯入山腹暗牢，发现失踪弟子仍有人存活。章尾：暗牢深处传来顾青禾的警告。"),
            ("山腹破阵", "林澈救出顾青禾和幸存弟子，众人合力破开山腹阵眼，把幕后操盘者逼到山门大殿。章尾：操盘者承认林澈父亲并未死去。"),
        ]
        if number <= len(outlines):
            return outlines[number - 1]

        title = f"灵脉追证 {number}"
        outline = (
            f"林澈在第 {number} 轮追证中整理旧碑、密令和幸存弟子的证词，"
            "推动主线从山门阴谋转向父亲旧案；本章必须包含新的对抗、一次代价交换、"
            f"以及指向第 {number + 1} 章的悬念。章尾：新的证据反而让林澈成为众矢之的。"
        )
        return title, outline

    def _start_generation(self) -> None:
        body = self.call(
            "POST",
            "/generator/start",
            data={
                "novel_id": self.novel_id,
                "total_chapters": self.chapters,
                "chapter_length": self.chapter_length,
                "creativity": 0.45,
                "max_concurrent": 1,
                "enable_quality_check": False,
                "auto_retry": False,
                "max_retries": 0,
                "long_serial_mode": self.long_serial_mode,
                "api_rate_limit": 60,
                "sequential_generation": True,
                "context_window": 1,
                "enable_volume_summary": False,
                "checkpoint_interval": 1,
                "chapter_timeout_seconds": self.chapter_timeout_seconds,
            },
        )
        self.task_id = body["data"]["task_id"]
        self.generation_started_monotonic = time.monotonic()
        print(f"Task started: {self.task_id}")

    def _cancel_after_chapter(self, chapter_number: int) -> None:
        already_completed = int(self.last_status.get("completed_chapters") or 0)
        wait_seconds = self._wait_budget_seconds(chapter_number - already_completed)
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            status = self.call("GET", f"/generator/status/{self.task_id}")["data"]
            self.last_status = status
            self._observe_status(status)
            print(
                f"Status: {status['status']} "
                f"{status['completed_chapters']}/{status['total_chapters']} "
                f"{status['progress_percent']:.1f}%"
            )
            if status["completed_chapters"] >= chapter_number and status["status"] == "running":
                self.call("POST", f"/generator/cancel/{self.task_id}")
                print(f"Task cancelled after chapter {chapter_number}")
                self._wait_for_status({"cancelled", "completed", "completed_with_issues", "failed"})
                self._require_checkpoint()
                return
            if status["status"] in {"completed", "completed_with_issues", "failed", "cancelled"}:
                raise RuntimeError(f"Task finished before cancellation target: {status}")
            if chapter_number in set(status.get("failed_chapter_numbers") or []):
                raise RuntimeError(f"Cancellation target chapter {chapter_number} failed before checkpoint target: {status}")
            self._enforce_failure_guard(status)
            time.sleep(5)
        raise TimeoutError(
            f"Timed out after {wait_seconds}s waiting for chapter {chapter_number} before cancellation."
        )

    def _resume_generation(self) -> None:
        body = self.call("POST", f"/generator/resume/{self.task_id}")
        self.resume_count += 1
        print(f"Resumed from chapter {body['data']['resumed_from_chapter']}")

    def _wait_for_status(self, terminal_statuses: set[str]) -> dict[str, Any]:
        remaining_chapters = max(1, self.chapters - int(self.last_status.get("completed_chapters") or 0))
        wait_seconds = self._wait_budget_seconds(remaining_chapters)
        deadline = time.monotonic() + wait_seconds
        last_status = {}
        known_terminal_statuses = {"completed", "completed_with_issues", "failed", "cancelled"}
        while time.monotonic() < deadline:
            status = self.call("GET", f"/generator/status/{self.task_id}")["data"]
            self.last_status = status
            last_status = status
            self._observe_status(status)
            print(
                f"Status: {status['status']} "
                f"{status['completed_chapters']}/{status['total_chapters']} "
                f"{status['progress_percent']:.1f}%"
            )
            if status["status"] in terminal_statuses:
                if status["status"] != "completed" and terminal_statuses == {"completed"}:
                    raise RuntimeError(f"Task did not complete successfully: {status}")
                return status
            if status["status"] in known_terminal_statuses:
                raise RuntimeError(f"Task reached unexpected terminal status: {status}")
            self._enforce_failure_guard(status)
            time.sleep(5)
        raise TimeoutError(f"Timed out after {wait_seconds}s waiting for {terminal_statuses}; last={last_status}")

    def _wait_budget_seconds(self, remaining_chapters: int = 1) -> int:
        safe_remaining = max(1, int(remaining_chapters or 1))
        return max(SLOW_TIMEOUT, int(self.chapter_timeout_seconds) * safe_remaining + 300)

    def _observe_status(self, status: dict[str, Any]) -> None:
        self.status_poll_count += 1
        if not self.generation_started_monotonic:
            self.generation_started_monotonic = time.monotonic()
        elapsed = round(time.monotonic() - self.generation_started_monotonic, 2)
        observed_at = datetime.now(timezone.utc).isoformat()

        for chapter_number in self._status_chapter_numbers(status, "completed_chapter_numbers", "completed_chapters"):
            existing = self.chapter_observations.get(chapter_number)
            if not existing or existing.get("outcome") != "completed":
                self.chapter_observations[chapter_number] = {
                    "chapter_number": chapter_number,
                    "outcome": "completed",
                    "observed_at": observed_at,
                    "elapsed_seconds": elapsed,
                }

        completed = set(self._status_chapter_numbers(status, "completed_chapter_numbers", "completed_chapters"))
        for chapter_number in self._status_chapter_numbers(status, "failed_chapter_numbers", "failed_chapters"):
            if chapter_number in completed:
                continue
            self.chapter_observations.setdefault(
                chapter_number,
                {
                    "chapter_number": chapter_number,
                    "outcome": "failed",
                    "observed_at": observed_at,
                    "elapsed_seconds": elapsed,
                },
            )

    @staticmethod
    def _status_chapter_numbers(status: dict[str, Any], numbers_key: str, count_key: str) -> list[int]:
        raw_numbers = status.get(numbers_key)
        if isinstance(raw_numbers, list):
            numbers = []
            for item in raw_numbers:
                try:
                    chapter_number = int(item)
                except (TypeError, ValueError):
                    continue
                if chapter_number > 0:
                    numbers.append(chapter_number)
            return sorted(set(numbers))
        try:
            count = int(status.get(count_key) or 0)
        except (TypeError, ValueError):
            count = 0
        return list(range(1, max(0, count) + 1))

    def _enforce_failure_guard(self, status: dict[str, Any]) -> None:
        failed = int(status.get("failed_chapters") or 0)
        if failed > self.max_failures:
            try:
                self.call("POST", f"/generator/cancel/{self.task_id}", expect_success=False)
            finally:
                raise RuntimeError(
                    f"Failure guard tripped: failed_chapters={failed}, max_failures={self.max_failures}"
                )

    def _result_payload(
        self,
        *,
        completed: bool,
        exports: dict[str, dict[str, Any]] | None = None,
        readiness: dict[str, Any] | None = None,
        semantic_health: dict[str, Any] | None = None,
        error: Exception | None = None,
    ) -> dict[str, Any]:
        if semantic_health is None:
            semantic_health = self._semantic_dependency_not_checked("not_collected")
        live_retry_decision = self._live_retry_decision(completed=completed, error=error)
        report_sections = self._build_report_sections(
            completed=completed,
            readiness=readiness,
            semantic_health=semantic_health,
            live_retry_decision=live_retry_decision,
            error=error,
        )
        return {
            "dry_run": False,
            "completed": completed,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "profile": self.profile,
            "novel_id": self.novel_id,
            "task_id": self.task_id,
            "chapters": self.chapters,
            "chapter_length": self.chapter_length,
            "chapter_timeout_seconds": self.chapter_timeout_seconds,
            "long_serial_mode": self.long_serial_mode,
            "skip_health_check": self.skip_health_check,
            "token_budget": estimate_token_budget(self.chapters, self.chapter_length),
            "max_failures": self.max_failures,
            "wait_timeout_seconds": self._wait_budget_seconds(),
            "breakpoint_chapters": self.breakpoint_chapters,
            "resume_count": self.resume_count,
            "export_formats": self.export_formats,
            "exports": exports or {},
            "readiness_passed": readiness["passed"] if readiness else None,
            "readiness_score": readiness["score"] if readiness else None,
            "last_status": self._safe_status(self.last_status),
            "status_poll_count": self.status_poll_count,
            "chapter_observations": list(self._safe_chapter_observations()),
            "report_sections": report_sections,
            "manual_actions": report_sections["manual_intervention"]["actions"],
            "live_retry_decision": live_retry_decision,
            "llm_calls": True,
            "content_included": False,
        }

    def _failure_result(self, exc: Exception) -> dict[str, Any]:
        return {
            **self._result_payload(completed=False, error=exc),
            "error_type": type(exc).__name__,
            "error_message": self._redact_text(str(exc))[:500],
        }

    def _build_report_sections(
        self,
        *,
        completed: bool,
        readiness: dict[str, Any] | None,
        semantic_health: dict[str, Any],
        live_retry_decision: dict[str, Any],
        error: Exception | None = None,
    ) -> dict[str, Any]:
        content_quality = self._content_quality_summary(readiness)
        manual_intervention = self._manual_intervention_summary(
            completed=completed,
            content_quality=content_quality,
            semantic_health=semantic_health,
            live_retry_decision=live_retry_decision,
            error=error,
        )
        return {
            "provider_latency": self._provider_latency_summary(completed=completed, error=error),
            "content_quality": content_quality,
            "semantic_dependency_health": semantic_health,
            "manual_intervention": manual_intervention,
        }

    def _provider_latency_summary(self, *, completed: bool, error: Exception | None = None) -> dict[str, Any]:
        observations = list(self._safe_chapter_observations())
        completed_observations = [item for item in observations if item.get("outcome") == "completed"]
        failed_observations = [item for item in observations if item.get("outcome") == "failed"]
        elapsed_values = [
            float(item["elapsed_seconds"])
            for item in observations
            if isinstance(item.get("elapsed_seconds"), (int, float))
        ]
        completed_elapsed = [
            float(item["elapsed_seconds"])
            for item in completed_observations
            if isinstance(item.get("elapsed_seconds"), (int, float))
        ]
        failed_chapter_numbers = self._failed_chapter_numbers()
        if isinstance(error, TimeoutError):
            status = "timeout"
        elif failed_chapter_numbers or failed_observations:
            status = "failed_chapters_observed"
        elif completed:
            status = "completed"
        elif observations:
            status = "incomplete"
        else:
            status = "not_observed"
        remaining_chapters = max(1, self.chapters - len(completed_observations))
        return {
            "status": status,
            "chapter_timeout_seconds": self.chapter_timeout_seconds,
            "single_wait_budget_seconds": self._wait_budget_seconds(),
            "remaining_wait_budget_seconds": self._wait_budget_seconds(remaining_chapters),
            "status_poll_count": self.status_poll_count,
            "observed_chapters": len(observations),
            "completed_observations": len(completed_observations),
            "failed_observations": len(failed_observations),
            "failed_chapter_numbers": failed_chapter_numbers,
            "first_completion_seconds": min(completed_elapsed) if completed_elapsed else None,
            "last_observed_seconds": max(elapsed_values) if elapsed_values else None,
        }

    def _content_quality_summary(self, readiness: dict[str, Any] | None) -> dict[str, Any]:
        if not readiness:
            return {
                "status": "not_checked",
                "passed": None,
                "score": None,
                "issue_counts": {"blocker": 0, "warning": 0, "info": 0},
                "issue_codes": [],
            }

        issues = readiness.get("issues") or []
        issue_counts: dict[str, int] = {"blocker": 0, "warning": 0, "info": 0}
        issue_codes: list[dict[str, str]] = []
        for issue in issues:
            if not isinstance(issue, dict):
                continue
            severity = str(issue.get("severity") or "info")
            issue_counts[severity] = issue_counts.get(severity, 0) + 1
            code = issue.get("code")
            if code and len(issue_codes) < 12:
                issue_codes.append(
                    {
                        "severity": severity,
                        "code": self._redact_text(code)[:120],
                    }
                )

        passed = bool(readiness.get("passed"))
        if passed:
            status = "passed"
        elif issue_counts.get("blocker", 0):
            status = "blocked"
        elif issue_counts.get("warning", 0):
            status = "warning"
        else:
            status = "needs_review"

        return {
            "status": status,
            "passed": passed,
            "score": readiness.get("score"),
            "issue_counts": issue_counts,
            "issue_codes": issue_codes,
        }

    def _semantic_dependency_health(self) -> dict[str, Any]:
        try:
            body = self.call(
                "GET",
                "/references/vector-index-stats?check_model=false",
                timeout=FAST_TIMEOUT,
                expect_success=False,
            )
            data = body.get("data") if isinstance(body, dict) else {}
            if not isinstance(data, dict):
                data = {}
            runtime = data.get("runtime") or {}
            if not isinstance(runtime, dict):
                runtime = {}

            semantic_ready = data.get("semantic_search_ready")
            degraded = data.get("degraded_to_keyword")
            if semantic_ready is True:
                status = "ready"
            elif degraded is True or semantic_ready is False:
                status = "degraded"
            else:
                status = "unknown"

            return {
                "checked": True,
                "status": status,
                "semantic_search_ready": semantic_ready,
                "degraded_to_keyword": degraded,
                "total_vectors": data.get("total_vectors"),
                "runtime_model_status": runtime.get("model_status"),
                "degrade_reason": self._redact_text(
                    data.get("degrade_reason") or runtime.get("error") or ""
                )[:300],
                "operator_action": self._redact_text(
                    data.get("operator_action") or runtime.get("operator_action") or ""
                )[:300],
            }
        except Exception as exc:
            return {
                "checked": False,
                "status": "unavailable",
                "semantic_search_ready": None,
                "degraded_to_keyword": None,
                "error_type": type(exc).__name__,
                "error_message": self._redact_text(str(exc))[:300],
            }

    @staticmethod
    def _semantic_dependency_not_checked(reason: str) -> dict[str, Any]:
        return {
            "checked": False,
            "status": "not_checked",
            "semantic_search_ready": None,
            "degraded_to_keyword": None,
            "reason": reason,
        }

    def _manual_intervention_summary(
        self,
        *,
        completed: bool,
        content_quality: dict[str, Any],
        semantic_health: dict[str, Any],
        live_retry_decision: dict[str, Any],
        error: Exception | None = None,
    ) -> dict[str, Any]:
        actions: list[dict[str, Any]] = []

        if error is not None:
            actions.append(
                {
                    "code": "inspect_live_run_failure",
                    "severity": "blocker",
                    "reason": type(error).__name__,
                }
            )

        failed_chapter_numbers = self._failed_chapter_numbers()
        failed_count = self._failed_chapter_count()
        if failed_count:
            actions.append(
                {
                    "code": "retry_failed_chapters",
                    "severity": "warning",
                    "chapter_numbers": failed_chapter_numbers,
                    "reason": live_retry_decision.get("reason", ""),
                }
            )

        if content_quality.get("status") in {"blocked", "warning", "needs_review"}:
            actions.append(
                {
                    "code": "review_publish_readiness",
                    "severity": "blocker" if content_quality.get("status") == "blocked" else "warning",
                    "issue_counts": content_quality.get("issue_counts", {}),
                    "score": content_quality.get("score"),
                }
            )

        if semantic_health.get("semantic_search_ready") is False or semantic_health.get("status") in {
            "degraded",
            "unavailable",
        }:
            actions.append(
                {
                    "code": "repair_semantic_retrieval_dependencies",
                    "severity": "warning",
                    "reason": (
                        semantic_health.get("degrade_reason")
                        or semantic_health.get("error_message")
                        or semantic_health.get("status")
                        or ""
                    ),
                }
            )

        if not completed and not actions:
            actions.append(
                {
                    "code": "inspect_incomplete_live_run",
                    "severity": "warning",
                    "reason": "Live run did not complete but no specific failure category was observed.",
                }
            )

        return {
            "required": bool(actions),
            "action_count": len(actions),
            "actions": self._safe_report_value(actions),
        }

    def _live_retry_decision(self, *, completed: bool, error: Exception | None = None) -> dict[str, Any]:
        failed_chapter_numbers = self._failed_chapter_numbers()
        failed_count = self._failed_chapter_count()
        if failed_count:
            return {
                "status": "recommended",
                "recommended": True,
                "synthetic_retry_covered": True,
                "failed_chapter_numbers": failed_chapter_numbers,
                "reason": (
                    "A live generation has failed chapter state; run a small failed-chapter retry sample "
                    "or inspect the kept local task before increasing chapter counts."
                ),
            }
        if error is not None:
            return {
                "status": "not_first_choice",
                "recommended": False,
                "synthetic_retry_covered": True,
                "failed_chapter_numbers": [],
                "reason": (
                    "Synthetic failed-chapter retry is covered; this live failure does not expose "
                    "failed chapter numbers, so inspect provider latency or backend failure first."
                ),
            }
        if completed:
            status = "not_needed"
            reason = (
                "Synthetic failed-chapter retry is covered and this live run completed; run a live retry "
                "sample only after a new live run produces failed chapter numbers or before release hardening."
            )
        else:
            status = "defer"
            reason = "No failed chapter state is available yet; keep the synthetic retry drill as the current baseline."
        return {
            "status": status,
            "recommended": False,
            "synthetic_retry_covered": True,
            "failed_chapter_numbers": [],
            "reason": reason,
        }

    def _failed_chapter_numbers(self) -> list[int]:
        raw_numbers = self.last_status.get("failed_chapter_numbers")
        numbers: list[int] = []
        if isinstance(raw_numbers, list):
            for item in raw_numbers:
                try:
                    chapter_number = int(item)
                except (TypeError, ValueError):
                    continue
                if chapter_number > 0:
                    numbers.append(chapter_number)
        for item in self.chapter_observations.values():
            if item.get("outcome") != "failed":
                continue
            try:
                chapter_number = int(item.get("chapter_number"))
            except (TypeError, ValueError):
                continue
            if chapter_number > 0:
                numbers.append(chapter_number)
        return sorted(set(numbers))

    def _failed_chapter_count(self) -> int:
        try:
            explicit_count = int(self.last_status.get("failed_chapters") or 0)
        except (TypeError, ValueError):
            explicit_count = 0
        return max(explicit_count, len(self._failed_chapter_numbers()))

    def _safe_status(self, status: dict[str, Any]) -> dict[str, Any]:
        safe_keys = (
            "task_id",
            "novel_id",
            "status",
            "progress_percent",
            "current_chapter",
            "total_chapters",
            "completed_chapters",
            "failed_chapters",
            "completed_chapter_numbers",
            "failed_chapter_numbers",
            "checkpoint_completed_chapters",
            "checkpoint_total_chapters",
            "has_checkpoint",
            "is_resumable",
            "recovery_hint",
            "error_message",
        )
        return {key: self._safe_report_value(status.get(key)) for key in safe_keys if key in status}

    def _safe_report_value(self, value: Any) -> Any:
        if isinstance(value, str):
            return self._redact_text(value)
        if isinstance(value, list):
            return [self._safe_report_value(item) for item in value]
        if isinstance(value, dict):
            return {str(key): self._safe_report_value(item) for key, item in value.items()}
        return value

    @staticmethod
    def _redact_text(text: object) -> str:
        safe = str(text)
        try:
            api_key = init_config().llm_api_key
        except Exception:
            api_key = ""
        if api_key:
            safe = safe.replace(api_key, "***")
        for pattern in SECRET_PATTERNS:
            safe = pattern.sub("***", safe)
        return safe

    def _require_checkpoint(self) -> None:
        checkpoints = self.call("GET", "/generator/checkpoints")["data"]
        for checkpoint in checkpoints:
            if checkpoint["task_id"] == self.task_id:
                if checkpoint["completed_chapters"] < 1:
                    raise RuntimeError(f"Checkpoint has no completed chapters: {checkpoint}")
                print(f"Checkpoint found: {checkpoint}")
                return
        raise RuntimeError(f"Checkpoint not found for {self.task_id}")

    def _require_clean_completion_checkpoint_removed(self) -> None:
        status = self.call("GET", f"/generator/status/{self.task_id}")["data"]
        self.last_status = status
        if int(status.get("failed_chapters") or 0):
            raise RuntimeError(f"Clean completion expected zero failed chapters: {status}")
        if status.get("has_checkpoint"):
            raise RuntimeError(f"Clean completion should remove checkpoint: {status}")

    def _export_formats(self) -> dict[str, dict[str, Any]]:
        exports: dict[str, dict[str, Any]] = {}
        for format_name in self.export_formats:
            data = self.call("GET", f"/chapters/export/{self.novel_id}?format={format_name}")["data"]
            if format_name == "json":
                export = data["export"]
                if export["total_chapters"] < self.chapters:
                    raise RuntimeError(f"Exported chapter count too low: {export['total_chapters']}")
                exports[format_name] = {
                    "total_chapters": export["total_chapters"],
                    "total_words": export["total_words"],
                }
            else:
                content = data.get("content", "")
                exports[format_name] = {
                    "content_chars": len(content),
                    "format": data.get("format", format_name),
                }
            print(f"Export {format_name}: {exports[format_name]}")
        return exports

    def _run_publish_readiness(self) -> dict[str, Any]:
        query = urlencode(
            {
                "min_progress_pct": 100.0,
                "min_overall_health": 40.0,
                "min_chapter_word_ratio": 0.25,
                "max_avg_slop_score": 30.0,
                "max_chapter_slop_score": 30.0,
                "require_self_checks": "false",
            }
        )
        result = self.call("GET", f"/novels/{self.novel_id}/publish-readiness?{query}")["data"]
        print(f"Publish readiness: passed={result['passed']} score={result['score']}")
        if not result["passed"]:
            blockers = [i for i in result["issues"] if i["severity"] == "blocker"]
            for issue in blockers[:5]:
                print(f"  blocker: {issue['code']} {issue['message']}")
        return result

    def _dry_run_result(self) -> dict[str, Any]:
        live_retry_decision = {
            "status": "defer",
            "recommended": False,
            "synthetic_retry_covered": True,
            "failed_chapter_numbers": [],
            "reason": "Dry run only; no live failed chapter state is available.",
        }
        report_sections = {
            "provider_latency": {
                "status": "planned",
                "chapter_timeout_seconds": self.chapter_timeout_seconds,
                "single_wait_budget_seconds": self._wait_budget_seconds(),
                "remaining_wait_budget_seconds": self._wait_budget_seconds(self.chapters),
                "status_poll_count": 0,
                "observed_chapters": 0,
                "completed_observations": 0,
                "failed_observations": 0,
                "failed_chapter_numbers": [],
                "first_completion_seconds": None,
                "last_observed_seconds": None,
            },
            "content_quality": self._content_quality_summary(None),
            "semantic_dependency_health": {
                "checked": False,
                "status": "not_checked",
                "semantic_search_ready": None,
                "degraded_to_keyword": None,
                "reason": "dry_run",
            },
            "manual_intervention": {
                "required": False,
                "action_count": 0,
                "actions": [],
            },
        }
        return {
            "dry_run": True,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "profile": self.profile,
            "root_url": self.root_url,
            "chapters": self.chapters,
            "chapter_length": self.chapter_length,
            "chapter_timeout_seconds": self.chapter_timeout_seconds,
            "long_serial_mode": self.long_serial_mode,
            "skip_health_check": self.skip_health_check,
            "token_budget": estimate_token_budget(self.chapters, self.chapter_length),
            "max_failures": self.max_failures,
            "wait_timeout_seconds": self._wait_budget_seconds(),
            "breakpoint_chapters": self.breakpoint_chapters,
            "export_formats": self.export_formats,
            "report_output": str(self.report_output) if self.report_output else "",
            "report_sections": report_sections,
            "manual_actions": [],
            "live_retry_decision": live_retry_decision,
            "llm_calls": False,
            "content_included": False,
        }

    def _safe_chapter_observations(self) -> list[dict[str, Any]]:
        return [
            self.chapter_observations[chapter_number]
            for chapter_number in sorted(self.chapter_observations)
        ]

    def _write_report(self, result: dict[str, Any]) -> None:
        if not self.report_output:
            return
        self.report_output.parent.mkdir(parents=True, exist_ok=True)
        self.report_output.write_text(json.dumps(result, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        print(f"Report written: {self.report_output}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a small live MiniMax E2E exercise.")
    parser.add_argument("--root-url", default="http://127.0.0.1:8000")
    parser.add_argument("--profile", choices=sorted(DRILL_PROFILES), default="small")
    parser.add_argument("--chapters", type=int)
    parser.add_argument("--chapter-length", type=int)
    parser.add_argument("--breakpoint-count", type=int)
    parser.add_argument("--breakpoint-chapters", default="", help="Comma-separated completed chapter numbers to cancel after.")
    parser.add_argument("--export-formats", default="json", help="Comma-separated list: json,txt,markdown.")
    parser.add_argument("--report-output", help="Optional JSON report path. The report contains stats only.")
    parser.add_argument("--max-chapters", type=int, default=30)
    parser.add_argument("--max-estimated-tokens", type=int, default=200000)
    parser.add_argument("--max-failures", type=int, default=1)
    parser.add_argument(
        "--chapter-timeout-seconds",
        type=int,
        default=600,
        help="Backend per-chapter generation timeout to request for this drill.",
    )
    parser.add_argument("--allow-large", action="store_true", help="Allow runs beyond the default chapter/token guardrails.")
    parser.add_argument("--long-serial-mode", action="store_true", help="Enable long serial context-pack mode for the live drill.")
    parser.add_argument("--skip-health-check", action="store_true", help="Skip root /health probe and rely on /api plus business endpoints.")
    parser.add_argument("--dry-run", action="store_true", help="Validate the drill plan without calling the backend or LLM.")
    parser.add_argument("--keep-data", action="store_true")
    args = parser.parse_args(argv)
    profile_defaults = DRILL_PROFILES[args.profile]
    chapters = args.chapters if args.chapters is not None else profile_defaults["chapters"]
    chapter_length = args.chapter_length if args.chapter_length is not None else profile_defaults["chapter_length"]
    breakpoint_count = args.breakpoint_count if args.breakpoint_count is not None else profile_defaults["breakpoint_count"]
    if args.chapter_timeout_seconds < 60 or args.chapter_timeout_seconds > 3600:
        raise ValueError("--chapter-timeout-seconds must be between 60 and 3600.")
    token_budget = estimate_token_budget(chapters, chapter_length)
    validate_cost_guards(
        chapters=chapters,
        estimated_tokens=token_budget["estimated_total_tokens"],
        max_chapters=args.max_chapters,
        max_estimated_tokens=args.max_estimated_tokens,
        allow_large=args.allow_large,
    )

    runner = LiveE2E(
        args.root_url,
        chapters,
        chapter_length,
        keep_data=args.keep_data,
        breakpoint_count=breakpoint_count,
        breakpoint_chapters=parse_int_csv(args.breakpoint_chapters),
        export_formats=parse_export_formats(args.export_formats),
        report_output=args.report_output,
        dry_run=args.dry_run,
        profile=args.profile,
        max_failures=args.max_failures,
        chapter_timeout_seconds=args.chapter_timeout_seconds,
        long_serial_mode=args.long_serial_mode,
        skip_health_check=args.skip_health_check,
    )
    try:
        result = runner.run()
        print("\nLive E2E result:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        runner.cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
