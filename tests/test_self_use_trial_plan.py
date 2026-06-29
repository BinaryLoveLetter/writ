import pytest

from scripts.self_use_trial_plan import build_plan, command_for_plan, main, render_plan


def test_self_use_trial_plan_builds_small_metadata_plan():
    plan = build_plan(
        profile="small",
        chapters=3,
        chapter_length=1000,
        breakpoint_chapters=[1],
        export_formats=["json", "txt"],
        report_output=None,
    )

    assert plan.chapters == 3
    assert plan.chapter_length == 1000
    assert plan.breakpoint_chapters == [1]
    assert plan.export_formats == ["json", "txt"]
    assert plan.token_budget["estimated_total_tokens"] == 7800
    assert ".tmp" in str(plan.report_output)


def test_self_use_trial_plan_renders_dry_run_and_live_commands():
    plan = build_plan(
        chapters=3,
        chapter_length=1000,
        breakpoint_chapters=[1],
        export_formats=["json", "txt"],
    )

    dry_run_command = command_for_plan(plan, dry_run=True)
    live_command = command_for_plan(plan, dry_run=False)
    rendered = render_plan(plan)

    assert "--dry-run" in dry_run_command
    assert "--dry-run" not in live_command
    assert "scripts\\live_minimax_e2e_check.py" in rendered
    assert "scripts\\self_use_trial_report_check.py" in rendered
    assert "预计 total tokens" in rendered


def test_self_use_trial_plan_blocks_over_budget_without_allow_large():
    with pytest.raises(ValueError):
        build_plan(
            chapters=6,
            chapter_length=1000,
            max_chapters=5,
        )

    with pytest.raises(ValueError):
        build_plan(
            chapters=5,
            chapter_length=3000,
            max_estimated_tokens=30000,
        )


def test_self_use_trial_plan_allows_explicit_large_plan():
    plan = build_plan(
        chapters=6,
        chapter_length=1000,
        max_chapters=5,
        allow_large=True,
    )

    assert plan.chapters == 6


def test_self_use_trial_plan_cli_writes_markdown_without_secret_shape(tmp_path):
    output = tmp_path / "plan.md"

    assert main(["--chapters", "3", "--chapter-length", "1000", "--output", str(output)]) == 0

    text = output.read_text(encoding="utf-8")
    assert "自用真实写作小样本执行计划" in text
    assert "sk-" not in text
    assert "Bearer " not in text
    assert "--dry-run" in text


def test_self_use_trial_plan_rejects_unknown_export_format():
    with pytest.raises(ValueError):
        main(["--export-formats", "json,epub"])
