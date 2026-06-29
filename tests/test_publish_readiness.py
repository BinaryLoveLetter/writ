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


def _insert_novel(db, *, target_chapters=2, chapter_length=100):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "发布门槛测试",
            "测试作者",
            "玄幻",
            "用于发布就绪检查的测试小说",
            target_chapters,
            chapter_length,
            "标准模式",
        ),
    )
    return novel_id


def _insert_character(db, novel_id):
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role, personality, speech_habits)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林测试", "protagonist", "沉稳坚韧", "我会去"),
    )


def _insert_chapter(db, novel_id, number, content):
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


def test_publish_readiness_passes_clean_complete_novel(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db)
    _insert_character(db, novel_id)
    content = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )

    assert result["passed"] is True
    assert result["summary"]["written_chapters"] == 2
    assert result["summary"]["blockers"] == 0

    _reset_db_connection(db)


def test_publish_readiness_blocks_incomplete_and_leaky_novel(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    bad_content = "以下是生成的内容：```json\n{\"chapter\": 1}\n```"
    _insert_chapter(db, novel_id, 1, bad_content)

    result = evaluate_novel_publish_readiness(novel_id)
    blocker_codes = {issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"}

    assert result["passed"] is False
    assert "progress.incomplete" in blocker_codes
    assert "chapters.missing_numbers" in blocker_codes
    assert "characters.none" in blocker_codes
    assert "chapter.audit.meta_info_leak" in blocker_codes

    _reset_db_connection(db)


def test_publish_readiness_treats_single_power_surge_as_warning(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.publish_readiness import ReadinessOptions, evaluate_novel_publish_readiness

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=100)
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role, personality, speech_habits, power_level)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "林枫", "protagonist", "沉稳坚韧", "我会去", "筑基期"),
    )
    content = (
        "林枫握紧剑柄，旧碑灵光涌入经脉，他的气息暴涨，却仍被阵法压回原地。\n"
        "顾青禾提醒他别急，赵砚在远处封住退路。林枫没有追求连续突破，只把灵光压入剑锋，"
        "用一次代价交换撕开阵眼，让众人看见试炼被篡改的证据。"
    )
    _insert_chapter(db, novel_id, 1, content)

    result = evaluate_novel_publish_readiness(
        novel_id,
        ReadinessOptions(require_self_checks=True),
    )
    issue_by_code = {issue["code"]: issue for issue in result["issues"]}

    assert "chapter.audit.ability_multi_jump" not in issue_by_code
    assert issue_by_code["chapter.audit.ability_sudden_jump"]["severity"] == "warning"
    assert "chapter.audit.ability_sudden_jump" not in {
        issue["code"] for issue in result["issues"] if issue["severity"] == "blocker"
    }

    _reset_db_connection(db)


def test_publish_readiness_threshold_description_reflects_options():
    from web.api.services.publish_readiness import ReadinessOptions, describe_readiness_thresholds

    description = describe_readiness_thresholds(
        ReadinessOptions(
            min_progress_pct=80,
            min_overall_health=75,
            min_chapter_word_ratio=0.8,
            max_avg_slop_score=6,
            max_chapter_slop_score=12,
            require_self_checks=True,
        )
    )
    thresholds = {item["name"]: item for item in description["thresholds"]}

    assert description["llm_calls"] is False
    assert thresholds["min_progress_pct"]["value"] == 80
    assert thresholds["min_overall_health"]["value"] == 75
    assert thresholds["min_chapter_word_ratio"]["value"] == 0.8
    assert thresholds["max_avg_slop_score"]["value"] == 6
    assert thresholds["max_chapter_slop_score"]["value"] == 12
    assert thresholds["require_self_checks"]["value"] is True
    assert thresholds["require_self_checks"]["severity"] == "blocker"
    assert description["scoring"]["pass_condition"] == "zero blockers"


def test_publish_readiness_cli_explains_thresholds_without_novel(capsys):
    from scripts.publish_readiness_check import main

    exit_code = main(["--explain-thresholds", "--min-progress", "90"])
    output = capsys.readouterr().out

    assert exit_code == 0
    assert "Publish readiness threshold guide" in output
    assert "min_progress_pct: 90.0" in output


def test_publish_readiness_api_returns_gate_result(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    content = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)

    response = novels.get_publish_readiness(novel_id, require_self_checks=True)

    assert response["success"] is True
    assert response["data"]["passed"] is True
    assert response["data"]["summary"]["written_chapters"] == 2

    _reset_db_connection(db)


