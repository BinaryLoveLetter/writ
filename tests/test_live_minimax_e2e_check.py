import json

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
    )

    result = runner.run()
    payload = json.loads(report.read_text(encoding="utf-8"))

    assert result["dry_run"] is True
    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["token_budget"]["estimated_total_tokens"] == 15600
    assert result["chapter_timeout_seconds"] == 1200
    assert result["breakpoint_chapters"] == [1, 3]
    assert payload["chapter_timeout_seconds"] == 1200
    assert payload["export_formats"] == ["json", "txt"]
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
    assert payload["error_type"] == "RuntimeError"
    assert payload["last_status"]["failed_chapter_numbers"] == [2]
    assert "chapter body should not appear" not in rendered
    assert "LLM_API_KEY" not in rendered


def test_live_drill_start_generation_sends_chapter_timeout(monkeypatch):
    runner = LiveE2E(
        "http://127.0.0.1:8000",
        3,
        1000,
        chapter_timeout_seconds=1200,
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
