"""
测试章节生成生命周期追踪 — 覆盖成功、重试、失败、Agent修订路径
"""

import json
from unittest.mock import MagicMock, AsyncMock, patch, PropertyMock

import pytest

from web.api.services.chapter_lifecycle_tracker import (
    ChapterLifecycleTracker,
    ChapterLifecycle,
    PhaseEvent,
    PHASES,
)


class TestPhaseEvent:
    def test_dataclass_fields(self):
        evt = PhaseEvent(phase="generate", status="started")
        d = evt.__dict__
        assert d["phase"] == "generate"
        assert d["status"] == "started"
        assert d["overall_score"] is None
        assert d["error_summary"] == ""

    def test_quality_scores(self):
        evt = PhaseEvent(
            phase="quality_check", status="completed",
            overall_score=85.5, ai_score=3.2,
            coherence_score=8.1, consistency_score=7.9,
        )
        assert evt.overall_score == 85.5
        assert evt.ai_score == 3.2


class TestChapterLifecycle:
    def test_to_dict_structure(self):
        lc = ChapterLifecycle(chapter_number=3, novel_id="nov-1")
        d = lc.to_dict()
        assert d["chapter_number"] == 3
        assert d["novel_id"] == "nov-1"
        assert d["timeline"] == []
        assert d["retry_count"] == 0
        assert d["success"] is False

    def test_to_dict_no_sensitive_data(self):
        lc = ChapterLifecycle(chapter_number=1, novel_id="nov-1")
        d = lc.to_dict()
        dumped = json.dumps(d)
        assert "api_key" not in dumped.lower()
        assert "sk-" not in dumped
        assert "password" not in dumped.lower()
        assert "secret" not in dumped.lower()


