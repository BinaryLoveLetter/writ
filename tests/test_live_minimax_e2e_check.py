import json
from urllib.parse import parse_qs, urlsplit

import pytest

from scripts.live_minimax_e2e_check import (
    LiveE2E,
    estimate_token_budget,
    parse_export_formats,
    parse_int_csv,
    resolve_breakpoints,
    validate_cost_guards,
)


def test_parse_live_drill_options():
    assert parse_int_csv("1, 3,5") == [1, 3, 5]
    assert parse_export_formats("json,txt,markdown") == ["json", "txt", "markdown"]
    assert resolve_breakpoints(5, 3, []) == [1, 2, 3]
    assert resolve_breakpoints(5, 3, [0, 2, 2, 4, 5]) == [2, 4]


def test_live_drill_cost_guards():
    budget = estimate_token_budget(3, 1000)
    assert budget["estimated_words"] == 3000
    assert budget["estimated_total_tokens"] == 7800

    validate_cost_guards(
        chapters=3,
        estimated_tokens=budget["estimated_total_tokens"],
        max_chapters=5,
        max_estimated_tokens=10000,
        allow_large=False,
    )

    with pytest.raises(ValueError):
        validate_cost_guards(
            chapters=31,
            estimated_tokens=budget["estimated_total_tokens"],
            max_chapters=30,
            max_estimated_tokens=100000,
            allow_large=False,
        )

    with pytest.raises(ValueError):
        validate_cost_guards(
            chapters=3,
            estimated_tokens=200001,
            max_chapters=30,
            max_estimated_tokens=200000,
            allow_large=False,
        )


def test_parse_live_drill_rejects_unknown_export_format():
    with pytest.raises(ValueError):
        parse_export_formats("json,epub")


def test_live_drill_dry_run_writes_stats_only_report(tmp_path):
    report = tmp_path / "live-report.json"
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        6,
        1000,
        breakpoint_chapters=[1, 3, 6],
        export_formats=["json", "txt"],
        report_output=str(report),
        dry_run=True,
        chapter_timeout_seconds=1200,
        long_serial_mode=True,
        skip_health_check=True,
    )

    result = runner.run()
    payload = json.loads(report.read_text(encoding="utf-8"))

    assert result["dry_run"] is True
    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["token_budget"]["estimated_total_tokens"] == 15600
    assert result["chapter_timeout_seconds"] == 1200
    assert result["long_serial_mode"] is True
    assert result["skip_health_check"] is True
    assert result["wait_timeout_seconds"] == 1500
    assert result["breakpoint_chapters"] == [1, 3]
    assert payload["chapter_timeout_seconds"] == 1200
    assert payload["long_serial_mode"] is True
    assert payload["skip_health_check"] is True
    assert payload["wait_timeout_seconds"] == 1500
    assert payload["export_formats"] == ["json", "txt"]
    assert payload["report_sections"]["provider_latency"]["status"] == "planned"
    assert payload["report_sections"]["semantic_dependency_health"]["status"] == "not_checked"
    assert payload["live_retry_decision"]["recommended"] is False
    assert "LLM_API_KEY" not in report.read_text(encoding="utf-8")
    assert "content" not in payload


