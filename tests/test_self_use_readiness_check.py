import subprocess
import json
from pathlib import Path

from scripts.self_use_readiness_check import (
    ReadinessCheck,
    check_audit_summary,
    check_dry_run_report,
    check_ignored_paths,
    check_report_conversion,
    check_report_template,
    check_required_files,
    check_trial_plan,
    render_results,
    run_checks,
)


def test_self_use_readiness_core_checks_pass_on_repo_root():
    results = run_checks()

    assert all(result.passed for result in results)


def test_self_use_readiness_required_files_detects_missing_root(tmp_path):
    result = check_required_files(tmp_path)

    assert result.passed is False
    assert "SELF_USE_ACCEPTANCE.md" in result.detail


def test_self_use_readiness_audit_summary_passes():
    result = check_audit_summary(Path.cwd())

    assert result.passed is True
    assert "passed" in result.detail


def test_self_use_readiness_report_template_passes():
    result = check_report_template(Path.cwd())

    assert result.passed is True


def test_self_use_readiness_trial_plan_keeps_dry_run_separate():
    result = check_trial_plan()

    assert result.passed is True
    assert "7800" in result.detail


def test_self_use_readiness_dry_run_report_is_metadata_only():
    result = check_dry_run_report(Path.cwd())

    assert result.passed is True


def test_self_use_readiness_report_conversion_is_metadata_only():
    result = check_report_conversion(Path.cwd())

    assert result.passed is True


def test_self_use_readiness_ignored_paths_uses_git_check_ignore(monkeypatch):
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = check_ignored_paths(Path.cwd())

    assert result.passed is True
    assert calls
    assert calls[0][:2] == ["git", "check-ignore"]


def test_self_use_readiness_main_writes_json_report(tmp_path: Path):
    # 使用真实仓库根做一次快速路径验证，避免构造不完整的最小工作区导致 false negative
    json_path = tmp_path / "self_use_readiness_report.json"
    from scripts import self_use_readiness_check as module

    result = module.main(["--json-output", str(json_path)])

    assert result == 0
    assert json_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["checks"]
    assert "generated_at" in payload


def test_self_use_readiness_main_no_json_option_skips_writing(tmp_path: Path):
    json_path = tmp_path / "self_use_readiness_report.json"

    from scripts import self_use_readiness_check as module

    result = module.main(
        [
            "--root",
            str(Path.cwd()),
            "--json-output",
            str(json_path),
            "--no-json",
        ]
    )

    assert result == 0
    assert not json_path.exists()


def test_self_use_readiness_json_report_contains_summary(tmp_path: Path):
    json_path = tmp_path / "self_use_readiness_report.json"
    from scripts import self_use_readiness_check as module

    result = module.main(["--json-output", str(json_path), "--root", str(Path.cwd())])
    assert result == 0
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    summary = payload["summary"]
    assert summary["total"] == len(payload["checks"])
    assert summary["pass_count"] + summary["fail_count"] == summary["total"]
    assert summary["strict_required_checks_count"] == module.STRICT_REQUIRED_CHECKS_COUNT


def test_self_use_readiness_strict_adds_strict_gate(monkeypatch):
    from scripts import self_use_readiness_check as module

    def fake_run_checks(root: Path):  # noqa: ARG001
        return [
            ReadinessCheck("required_files", True, "ok"),
            ReadinessCheck("report_template", True, "ok"),
            ReadinessCheck("audit_summary", True, "ok"),
            ReadinessCheck("trial_plan", True, "ok"),
            ReadinessCheck("dry_run_report", False, "dry run failed"),
            ReadinessCheck("report_conversion", True, "ok"),
            ReadinessCheck("ignored_paths", True, "ok"),
        ]

    monkeypatch.setattr(module, "run_checks", fake_run_checks)
    result = module.main(["--strict", "--root", str(Path.cwd()), "--no-json"])

    assert result == 1


def test_self_use_readiness_strict_pass_on_repo_root():
    from scripts import self_use_readiness_check as module

    result = module.main(["--strict", "--no-json"])
    assert result == 0


def test_self_use_readiness_strict_check_includes_counts():
    from scripts import self_use_readiness_check as module

    result = module.main(["--strict", "--no-json"])
    assert result == 0
    results = module.run_checks(Path.cwd())
    strict_check = module.validate_strict_checks(results)
    assert strict_check is not None
    rendered = module.render_results(results + [strict_check])
    expected_count = module.STRICT_REQUIRED_CHECKS_COUNT
    assert f"strict checks passed ({expected_count}/{expected_count})" in rendered


def test_self_use_readiness_strict_count_documented_consistently():
    from scripts import self_use_readiness_check as module

    expected_count = module.STRICT_REQUIRED_CHECKS_COUNT
    for path in (Path("SELF_USE_ACCEPTANCE.md"), Path("SELF_USE_RUNBOOK.md")):
        text = path.read_text(encoding="utf-8")
        assert f"strict checks passed ({expected_count}/{expected_count})" in text
        assert f"strict checks failed (x/{expected_count})" in text


def test_self_use_readiness_render_results_marks_failures():
    rendered = render_results(
        [
            ReadinessCheck("example", False, "broken")
        ]
    )

    assert "FAIL example: broken" in rendered
