import json
import subprocess
from pathlib import Path

from scripts.self_use_live_trial import (
    TrialConfig,
    build_live_command,
    main,
    validate_live_confirmation,
)


def make_config(tmp_path, **overrides):
    config = {
        "root_url": "http://127.0.0.1:8000",
        "chapters": 3,
        "chapter_length": 1000,
        "breakpoint_chapters": "1",
        "export_formats": "json,txt",
        "report_json": tmp_path / "trial.json",
        "report_markdown": tmp_path / "trial.md",
        "max_chapters": 5,
        "max_estimated_tokens": 30000,
        "max_failures": 1,
        "chapter_timeout_seconds": 600,
        "long_serial_mode": False,
        "skip_health_check": False,
        "execute_live": False,
        "confirm_live_cost": False,
    }
    config.update(overrides)
    return TrialConfig(**config)


def test_live_trial_command_defaults_to_dry_run(tmp_path):
    command = build_live_command(make_config(tmp_path))

    assert "--dry-run" in command
    assert "--chapters" in command
    assert "3" in command


def test_live_trial_command_omits_dry_run_only_when_live_requested(tmp_path):
    command = build_live_command(
        make_config(tmp_path, execute_live=True, confirm_live_cost=True)
    )

    assert "--dry-run" not in command


def test_live_trial_command_includes_long_serial_mode_when_requested(tmp_path):
    command = build_live_command(make_config(tmp_path, long_serial_mode=True))

    assert "--long-serial-mode" in command


def test_live_trial_command_includes_skip_health_check_when_requested(tmp_path):
    command = build_live_command(make_config(tmp_path, skip_health_check=True))

    assert "--skip-health-check" in command


def test_live_trial_requires_cost_confirmation(tmp_path):
    config = make_config(tmp_path, execute_live=True, confirm_live_cost=False)

    try:
        validate_live_confirmation(config)
    except ValueError as exc:
        assert "confirm-live-cost" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_live_trial_main_rejects_live_without_confirmation(capsys):
    assert main(["--execute-live"]) == 2

    assert "confirm-live-cost" in capsys.readouterr().err


def test_live_trial_main_runs_dry_run_and_converts_report(tmp_path, monkeypatch):
    json_path = tmp_path / "trial.json"
    markdown_path = tmp_path / "trial.md"
    real_run = subprocess.run

    def fake_run(command, **kwargs):
        if "live_minimax_e2e_check.py" not in str(command[1]):
            return real_run(command, **kwargs)
        assert "--dry-run" in command
        report_output = Path(command[command.index("--report-output") + 1])
        report_output.write_text(
            json.dumps(
                {
                    "dry_run": True,
                    "completed": None,
                    "generated_at": "2026-06-19T00:00:00+00:00",
                    "profile": "small",
                    "root_url": "http://127.0.0.1:8000",
                    "chapters": 3,
                    "chapter_length": 1000,
                    "breakpoint_chapters": [1],
                    "export_formats": ["json", "txt"],
                    "exports": {},
                    "last_status": {},
                    "report_sections": {
                        "content_quality": {
                            "status": "not_checked",
                            "score": None,
                            "issue_counts": {"blocker": 0, "warning": 0, "info": 0},
                        }
                    },
                    "manual_actions": [],
                    "llm_calls": False,
                    "content_included": False,
                }
            ),
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = main(
        [
            "--report-json",
            str(json_path),
            "--report-markdown",
            str(markdown_path),
        ]
    )

    assert result == 0
    assert markdown_path.is_file()
    assert "正文是否写入本报告 | false" in markdown_path.read_text(encoding="utf-8")