def test_live_drill_writes_metadata_only_failure_report(tmp_path, monkeypatch):
    report = tmp_path / "failure-report.json"
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        4,
        1000,
        breakpoint_chapters=[2],
        export_formats=["json", "txt"],
        report_output=str(report),
        chapter_timeout_seconds=900,
    )
    runner.novel_id = "novel-failure"
    runner.task_id = "task-failure"
    runner.last_status = {
        "task_id": "task-failure",
        "novel_id": "novel-failure",
        "status": "running",
        "completed_chapters": 1,
        "failed_chapters": 1,
        "completed_chapter_numbers": [1],
        "failed_chapter_numbers": [2],
        "progress_percent": 25.0,
        "unsafe_content": "chapter body should not appear",
    }

    monkeypatch.setattr(runner, "_check_provider", lambda: None)
    monkeypatch.setattr(runner, "call", lambda *args, **kwargs: {"success": True})
    monkeypatch.setattr(runner, "_create_novel", lambda: None)
    monkeypatch.setattr(runner, "_create_characters", lambda: None)
    monkeypatch.setattr(runner, "_save_outlines", lambda: None)
    monkeypatch.setattr(runner, "_start_generation", lambda: None)

    def fail_at_breakpoint(_chapter_number):
        raise RuntimeError("chapter 2 timed out without manuscript content")

    monkeypatch.setattr(runner, "_cancel_after_chapter", fail_at_breakpoint)

    with pytest.raises(RuntimeError):
        runner.run()

    payload = json.loads(report.read_text(encoding="utf-8"))
    rendered = json.dumps(payload, ensure_ascii=False)
    assert payload["completed"] is False
    assert payload["llm_calls"] is True
    assert payload["content_included"] is False
    assert payload["chapter_timeout_seconds"] == 900
    assert payload["wait_timeout_seconds"] == 1200
    assert payload["error_type"] == "RuntimeError"
    assert payload["last_status"]["failed_chapter_numbers"] == [2]
    assert "chapter body should not appear" not in rendered
    assert "LLM_API_KEY" not in rendered


def test_live_drill_report_sections_separate_runtime_quality_semantic_and_manual_actions():
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        4,
        1000,
        breakpoint_chapters=[2],
        export_formats=["json"],
        chapter_timeout_seconds=1200,
    )
    runner.last_status = {
        "status": "running",
        "completed_chapters": 1,
        "failed_chapters": 1,
        "completed_chapter_numbers": [1],
        "failed_chapter_numbers": [2],
        "unsafe_content": "chapter body should not appear",
    }
    runner.status_poll_count = 5
    runner.chapter_observations = {
        1: {
            "chapter_number": 1,
            "outcome": "completed",
            "observed_at": "2026-05-12T00:00:00+00:00",
            "elapsed_seconds": 90.0,
        },
        2: {
            "chapter_number": 2,
            "outcome": "failed",
            "observed_at": "2026-05-12T00:10:00+00:00",
            "elapsed_seconds": 700.0,
        },
    }
    readiness = {
        "passed": False,
        "score": 74,
        "issues": [
            {"severity": "warning", "code": "short_chapter"},
            {"severity": "blocker", "code": "missing_chapter"},
        ],
    }
    semantic_health = {
        "checked": True,
        "status": "degraded",
        "semantic_search_ready": False,
        "degraded_to_keyword": True,
        "total_vectors": 38120,
        "runtime_model_status": "not_checked",
        "degrade_reason": "embedding model has not been runtime-checked",
        "operator_action": "Install compatible optional dependencies.",
    }

    result = runner._result_payload(
        completed=False,
        readiness=readiness,
        semantic_health=semantic_health,
    )
    rendered = json.dumps(result, ensure_ascii=False)
    sections = result["report_sections"]
    action_codes = {action["code"] for action in result["manual_actions"]}

    assert sections["provider_latency"]["status"] == "failed_chapters_observed"
    assert sections["provider_latency"]["failed_chapter_numbers"] == [2]
    assert sections["content_quality"]["status"] == "blocked"
    assert sections["content_quality"]["issue_counts"]["blocker"] == 1
    assert sections["semantic_dependency_health"]["status"] == "degraded"
    assert sections["manual_intervention"]["required"] is True
    assert result["live_retry_decision"]["recommended"] is True
    assert "retry_failed_chapters" in action_codes
    assert "review_publish_readiness" in action_codes
    assert "repair_semantic_retrieval_dependencies" in action_codes
    assert "chapter body should not appear" not in rendered


