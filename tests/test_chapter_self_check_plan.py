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


def _insert_novel(db):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "自检计划测试",
            "测试作者",
            "玄幻",
            "用于自检计划测试",
            4,
            100,
            "严格模式",
        ),
    )
    return novel_id


def _insert_chapter(db, novel_id, number, content):
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, number, f"第{number}章", content, len(content)),
    )


def _insert_self_check(db, novel_id, number, result, rating="good"):
    db.execute_query(
        """INSERT INTO chapter_self_checks
           (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (str(uuid.uuid4()), novel_id, number, result, rating),
    )


def test_self_check_plan_reports_missing_invalid_and_low_score_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_plan

    novel_id = _insert_novel(db)
    manuscript_text = "林测试站在山门前，夜风把衣角吹得猎猎作响。"
    _insert_chapter(db, novel_id, 1, manuscript_text)
    _insert_chapter(db, novel_id, 2, manuscript_text)
    _insert_chapter(db, novel_id, 3, manuscript_text)
    _insert_chapter(db, novel_id, 4, manuscript_text)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 92}, ensure_ascii=False), "good")
    _insert_self_check(db, novel_id, 2, "{bad json", "bad")
    _insert_self_check(db, novel_id, 3, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    plan = build_self_check_plan(novel_id)
    rendered = json.dumps(plan, ensure_ascii=False)
    by_number = {item["chapter_number"]: item for item in plan["chapters"]}

    assert plan["llm_calls"] is False
    assert plan["content_included"] is False
    assert plan["summary"]["total_chapters"] == 4
    assert plan["summary"]["checked_count"] == 3
    assert plan["summary"]["missing_count"] == 1
    assert plan["summary"]["invalid_count"] == 1
    assert plan["summary"]["low_score_count"] == 1
    assert by_number[1]["status"] == "ok"
    assert by_number[2]["status"] == "invalid"
    assert by_number[3]["status"] == "low_score"
    assert by_number[4]["status"] == "missing"
    assert manuscript_text not in rendered

    _reset_db_connection(db)


def test_self_check_plan_api_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "章节正文不应出现在计划里。")

    response = chapters.get_self_check_plan(novel_id)
    payload = json.dumps(response, ensure_ascii=False)

    assert response["success"] is True
    assert response["data"]["summary"]["missing_count"] == 1
    assert response["data"]["actions"][0]["requires_llm"] is True
    assert "章节正文不应出现在计划里" not in payload

    _reset_db_connection(db)


def test_self_check_queue_is_dry_run_and_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_queue

    novel_id = _insert_novel(db)
    manuscript_text = "章节正文不应出现在队列预览里。"
    _insert_chapter(db, novel_id, 1, manuscript_text)
    _insert_chapter(db, novel_id, 2, manuscript_text)
    _insert_chapter(db, novel_id, 3, manuscript_text)
    _insert_self_check(db, novel_id, 1, "{bad json", "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    queue = build_self_check_queue(novel_id, action_type="all", limit=10)
    payload = json.dumps(queue, ensure_ascii=False)
    by_number = {item["chapter_number"]: item for item in queue["items"]}

    assert queue["llm_calls"] is False
    assert queue["content_included"] is False
    assert queue["dry_run"] is True
    assert queue["summary"]["total_items"] == 3
    assert queue["summary"]["estimated_llm_calls"] == 2
    assert queue["summary"]["revision_count"] == 1
    assert by_number[1]["status"] == "invalid"
    assert by_number[1]["llm_required_for_next_step"] is True
    assert by_number[2]["status"] == "low_score"
    assert by_number[2]["requires_revision"] is True
    assert by_number[3]["status"] == "missing"
    assert manuscript_text not in payload

    _reset_db_connection(db)


def test_self_check_queue_api_filters_by_action_type(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "正文不返回。")
    _insert_chapter(db, novel_id, 2, "正文不返回。")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    response = chapters.get_self_check_queue(novel_id, action_type="revise_low_score_chapters")

    assert response["success"] is True
    assert response["data"]["action_type"] == "revise_low_score_chapters"
    assert response["data"]["summary"]["total_items"] == 1
    assert response["data"]["items"][0]["chapter_number"] == 2
    assert response["data"]["summary"]["estimated_llm_calls"] == 0

    _reset_db_connection(db)
