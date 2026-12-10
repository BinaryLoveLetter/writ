import json
import uuid


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def _setup_tmp_db(tmp_path, monkeypatch):
    import web.database as db

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()
    return db


def _insert_release_candidate(db, *, target_chapters=2, chapter_length=100):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "Phase 10 交付测试",
            "测试作者",
            "玄幻",
            "交付报告测试小说",
            target_chapters,
            chapter_length,
            "标准模式",
        ),
    )
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role, personality, speech_habits)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林测试", "protagonist", "沉稳坚韧", "我会去"),
    )
    chapter_contents = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？",
        "次日清晨，林测试潜入藏书阁，在落满灰尘的旧卷中找到一封密信。\n"
        "信上写着山门守卫的真实身份，也标出了地下水道的入口。\n"
        "他烧掉密信并离开书架，却听见屋顶传来弓弦绷紧的声音。\n"
        "窗外没有人，箭尖为什么正对着他的影子？",
    )
    for number in range(1, target_chapters + 1):
        content = chapter_contents[number - 1]
        db.execute_query(
            """INSERT INTO chapter_outlines
               (id, novel_id, chapter_number, title, outline)
               VALUES (?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), novel_id, number, f"第{number}章", "推进主线并留下钩子"),
        )
        db.execute_query(
            """INSERT INTO chapters
               (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), novel_id, number, f"第{number}章", content, len(content)),
        )
        db.execute_query(
            """INSERT INTO chapter_self_checks
               (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                str(uuid.uuid4()),
                novel_id,
                number,
                json.dumps({"overall_score": 85}, ensure_ascii=False),
                "good",
            ),
        )
    return novel_id, chapter_contents[0]


def _fake_release_root(tmp_path):
    root = tmp_path / "release-root"
    (root / "scripts").mkdir(parents=True)
    (root / "deploy").mkdir()
    (root / "web" / "frontend" / "dist").mkdir(parents=True)
    (root / ".gitignore").write_text(".env.local\ndata/\n.tmp/\n", encoding="utf-8")
    for name in [
        "publish_readiness_check.py",
        "publish_calibration_report.py",
        "phase10_delivery_report.py",
        "live_minimax_e2e_check.py",
        "failure_recovery_drill.py",
        "smoke_check.py",
        "start_production.py",
        "production_preflight.py",
    ]:
        (root / "scripts" / name).write_text("", encoding="utf-8")
    for name in ["index.html", "manifest.webmanifest", "sw.js"]:
        (root / "web" / "frontend" / "dist" / name).write_text("", encoding="utf-8")
    (root / "MANUAL_ACTIONS.md").write_text("", encoding="utf-8")
    (root / "WEB_DEPLOYMENT_RUNBOOK.md").write_text("", encoding="utf-8")
    (root / "RELEASE_BASELINE.md").write_text("", encoding="utf-8")
    (root / ".env.production.example").write_text("LLM_API_KEY=replace-with-provider-secret\n", encoding="utf-8")
    (root / "Dockerfile").write_text("FROM python:3.11-slim\n", encoding="utf-8")
    (root / "deploy" / "nginx-writ.example.conf").write_text("server {}\n", encoding="utf-8")
    prod_data = tmp_path / "prod-data"
    prod_data.mkdir()
    env = {
        "AUTH_TOKEN": "a" * 32,
        "ADMIN_TOKEN": "b" * 32,
        "ALLOWED_ORIGINS": "https://writer.example.com",
        "LLM_API_KEY": "configured-test-key",
        "LLM_PROVIDER": "minimax",
        "LLM_MODEL": "MiniMax-M2.7",
        "LLM_BASE_URL": "https://api.minimaxi.com/v1",
        "DB_DIR": str(prod_data),
    }
    return root, env


def test_phase10_delivery_report_summarizes_metadata_without_content_or_keys(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels
    from scripts.phase10_delivery_report import build_delivery_report, format_delivery_report

    novel_id, content = _insert_release_candidate(db)
    novels.create_publish_calibration(
        novel_id,
        novels.PublishCalibrationCreate(
            manual_verdict="pass",
            issue_tags=["人工抽样通过"],
            notes=f"只记录结论，不粘贴正文。{content}",
            reviewer="phase10-test",
        ),
    )
    live_report = tmp_path / "live_report.json"
    live_report.write_text(
        json.dumps(
            {
                "dry_run": False,
                "profile": "medium",
                "novel_id": novel_id,
                "task_id": "task_test",
                "chapters": 2,
                "chapter_length": 100,
                "resume_count": 2,
                "export_formats": ["json", "txt"],
                "exports": {"json": {"total_chapters": 2, "total_words": 500, "content": content}},
                "token_budget": {"estimated_total_tokens": 1234},
                "readiness_passed": True,
                "readiness_score": 92,
                "llm_calls": True,
                "content_included": False,
                "api_key": "sk" + "-cp-" + "should-never-appear",
                "chapter_content": content,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    root, env = _fake_release_root(tmp_path)

    report = build_delivery_report(
        novel_id=novel_id,
        live_report_path=live_report,
        root=root,
        production_env=env,
    )
    rendered = json.dumps(report, ensure_ascii=False) + format_delivery_report(report)

    assert report["content_included"] is False
    assert report["llm_calls"] is False
    assert report["status"]["blockers"] == 0
    assert report["live_trial"]["exports"]["json"]["total_chapters"] == 2
    assert report["publish_gate"]["calibration"]["total_records"] == 1
    assert "sk" + "-cp-" + "should-never-appear" not in rendered
    assert content not in rendered

    _reset_db_connection(db)


def test_phase10_delivery_report_flags_contentful_live_report(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from scripts.phase10_delivery_report import build_delivery_report

    novel_id, _content = _insert_release_candidate(db)
    live_report = tmp_path / "unsafe_live_report.json"
    live_report.write_text(
        json.dumps(
            {
                "novel_id": novel_id,
                "resume_count": 0,
                "readiness_passed": True,
                "content_included": True,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    report = build_delivery_report(
        novel_id=novel_id,
        live_report_path=live_report,
        include_production_check=False,
    )
    risk_codes = {item["code"] for item in report["risks"]}

    assert report["status"]["blockers"] >= 1
    assert "phase10.live_report_content" in risk_codes
    assert "phase10.resume_not_exercised" in risk_codes

    _reset_db_connection(db)
