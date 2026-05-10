import json

from scripts.production_config_check import BLOCKER, PASS, WARN, format_json, run_checks, summarize


def test_production_config_check_blocks_missing_required_env(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")

    results = run_checks(tmp_path, env={})
    summary = summarize(results)
    by_id = {item.id: item for item in results}

    assert summary["ok"] is False
    assert by_id["auth.auth_token"].status == BLOCKER
    assert by_id["llm.api_key"].status == BLOCKER
    assert by_id["llm.model"].status == BLOCKER


def test_production_config_check_redacts_secret_values(tmp_path):
    (tmp_path / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    (tmp_path / ".env.local").write_text(
        "LLM_API_KEY=configured-sensitive-value-that-must-not-leak\n"
        "LLM_PROVIDER=minimax\n"
        "LLM_MODEL=MiniMax-M2.7\n"
        "LLM_BASE_URL=https://api.minimaxi.com/v1\n",
        encoding="utf-8",
    )
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "publish_readiness_check.py").write_text("", encoding="utf-8")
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
    )
    payload = format_json(results)
    summary = json.loads(payload)["summary"]

    assert "configured-sensitive-value-that-must-not-leak" not in payload
    assert summary["blockers"] == 0
    assert any(item.id == "llm.api_key" and item.status == PASS for item in results)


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
    )

    by_id = {item.id: item for item in results}
    assert by_id["auth.admin_token_distinct"].status == WARN
    assert by_id["web.cors_local_only"].status == WARN
