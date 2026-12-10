import json
from pathlib import Path

from scripts.self_use_readiness_replay_check import main, validate_report


def _write_report(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_replay_check_valid_payload_passes(tmp_path: Path):
    payload = {
        "summary": {
            "total": 8,
            "pass_count": 8,
            "fail_count": 0,
            "strict_required_checks_count": 7,
        },
        "checks": [
            {"name": "required_files", "passed": True},
            {"name": "strict", "passed": True, "detail": "strict checks passed (7/7)"},
        ],
    }

    report = _write_report(tmp_path / "self_use_readiness_report.json", payload)
    assert main(["--report", str(report), "--strict"]) == 0


def test_replay_check_strict_missing_fails(tmp_path: Path):
    payload = {
        "summary": {
            "total": 8,
            "pass_count": 8,
            "fail_count": 0,
            "strict_required_checks_count": 7,
        },
        "checks": [
            {"name": "required_files", "passed": True},
        ],
    }

    report = _write_report(tmp_path / "self_use_readiness_report.json", payload)
    assert main(["--report", str(report), "--strict"]) == 1


def test_replay_check_strict_bad_detail_fails(tmp_path: Path):
    payload = {
        "summary": {
            "total": 8,
            "pass_count": 8,
            "fail_count": 0,
            "strict_required_checks_count": 7,
        },
        "checks": [
            {"name": "strict", "passed": True, "detail": "strict checks failed (0/7)"},
        ],
    }

    report = _write_report(tmp_path / "self_use_readiness_report.json", payload)
    assert main(["--report", str(report)]) == 1


def test_replay_check_invalid_summary_field_type_fails(tmp_path: Path):
    payload = {
        "summary": {
            "total": "8",
            "pass_count": 8,
            "fail_count": 0,
            "strict_required_checks_count": 7,
        },
        "checks": [],
    }

    report = _write_report(tmp_path / "self_use_readiness_report.json", payload)
    assert main(["--report", str(report)]) == 1


def test_replay_check_strict_count_mismatch_fails(tmp_path: Path):
    payload = {
        "summary": {
            "total": 8,
            "pass_count": 8,
            "fail_count": 0,
            "strict_required_checks_count": 7,
        },
        "checks": [
            {"name": "strict", "passed": True, "detail": "strict checks passed (6/7)"},
        ],
    }

    report = _write_report(tmp_path / "self_use_readiness_report.json", payload)
    assert main(["--report", str(report), "--strict"]) == 1


def test_replay_check_invalid_summary_or_checks_fails(tmp_path: Path):
    invalid_summary = _write_report(
        tmp_path / "invalid_summary.json",
        {"summary": [], "checks": []},
    )
    assert main(["--report", str(invalid_summary)]) == 1

    invalid_checks = _write_report(
        tmp_path / "invalid_checks.json",
        {
            "summary": {
                "total": 1,
                "pass_count": 1,
                "fail_count": 0,
                "strict_required_checks_count": 1,
            },
            "checks": {},
        },
    )
    assert main(["--report", str(invalid_checks)]) == 1


def test_validate_report_strict_flag_missing_strict_entry():
    payload = {
        "summary": {
            "total": 1,
            "pass_count": 1,
            "fail_count": 0,
            "strict_required_checks_count": 1,
        },
        "checks": [],
    }
    results = validate_report(payload, require_strict=True)
    assert any(not item.ok and item.name == "strict_entry" for item in results)


def test_replay_check_missing_file_fails():
    missing = Path("not-exist-self-use-readiness-report.json")
    assert not missing.exists()
    assert main(["--report", str(missing)]) == 1


def test_replay_check_invalid_json_fails(tmp_path: Path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid_json:", encoding="utf-8")
    assert main(["--report", str(path)]) == 1
