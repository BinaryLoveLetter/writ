from fastapi.testclient import TestClient


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def test_health_check_reports_runtime_checks(tmp_path, monkeypatch):
    import web.database as db
    from web.main import app

    db_dir = tmp_path / "data"
    log_dir = tmp_path / "logs"
    monkeypatch.setenv("LOG_DIR", str(log_dir))
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()
    log_dir.mkdir(parents=True, exist_ok=True)

    with TestClient(app) as client:
        response = client.get("/health")

    payload = response.json()["data"]
    assert payload["secret_values_exposed"] is False
    assert "database_dir" in payload["checks"]
    assert payload["checks"]["database_dir"]["writable"] is True
    assert "frontend_dist" in payload["checks"]

    _reset_db_connection(db)


def test_production_preflight_builds_expected_steps():
    from scripts.production_preflight import build_preflight_steps

    steps = build_preflight_steps(
        port=8811,
        skip_frontend=True,
        skip_recovery=True,
        skip_tests=True,
        skip_smoke=False,
    )
    names = [step.name for step in steps]

    assert names == ["production-config", "smoke"]
    assert "--port" in steps[-1].command
    assert "8811" in steps[-1].command


def test_production_preflight_includes_failure_recovery_drill_by_default(monkeypatch):
    from scripts.production_preflight import build_preflight_steps

    monkeypatch.setenv("AUTH_TOKEN", "production-auth-token")
    monkeypatch.setenv("ADMIN_TOKEN", "production-admin-token")
    steps = build_preflight_steps(skip_frontend=True, skip_tests=False, skip_smoke=True)
    by_name = {step.name: step for step in steps}

    assert [step.name for step in steps] == ["production-config", "backend-tests", "failure-recovery-drill"]
    assert "--basetemp=.tmp/pytest_production_preflight" in by_name["backend-tests"].command
    assert "no:cacheprovider" in by_name["backend-tests"].command
    assert "AUTH_TOKEN" not in by_name["backend-tests"].env
    assert "ADMIN_TOKEN" not in by_name["backend-tests"].env
    assert "scripts/failure_recovery_drill.py" in by_name["failure-recovery-drill"].command
    assert ".tmp/production_failure_recovery_drill_report.json" in by_name["failure-recovery-drill"].command


def test_production_preflight_resolves_frontend_build_runner():
    from scripts.production_preflight import build_preflight_steps

    steps = build_preflight_steps(skip_tests=True, skip_recovery=True, skip_smoke=True)
    by_name = {step.name: step for step in steps}

    assert "frontend-build" in by_name
    assert "npm" in by_name["frontend-build"].command[0].lower()


def test_start_production_makes_repo_root_importable():
    import sys

    from scripts import start_production

    assert str(start_production.ROOT) in sys.path
