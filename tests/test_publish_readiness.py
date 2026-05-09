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
