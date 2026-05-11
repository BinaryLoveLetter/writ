import json

from scripts.failure_recovery_drill import main, run_recovery_drill


def test_failure_recovery_drill_writes_metadata_only_report(tmp_path):
    workspace = tmp_path / "workspace"
    report = tmp_path / "recovery-report.json"

    result = run_recovery_drill(workspace=workspace, output=report, keep_data=True)
    payload = json.loads(report.read_text(encoding="utf-8"))
    rendered = report.read_text(encoding="utf-8")

    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["generation"]["is_stale"] is True
    assert result["generation"]["has_checkpoint"] is True
    assert result["generation"]["is_resumable"] is True
    assert result["revision_batch"]["recoverable_before"] is True
    assert result["revision_batch"]["recovered"] is True
    assert result["revision_batch"]["status_after"] == "pending"
    assert result["revision_batch"]["item_statuses_after"] == ["pending"]
    assert result["revision_batch"]["lease_after"]["leased"] is False
    assert result["failed_chapter_retry"]["resumed_from_chapter"] == 2
    assert result["failed_chapter_retry"]["initial_completed_chapters"] == [1]
    assert result["failed_chapter_retry"]["initial_failed_chapters"] == [2]
    assert result["failed_chapter_retry"]["attempted_chapters"] == [2, 3]
    assert result["failed_chapter_retry"]["completed_chapter_numbers"] == [1, 2, 3]
    assert result["failed_chapter_retry"]["failed_chapter_numbers"] == []
    assert result["failed_chapter_retry"]["failure_cleared"] is True
    assert result["failed_chapter_retry"]["checkpoint_removed_after_success"] is True
    assert result["failed_chapter_retry"]["content_included"] is False
    assert result["monitor"]["stale_tasks"] >= 1
    assert result["monitor"]["recoverable_tasks"] >= 1
    assert result["events"]["has_more"] is True
    assert payload["safeguards"]["metadata_only"] is True
    assert "LLM_API_KEY" not in rendered
    assert "APIKey" not in rendered
    assert "这段正文只存在于临时数据库" not in rendered
    assert "retry batch revised content" not in rendered


def test_failure_recovery_drill_cli_runs(tmp_path):
    workspace = tmp_path / "cli-workspace"
    report = tmp_path / "cli-report.json"

    assert main(["--workspace", str(workspace), "--output", str(report), "--keep-data"]) == 0

    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["drill"] == "failure_recovery"
    assert payload["safeguards"]["uses_isolated_database"] is True
