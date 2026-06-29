from pathlib import Path

import json

from scripts.self_use_audit import check_required_flags, build_report, main


def test_self_use_audit_detects_venv_python_exe_command():
    content = (
        r".venv\Scripts\python.exe "
        'scripts\\smoke_check.py --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"'
    )
    results = check_required_flags(content, "smoke_check.py", "RELEASE_BASELINE.md")

    assert len(results) == 1
    assert results[0].status == "PASS"
    assert "matched command" in results[0].details


def test_self_use_audit_strict_mode_blocks_missing_required_command(tmp_path: Path):
    root = tmp_path
    doc = root / "RELEASE_BASELINE.md"
    doc.write_text("本地验证基线说明（暂未包含 smoke_check 命令示例）", encoding="utf-8")

    (root / "scripts").mkdir(exist_ok=True)
    (root / "web").mkdir(exist_ok=True)
    (root / "web" / "frontend").mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)

    report = build_report(root, [doc.name], [], strict=True)
    item = next(
        item
        for item in report["checks"]
        if item["name"] == f"{doc.name}:smoke_check.py:required_flags"
    )
    assert item["status"] == "FAIL"
    assert "strict mode" in item["details"]


def test_self_use_audit_flags_mismatch_fails():
    content = (
        r"python scripts\smoke_check.py --host 127.0.0.1 "
        r'--log-level debug --forwarded-allow-ips "*"'
    )
    results = check_required_flags(content, "smoke_check.py", "SELF_USE_ACCEPTANCE.md")

    assert len(results) == 1
    assert results[0].status == "FAIL"
    assert "--log-level=info" in results[0].details


def test_self_use_audit_accepts_equals_form_for_flags():
    content = (
        "python scripts\\smoke_check.py --host=127.0.0.1 "
        '--log-level="info" --forwarded-allow-ips="*"'
    )
    results = check_required_flags(content, "smoke_check.py", "SELF_USE_ACCEPTANCE.md")

    assert len(results) == 1
    assert results[0].status == "PASS"
    assert "matched command" in results[0].details


def test_self_use_audit_accepts_equals_form_in_markdown_table_cell():
    content = (
        "| Smoke check | `python scripts/smoke_check.py --port 8795 --wait-seconds 90 "
        '--host=127.0.0.1 --log-level=info --forwarded-allow-ips="*" ` | No | `/health`, `/api`, and built frontend pass |'
    )
    results = check_required_flags(content, "smoke_check.py", "PRODUCTION_CHECKLIST.md")

    assert len(results) == 1
    assert results[0].status == "PASS"
    assert "matched command" in results[0].details


def test_self_use_audit_cli_writes_json_report(tmp_path: Path):
    # 基于临时仓库路径，避免污染真实项目状态
    (tmp_path / "scripts").mkdir()
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "frontend").mkdir(parents=True)
    (tmp_path / "tests").mkdir()

    doc = tmp_path / "SELF_USE_ACCEPTANCE.md"
    doc.write_text(
        "python scripts/smoke_check.py --host 127.0.0.1 --log-level info --forwarded-allow-ips \"*\"",
        encoding="utf-8",
    )

    (tmp_path / "scripts" / "self_use_audit.py").write_text("", encoding="utf-8")
    json_path = tmp_path / "self_use_audit_report.json"
    code = main(
        [
            "--root",
            str(tmp_path),
            "--docs",
            str(doc.name),
            "--scripts",
            "scripts/self_use_audit.py",
            "--json-output",
            str(json_path),
        ]
    )

    assert code == 0
    assert json_path.exists()

    report = json.loads(json_path.read_text(encoding="utf-8"))
    assert "generated_at" in report
    assert report["checks"]
    assert report["summary"]["total"] == len(report["checks"])
    assert report["summary"]["pass_count"] == sum(1 for item in report["checks"] if item["status"] == "PASS")
