import json

from scripts.production_config_check import (
    BLOCKER,
    INFO,
    PASS,
    WARN,
    format_json,
    format_text,
    run_checks,
    summarize,
)


def test_production_config_check_blocks_missing_required_env(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")

    results = run_checks(tmp_path, env={}, profile="production")
    summary = summarize(results)
    by_id = {item.id: item for item in results}

    assert summary["ok"] is False
    assert by_id["auth.auth_token"].status == BLOCKER
    assert by_id["llm.api_key"].status == BLOCKER
    assert by_id["llm.model"].status == BLOCKER
    assert by_id["mode.local_dev_note"].status == INFO


def test_production_config_check_self_use_allows_missing_remote_exposure_env(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    key_name = "LLM_" + "API_KEY"
    fake_secret = "configured-" + "sensitive-value-that-must-not-leak"
    (tmp_path / ".env.local").write_text(
        f"{key_name}={fake_secret}\n"
        "LLM_PROVIDER=minimax\n"
        "LLM_MODEL=MiniMax-M2.7\n"
        "LLM_BASE_URL=https://api.minimaxi.com/v1\n",
        encoding="utf-8",
    )
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    for name in [
        "publish_readiness_check.py",
        "publish_calibration_report.py",
        "phase10_delivery_report.py",
        "live_minimax_e2e_check.py",
        "failure_recovery_drill.py",
        "smoke_check.py",
    ]:
        (scripts / name).write_text("", encoding="utf-8")
    dist = tmp_path / "web" / "frontend" / "dist"
    dist.mkdir(parents=True)
    for name in ["index.html", "manifest.webmanifest", "sw.js"]:
        (dist / name).write_text("", encoding="utf-8")

    results = run_checks(tmp_path, env={})
    by_id = {item.id: item for item in results}

    assert by_id["auth.auth_token"].status == INFO
    assert by_id["auth.admin_token"].status == INFO
    assert by_id["web.cors_origins"].status == INFO
    assert by_id["database.db_dir"].status == INFO
    assert all(item.status != BLOCKER for item in results)


def test_production_config_check_redacts_secret_values(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    key_name = "LLM_" + "API_KEY"
    fake_secret = "configured-" + "sensitive-value-that-must-not-leak"
    (tmp_path / ".env.local").write_text(
        f"{key_name}={fake_secret}\n"
        "LLM_PROVIDER=minimax\n"
        "LLM_MODEL=MiniMax-M2.7\n"
        "LLM_BASE_URL=https://api.minimaxi.com/v1\n",
        encoding="utf-8",
    )
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")
    (tmp_path / "scripts" / "smoke_check.py").write_text("", encoding="utf-8")
    dist = tmp_path / "web" / "frontend" / "dist"
    dist.mkdir(parents=True)
    for name in ["index.html", "manifest.webmanifest", "sw.js"]:
        (dist / name).write_text("", encoding="utf-8")

    results = run_checks(
        tmp_path,
        env={
            "AUTH_TOKEN": "a" * 32,
            "ADMIN_TOKEN": "b" * 32,
            "ALLOWED_ORIGINS": "https://writer.example.com",
            "DB_DIR": str(tmp_path / "prod-data"),
        },
        profile="production",
    )
    payload = format_json(results, profile="production")
    summary = json.loads(payload)["summary"]

    assert fake_secret not in payload
    assert summary["blockers"] == 0
    assert any(item.id == "llm.api_key" and item.status == PASS for item in results)
    assert any(item.id == "release.calibration_report_cli" for item in results)


def test_production_config_check_warns_on_local_cors_and_shared_admin_token(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")

    results = run_checks(
        tmp_path,
        env={
            "AUTH_TOKEN": "same-token-value-with-enough-length",
            "ADMIN_TOKEN": "same-token-value-with-enough-length",
            "ALLOWED_ORIGINS": "http://localhost:3000",
            "LLM_API_KEY": "configured-test-key",
            "LLM_PROVIDER": "minimax",
            "LLM_MODEL": "MiniMax-M2.7",
            "LLM_BASE_URL": "https://api.minimaxi.com/v1",
        },
        profile="production",
    )

    by_id = {item.id: item for item in results}
    assert by_id["auth.admin_token_distinct"].status == WARN
    assert by_id["web.cors_local_only"].status == WARN


def test_production_config_check_warns_when_db_dir_is_inside_repo(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    for name in [
        "publish_readiness_check.py",
        "publish_calibration_report.py",
        "phase10_delivery_report.py",
        "live_minimax_e2e_check.py",
        "failure_recovery_drill.py",
        "smoke_check.py",
    ]:
        (scripts / name).write_text("", encoding="utf-8")
    (tmp_path / "MANUAL_ACTIONS.md").write_text("", encoding="utf-8")

    results = run_checks(
        tmp_path,
        env={
            "AUTH_TOKEN": "a" * 32,
            "ADMIN_TOKEN": "b" * 32,
            "ALLOWED_ORIGINS": "https://writer.example.com",
            "LLM_API_KEY": "configured-test-key",
            "LLM_PROVIDER": "minimax",
            "LLM_MODEL": "MiniMax-M2.7",
            "LLM_BASE_URL": "https://api.minimaxi.com/v1",
            "DB_DIR": str(tmp_path / "prod-data"),
        },
        profile="production",
    )

    by_id = {item.id: item for item in results}
    assert by_id["database.db_dir_inside_repo"].status == WARN


def test_production_config_check_reports_web_deployment_docs(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    for name in [
        "publish_readiness_check.py",
        "publish_calibration_report.py",
        "phase10_delivery_report.py",
        "live_minimax_e2e_check.py",
        "failure_recovery_drill.py",
        "smoke_check.py",
    ]:
        (scripts / name).write_text("", encoding="utf-8")
    (tmp_path / "MANUAL_ACTIONS.md").write_text("", encoding="utf-8")
    (tmp_path / "WEB_DEPLOYMENT_RUNBOOK.md").write_text("runbook", encoding="utf-8")
    (tmp_path / "RELEASE_BASELINE.md").write_text("baseline", encoding="utf-8")
    (tmp_path / ".env.production.example").write_text("LLM_API_KEY=replace-with-provider-secret\n", encoding="utf-8")
    (tmp_path / "Dockerfile").write_text("FROM python:3.11-slim\n", encoding="utf-8")
    (tmp_path / "scripts" / "start_production.py").write_text("", encoding="utf-8")
    (tmp_path / "scripts" / "production_preflight.py").write_text("", encoding="utf-8")
    deploy = tmp_path / "deploy"
    deploy.mkdir()
    (deploy / "nginx-writ.example.conf").write_text("server {}", encoding="utf-8")

    results = run_checks(
        tmp_path,
        env={
            "AUTH_TOKEN": "a" * 32,
            "ADMIN_TOKEN": "b" * 32,
            "ALLOWED_ORIGINS": "https://writer.example.com",
            "LLM_API_KEY": "configured-test-key",
            "LLM_PROVIDER": "minimax",
            "LLM_MODEL": "MiniMax-M2.7",
            "LLM_BASE_URL": "https://api.minimaxi.com/v1",
            "DB_DIR": str(tmp_path.parent / "prod-data"),
        },
        profile="production",
    )

    by_id = {item.id: item for item in results}
    assert by_id["release.web_runbook"].status == PASS
    assert by_id["release.release_baseline"].status == PASS
    assert by_id["release.phase10_delivery_report"].status == PASS
    assert by_id["release.failure_recovery_drill"].status == PASS
    assert by_id["release.env_template"].status == PASS
    assert by_id["release.dockerfile"].status == PASS
    assert by_id["release.production_start"].status == PASS
    assert by_id["release.production_preflight"].status == PASS
    assert by_id["release.nginx_example"].status == PASS


def test_production_config_check_text_groups_by_severity(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")

    output = format_text(run_checks(tmp_path, env={}, profile="production"), profile="production")

    assert "Blockers:" in output
    assert "Warnings:" in output
    assert "Info:" in output
    lines = output.splitlines()
    assert lines.index("Blockers:") < lines.index("Warnings:") < lines.index("Info:")
    assert "Info:" in lines[1]