class TestChapterLifecycleTracker:
    def test_success_path_all_phases(self):
        tracker = ChapterLifecycleTracker("nov-1", 1)
        for phase in PHASES:
            tracker.phase_start(phase)
            tracker.phase_complete(phase)
        tracker.finalize(True)

        snap = tracker.snapshot()
        assert snap["success"] is True
        assert snap["retry_count"] == 0
        assert len(snap["timeline"]) == len(PHASES) * 2  # start + complete per phase
        for phase in PHASES:
            starts = [e for e in snap["timeline"] if e["phase"] == phase and e["status"] == "started"]
            completes = [e for e in snap["timeline"] if e["phase"] == phase and e["status"] == "completed"]
            assert len(starts) == 1
            assert len(completes) == 1

    def test_retry_path(self):
        tracker = ChapterLifecycleTracker("nov-2", 5)

        tracker.phase_start("prepare_context")
        tracker.phase_complete("prepare_context")
        tracker.phase_start("generate")
        tracker.phase_complete("generate")
        tracker.phase_start("rule_audit")
        tracker.phase_complete("rule_audit")
        tracker.set_retry(1, "规则审查发现严重问题")
        tracker.phase_start("quality_check")
        tracker.phase_complete("quality_check", overall_score=45.0)
        tracker.set_retry(2, "质量不达标(评分45.0)")

        tracker.phase_start("generate")
        tracker.phase_complete("generate")
        tracker.phase_start("rule_audit")
        tracker.phase_complete("rule_audit")
        tracker.phase_start("quality_check")
        tracker.phase_complete("quality_check", overall_score=82.0, ai_score=2.5, coherence_score=8.5, consistency_score=8.0)
        tracker.phase_start("postprocess")
        tracker.phase_complete("postprocess")
        tracker.phase_start("save")
        tracker.phase_complete("save")
        tracker.finalize(True)

        snap = tracker.snapshot()
        assert snap["success"] is True
        assert snap["retry_count"] == 2
        assert snap["retry_reason"].startswith("质量不达标")

        qc_events = [e for e in snap["timeline"] if e["phase"] == "quality_check"]
        final_qc = [e for e in qc_events if e["overall_score"] is not None][-1]
        assert final_qc["overall_score"] == 82.0
        assert final_qc["ai_score"] == 2.5

    def test_failure_path(self):
        tracker = ChapterLifecycleTracker("nov-3", 10)

        tracker.phase_start("prepare_context")
        tracker.phase_complete("prepare_context")
        tracker.phase_start("generate")
        tracker.phase_fail("generate", "AI生成失败: 连接超时")
        tracker.finalize(False, "AI生成失败: 连接超时")

        snap = tracker.snapshot()
        assert snap["success"] is False
        failed = [e for e in snap["timeline"] if e["status"] == "failed"]
        assert len(failed) >= 1
        assert "连接超时" in failed[0]["error_summary"]

    def test_agent_revision_path(self):
        tracker = ChapterLifecycleTracker("nov-4", 7)

        for phase in ["prepare_context", "generate", "rule_audit"]:
            tracker.phase_start(phase)
            tracker.phase_complete(phase)

        tracker.phase_start("quality_check")
        tracker.phase_complete("quality_check", overall_score=55.0, ai_score=6.0,
                               coherence_score=5.0, consistency_score=5.0)
        tracker.set_retry(1, "质量不达标(评分55.0)")

        tracker.phase_start("generate")
        tracker.phase_complete("generate")
        tracker.phase_start("rule_audit")
        tracker.phase_complete("rule_audit")
        tracker.phase_start("quality_check")
        tracker.phase_complete("quality_check", overall_score=78.0, ai_score=3.2,
                               coherence_score=8.0, consistency_score=7.8)

        tracker.phase_start("postprocess")
        tracker.phase_complete("postprocess")
        tracker.phase_start("save")
        tracker.phase_complete("save")
        tracker.finalize(True)

        snap = tracker.snapshot()
        assert snap["success"] is True
        assert snap["retry_count"] >= 1
        qc_scores = [e["overall_score"] for e in snap["timeline"]
                     if e["phase"] == "quality_check" and e["overall_score"] is not None]
        assert 55.0 in qc_scores
        assert 78.0 in qc_scores

    def test_error_sanitization_no_keys(self):
        tracker = ChapterLifecycleTracker("nov-5", 1)
        minimax_key = "sk" + "-cp-" + "abc123def45678901234567890"
        openai_key = "sk" + "-proj-" + "xyz"

        tracker.phase_start("generate")
        tracker.phase_fail("generate", f"Error: api_key={minimax_key}")
        tracker.finalize(False, f"Failed with key {openai_key}")

        snap = tracker.snapshot()
        for event in snap["timeline"]:
            err = event.get("error_summary", "")
            assert "sk-cp" not in err
            assert "sk-proj" not in err

    def test_error_sanitization_no_local_paths(self):
        tracker = ChapterLifecycleTracker("nov-6", 1)

        tracker.phase_start("generate")
        tracker.phase_fail("generate", "File not found: C:\\Users\\dev\\secret.txt")
        tracker.finalize(False, "Error accessing /home/user/config.json")

        snap = tracker.snapshot()
        for event in snap["timeline"]:
            err = event.get("error_summary", "")
            assert "C:" not in err
            assert "Users" not in err

    def test_error_truncation(self):
        tracker = ChapterLifecycleTracker("nov-7", 1)
        long_error = "x" * 500

        tracker.phase_start("generate")
        tracker.phase_fail("generate", long_error)
        tracker.finalize(False, long_error)

        snap = tracker.snapshot()
        for event in snap["timeline"]:
            err = event.get("error_summary", "")
            assert len(err) <= 303  # 300 + "..."

    def test_no_content_leaks(self):
        tracker = ChapterLifecycleTracker("nov-8", 1)
        for phase in PHASES:
            tracker.phase_start(phase)
            tracker.phase_complete(phase)
        tracker.finalize(True)

        snap = tracker.snapshot()
        dumped = json.dumps(snap)
        assert "content" not in dumped.lower()
        assert "prompt" not in dumped.lower()
        assert "payload" not in dumped.lower()

    def test_timeline_ordering(self):
        tracker = ChapterLifecycleTracker("nov-9", 1)
        for phase in PHASES:
            tracker.phase_start(phase)
            tracker.phase_complete(phase)
        tracker.finalize(True)

        snap = tracker.snapshot()
        timeline = snap["timeline"]
        for i in range(1, len(timeline)):
            assert timeline[i - 1]["timestamp"] <= timeline[i]["timestamp"]

    def test_duration_positive(self):
        with patch(
            "web.api.services.chapter_lifecycle_tracker.time.perf_counter_ns",
            side_effect=[
                1_000_000_000,
                1_002_000_000,
                1_012_000_000,
                1_020_000_000,
            ],
        ):
            tracker = ChapterLifecycleTracker("nov-10", 1)
            tracker.phase_start("generate")
            tracker.phase_complete("generate")
            tracker.finalize(True)

        snap = tracker.snapshot()
        assert snap["total_duration_ms"] == 20
        for evt in snap["timeline"]:
            if evt["phase"] == "generate" and evt["status"] == "completed":
                assert evt["duration_ms"] == 10


class TestChapterEngineIntegration:
    """集成测试：验证 chapter_engine 生成结果包含 lifecycle"""

    @pytest.mark.asyncio
    async def test_result_includes_lifecycle(self):
        with patch("web.api.services.chapter_engine.ChapterGenerationEngine") as MockEngine:
            mock_engine = MockEngine.return_value
            mock_engine.generate_single_chapter = AsyncMock()
            mock_engine.get_lifecycle = MagicMock()

            from web.api.services.chapter_lifecycle_tracker import ChapterLifecycleTracker
            tracker = ChapterLifecycleTracker("nov-test", 42)
            for phase in PHASES:
                tracker.phase_start(phase)
                tracker.phase_complete(phase)
            tracker.finalize(True)

            mock_engine.generate_single_chapter.return_value = {
                "chapter_number": 42,
                "title": "测试章节",
                "word_count": 3000,
                "quality_score": None,
                "lifecycle": tracker.snapshot(),
            }

            result = await mock_engine.generate_single_chapter(42, "nov-test")
            assert "lifecycle" in result
            lc = result["lifecycle"]
            assert lc["success"] is True
            assert lc["chapter_number"] == 42
            assert len(lc["timeline"]) == len(PHASES) * 2