def test_live_drill_collects_semantic_dependency_health_metadata_only(monkeypatch):
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        2,
        1000,
    )
    captured = {}

    def fake_call(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["kwargs"] = kwargs
        return {
            "data": {
                "total_vectors": 38120,
                "semantic_search_ready": False,
                "degraded_to_keyword": True,
                "degrade_reason": "embedding model has not been runtime-checked",
                "runtime": {
                    "model_status": "not_checked",
                    "operator_action": "Install compatible optional dependencies.",
                },
            }
        }

    monkeypatch.setattr(runner, "call", fake_call)

    result = runner._semantic_dependency_health()

    assert captured["method"] == "GET"
    assert captured["path"] == "/references/vector-index-stats?check_model=false"
    assert captured["kwargs"]["expect_success"] is False
    assert result["checked"] is True
    assert result["status"] == "degraded"
    assert result["total_vectors"] == 38120
    assert result["runtime_model_status"] == "not_checked"


def test_live_drill_report_writes_ascii_safe_status_metadata(tmp_path):
    report = tmp_path / "status-report.json"
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        2,
        1000,
        report_output=str(report),
    )
    runner.last_status = {
        "status": "completed",
        "completed_chapters": 2,
        "failed_chapters": 0,
        "recovery_hint": "存在断点，可作为恢复保险。",
        "unsafe_content": "chapter body should not appear",
    }

    runner._write_report(runner._result_payload(completed=True))
    raw = report.read_text(encoding="utf-8")
    payload = json.loads(raw)

    assert "\\u5b58\\u5728\\u65ad\\u70b9" in raw
    assert payload["last_status"]["recovery_hint"] == "存在断点，可作为恢复保险。"
    assert "unsafe_content" not in payload["last_status"]
    assert "chapter body should not appear" not in raw


def test_live_drill_start_generation_sends_chapter_timeout(monkeypatch):
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        3,
        1000,
        chapter_timeout_seconds=1200,
        long_serial_mode=True,
    )
    runner.novel_id = "novel-timeout"
    captured = {}

    def fake_call(method, path, *, data=None, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["data"] = data
        return {"data": {"task_id": "task-timeout"}}

    monkeypatch.setattr(runner, "call", fake_call)

    runner._start_generation()

    assert runner.task_id == "task-timeout"
    assert captured["method"] == "POST"
    assert captured["path"] == "/generator/start"
    assert captured["data"]["chapter_timeout_seconds"] == 1200
    assert captured["data"]["long_serial_mode"] is True


def test_live_drill_publish_readiness_uses_backend_api(monkeypatch):
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        3,
        1000,
    )
    runner.novel_id = "novel-ready"
    captured = {}

    def fake_call(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["kwargs"] = kwargs
        return {
            "data": {
                "passed": True,
                "score": 92,
                "issues": [],
            }
        }

    monkeypatch.setattr(runner, "call", fake_call)

    result = runner._run_publish_readiness()
    parsed = urlsplit(captured["path"])
    params = parse_qs(parsed.query)

    assert result["passed"] is True
    assert captured["method"] == "GET"
    assert parsed.path == "/novels/novel-ready/publish-readiness"
    assert params["min_progress_pct"] == ["100.0"]
    assert params["min_overall_health"] == ["40.0"]
    assert params["min_chapter_word_ratio"] == ["0.25"]
    assert params["max_avg_slop_score"] == ["30.0"]
    assert params["max_chapter_slop_score"] == ["30.0"]
    assert params["require_self_checks"] == ["false"]


def test_live_drill_wait_budget_and_chapter_observations_are_metadata_only():
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        6,
        1000,
        chapter_timeout_seconds=1200,
    )
    runner.generation_started_monotonic = 100.0
    monkey_status = {
        "status": "running",
        "completed_chapters": 2,
        "failed_chapters": 1,
        "completed_chapter_numbers": [1, 2],
        "failed_chapter_numbers": [3],
        "unsafe_content": "chapter body should not appear",
    }

    runner._observe_status(monkey_status)
    first_elapsed = runner.chapter_observations[1]["elapsed_seconds"]
    runner._observe_status(monkey_status)
    result = runner._result_payload(completed=False)
    rendered = json.dumps(result, ensure_ascii=False)

    assert runner._wait_budget_seconds(2) == 2700
    assert result["status_poll_count"] == 2
    assert [item["chapter_number"] for item in result["chapter_observations"]] == [1, 2, 3]
    assert result["chapter_observations"][0]["outcome"] == "completed"
    assert result["chapter_observations"][0]["elapsed_seconds"] == first_elapsed
    assert result["chapter_observations"][2]["outcome"] == "failed"
    assert "chapter body should not appear" not in rendered
