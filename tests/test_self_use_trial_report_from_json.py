import json
from pathlib import Path

import pytest

from scripts.self_use_trial_report_check import check_report_text
from scripts.self_use_trial_report_from_json import (
    load_json_report,
    main,
    render_markdown_report,
    validate_json_report,
)


def sample_report(**overrides):
    data = {
        "dry_run": False,
        "completed": True,
        "generated_at": "2026-06-19T08:00:00+00:00",
        "profile": "small",
        "root_url": "http://127.0.0.1:8000",
        "novel_id": "novel-test-1",
        "task_id": "task-test-1",
        "chapters": 3,
        "chapter_length": 1000,
        "breakpoint_chapters": [1],
        "resume_count": 1,
        "export_formats": ["json", "txt"],
        "exports": {
            "json": {"total_chapters": 3, "total_words": 3100},
            "txt": {"content_chars": 5200, "format": "txt"},
        },
        "readiness_score": 88,
        "last_status": {
            "status": "completed",
            "completed_chapters": 3,
            "failed_chapters": 0,
            "has_checkpoint": False,
        },
        "status_poll_count": 9,
        "report_sections": {
            "content_quality": {
                "status": "passed",
                "score": 88,
                "issue_counts": {"blocker": 0, "warning": 1, "info": 0},
            }
        },
        "manual_actions": [],
        "llm_calls": True,
        "content_included": False,
    }
    data.update(overrides)
    return data


def test_report_from_json_renders_metadata_only_markdown():
    rendered = render_markdown_report(sample_report())

    assert "自用真实写作小样本验收报告" in rendered
    assert "| 真实 LLM 调用 | true |" in rendered
    assert "| 正文是否写入本报告 | false |" in rendered
    assert "novel-test-1" in rendered
    assert "5200" in rendered
    assert check_report_text(rendered) == []


def test_report_from_json_renders_dry_run_as_non_live_call():
    rendered = render_markdown_report(
        sample_report(
            dry_run=True,
            completed=None,
            novel_id="",
            llm_calls=False,
            last_status={},
            exports={},
        )
    )

    assert "dry-run 已生成计划" in rendered
    assert "| 真实 LLM 调用 | false |" in rendered
    assert check_report_text(rendered) == []


def test_report_from_json_rejects_content_included_true():
    with pytest.raises(ValueError, match="content_included=true"):
        validate_json_report(sample_report(content_included=True))


def test_report_from_json_rejects_forbidden_payload_keys():
    with pytest.raises(ValueError, match="禁止字段"):
        validate_json_report(sample_report(raw_response="full provider response"))


def test_report_from_json_rejects_private_output_paths():
    with pytest.raises(ValueError, match="禁止字段"):
        validate_json_report(sample_report(note="exports/real-novel.txt"))


def test_report_from_json_cli_writes_checked_markdown(tmp_path):
    source = tmp_path / "trial.json"
    output = tmp_path / "trial.md"
    source.write_text(json.dumps(sample_report()), encoding="utf-8")

    assert main([str(source), "--output", str(output)]) == 0

    text = output.read_text(encoding="utf-8")
    assert "novel-test-1" in text
    assert check_report_text(text) == []


def test_report_from_json_load_requires_object(tmp_path):
    source = tmp_path / "trial.json"
    source.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="根节点必须是对象"):
        load_json_report(source)
