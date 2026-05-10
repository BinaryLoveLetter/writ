import json

import pytest

from scripts.live_minimax_e2e_check import (
    LiveE2E,
    parse_export_formats,
    parse_int_csv,
    resolve_breakpoints,
)


def test_parse_live_drill_options():
    assert parse_int_csv("1, 3,5") == [1, 3, 5]
    assert parse_export_formats("json,txt,markdown") == ["json", "txt", "markdown"]
    assert resolve_breakpoints(5, 3, []) == [1, 2, 3]
    assert resolve_breakpoints(5, 3, [0, 2, 2, 4, 5]) == [2, 4]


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
    )

    result = runner.run()
    payload = json.loads(report.read_text(encoding="utf-8"))

    assert result["dry_run"] is True
    assert result["llm_calls"] is False
    assert result["breakpoint_chapters"] == [1, 3]
    assert payload["export_formats"] == ["json", "txt"]
    assert "LLM_API_KEY" not in report.read_text(encoding="utf-8")
    assert "content" not in payload
