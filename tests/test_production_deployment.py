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
        host="127.0.0.1",
        log_level="info",
        forwarded_allow_ips="*",
        skip_frontend=True,
        skip_recovery=True,
        skip_tests=True,
        skip_smoke=False,
    )
    names = [step.name for step in steps]

    assert names == ["production-config", "smoke"]
    assert "--port" in steps[-1].command
    assert "8811" in steps[-1].command


def test_production_preflight_smoke_includes_env_parameters():
    from scripts.production_preflight import build_preflight_steps

    steps = build_preflight_steps(
        port=8022,
        host="0.0.0.0",
        log_level="debug",
        forwarded_allow_ips="127.0.0.1,10.0.0.1",
        skip_frontend=True,
        skip_recovery=True,
        skip_tests=True,
        skip_smoke=False,
    )
    command = steps[-1].command

    assert "--host" in command
    assert "0.0.0.0" in command
    assert "--log-level" in command
    assert "debug" in command
    assert "--forwarded-allow-ips" in command
    assert "127.0.0.1,10.0.0.1" in command


def test_smoke_check_passes_forwarded_allow_ips_without_glob_expansion():
    from scripts import smoke_check

    command = smoke_check._build_uvicorn_command(
        python="python",
        host="127.0.0.1",
        port=8795,
        log_level="warning",
        forwarded_allow_ips="*",
    )

    assert "--forwarded-allow-ips" not in command
    assert "--forwarded-allow-ips=*" in command
    assert "*" not in command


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


def test_start_production_rejects_invalid_port(monkeypatch, capsys):
    from scripts import start_production

    monkeypatch.setenv("PORT", "70000")
    monkeypatch.setattr(start_production.uvicorn, "run", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("should not run")))

    code = start_production.main()
    err = capsys.readouterr().err

    assert code == 2
    assert "Invalid start_production configuration" in err


def test_start_production_normalizes_forwarded_allow_ips(monkeypatch):
    from scripts import start_production

    captured = {}

    def fake_run(*args, **kwargs):
        captured.update(kwargs)

    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", " 127.0.0.1, 10.0.0.1 ,, ")
    monkeypatch.setattr(start_production.uvicorn, "run", fake_run)

    code = start_production.main()

    assert code == 0
    assert captured["host"] == "127.0.0.1"
    assert captured["port"] == 9000
    assert captured["log_level"] == "debug"
    assert captured["forwarded_allow_ips"] == "127.0.0.1,10.0.0.1"


def test_start_production_rejects_invalid_log_level(monkeypatch, capsys):
    from scripts import start_production

    monkeypatch.setenv("LOG_LEVEL", "verbose")
    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setattr(start_production.uvicorn, "run", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("should not run")))

    code = start_production.main()
    err = capsys.readouterr().err

    assert code == 2
    assert "unsupported log level" in err