def test_generation_readiness_combines_local_gates_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.generation_readiness import build_generation_readiness

    novel_id = _insert_novel(db, target_chapters=4, chapter_length=100)
    _insert_character(db, novel_id)
    manuscript_text = "真实姓名站在山门前，国家领导人四个字只用于触发发布复核。"
    db.execute_query(
        """INSERT INTO chapter_outlines
           (id, novel_id, chapter_number, title, outline)
           VALUES (?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "第1章", "推进主线"),
    )
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "第1章", manuscript_text, len(manuscript_text)),
    )

    result = build_generation_readiness(novel_id)
    payload = json.dumps(result, ensure_ascii=False)

    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["secret_values_exposed"] is False
    assert result["provider_preflight"]["status"] == "not_run"
    assert result["self_check"]["status"] == "action_required"
    assert result["publish_compliance"]["status"] in {"blocked", "review"}
    assert result["publish_compliance"]["qidian_issue_count"] >= 1
    assert "run_provider_preflight" in {action["type"] for action in result["actions"]}
    assert manuscript_text not in payload

    _reset_db_connection(db)


def test_generation_readiness_api_returns_metadata_only_payload(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=1, chapter_length=100)
    _insert_character(db, novel_id)
    content = "林测试站在山门前，夜风把衣角吹得猎猎作响。"
    _insert_chapter(db, novel_id, 1, content)

    response = novels.get_generation_readiness(
        novel_id,
        target_chapters=1200,
        chapter_length=2000,
        long_serial_mode=True,
    )
    payload = json.dumps(response, ensure_ascii=False)

    assert response["success"] is True
    assert response["data"]["provider_preflight"]["status"] == "not_run"
    assert response["data"]["llm_calls"] is False
    assert response["data"]["content_included"] is False
    assert response["data"]["run_strategy"]["mode"] == "mega_serial"
    assert response["data"]["run_strategy"]["first_run_chapters"] == 10
    assert response["data"]["run_strategy"]["batch_chapters"] == 30
    assert content not in payload

    _reset_db_connection(db)


def test_publish_calibration_record_and_report_omit_manuscript_content(tmp_path, monkeypatch, capsys):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from scripts.publish_calibration_report import main as calibration_report_main
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    content = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)

    response = novels.create_publish_calibration(
        novel_id,
        novels.PublishCalibrationCreate(
            manual_verdict="needs_edit",
            issue_tags=["节奏慢", "结尾钩子不足"],
            notes="需要补强第二章冲突，不粘贴正文。",
            reviewer="manual-check",
        ),
    )

    assert response["success"] is True
    assert response["data"]["manual_verdict"] == "needs_edit"
    assert response["data"]["readiness_score"] > 0
    assert all("evidence" not in issue for issue in response["data"]["readiness_snapshot"]["issues"])

    list_response = novels.get_publish_calibrations(novel_id)
    assert len(list_response["data"]) == 1
    assert list_response["data"][0]["issue_tags"] == ["节奏慢", "结尾钩子不足"]

    report_response = novels.get_publish_calibration_report(novel_id)
    assert report_response["data"]["content_included"] is False
    assert report_response["data"]["agreement"]["auto_pass_manual_needs_edit"] == 1
    assert report_response["data"]["threshold_advice"]

    exit_code = calibration_report_main(["--novel-id", novel_id, "--json"])
    output = capsys.readouterr().out
    report = json.loads(output)

    assert exit_code == 0
    assert report["content_included"] is False
    assert report["total_records"] == 1
    assert report["agreement"]["auto_pass_manual_needs_edit"] == 1
    assert report["threshold_advice"]
    assert "林测试站在山门前" not in output
    assert "节奏慢" in output

    _reset_db_connection(db)


def test_publish_manual_review_plan_recommends_samples_and_tags(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=3, chapter_length=120)
    _insert_character(db, novel_id)
    content = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)
    _insert_chapter(db, novel_id, 3, "短章。")

    response = novels.get_publish_manual_review_plan(novel_id)
    data = response["data"]
    report_text = json.dumps(data, ensure_ascii=False)

    assert response["success"] is True
    assert data["llm_calls"] is False
    assert data["content_included"] is False
    assert data["summary"]["sample_count"] >= 3
    assert any(item["chapter_number"] == 3 for item in data["sample_chapters"])
    assert "章节偏短" in data["recommended_tags"]
    assert "林测试站在山门前" not in report_text

    _reset_db_connection(db)


def test_publish_ready_export_returns_content_after_gate_passes(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_character(db, novel_id)
    content = (
        "林测试站在山门前，夜风把衣角吹得猎猎作响。\n"
        "钟声响起后，石门裂开一道缝，里面露出被火光照亮的台阶。\n"
        "林测试说：「我会去。」他没有退，手指按住剑柄，向前跨出一步。\n"
        "然而台阶尽头传来陌生人的笑声，门后还有谁？"
    )
    _insert_chapter(db, novel_id, 1, content)
    _insert_chapter(db, novel_id, 2, content)

    response = novels.get_publish_ready_export(novel_id, format="txt", require_self_checks=True)

    assert response["success"] is True
    assert response["data"]["ready"] is True
    assert response["data"]["readiness"]["passed"] is True
    assert response["data"]["export"]["format"] == "txt"
    assert response["data"]["export"]["filename"].endswith(".txt")
    assert "发布门槛测试" in response["data"]["export"]["content"]
    assert response["data"]["export"]["metadata"]["total_chapters"] == 2

    _reset_db_connection(db)


def test_publish_ready_export_blocks_content_when_gate_fails(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import novels

    novel_id = _insert_novel(db, target_chapters=2, chapter_length=100)
    _insert_chapter(db, novel_id, 1, "以下是生成的内容：```json\n{\"chapter\": 1}\n```")

    response = novels.get_publish_ready_export(novel_id, format="txt")

    assert response["success"] is True
    assert response["data"]["ready"] is False
    assert response["data"]["export"] is None
    assert response["data"]["readiness"]["passed"] is False
    assert any(issue["severity"] == "blocker" for issue in response["data"]["readiness"]["issues"])

    _reset_db_connection(db)


def test_publish_readiness_threshold_api_uses_query_options():
    from web.api.routes import novels

    response = novels.get_publish_readiness_thresholds(min_progress_pct=80, require_self_checks=True)
    thresholds = {item["name"]: item for item in response["data"]["thresholds"]}

    assert response["success"] is True
    assert response["data"]["llm_calls"] is False
    assert thresholds["min_progress_pct"]["value"] == 80
    assert thresholds["require_self_checks"]["severity"] == "blocker"
