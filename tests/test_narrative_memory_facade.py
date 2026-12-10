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
           (id, title, author, genre, description, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "Facade", "tester", "玄幻", "测试", 3, 1000),
    )
    return novel_id


def test_longform_memory_facade_initializes_truth_files(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role)
           VALUES (?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, "陈平安", "主角"),
    )

    from web.api.services.narrative_memory import create_longform_memory

    memory = create_longform_memory(novel_id)
    import asyncio

    asyncio.run(
        memory.initialize_if_needed(
            {"id": novel_id, "genre": "玄幻", "world_setting": "剑气世界"},
            [{"name": "陈平安", "role": "主角"}],
        )
    )

    truth_files = memory.get_all_truth_files()

    assert "character_matrix" in truth_files
    assert "pending_hooks" in truth_files
    assert truth_files["character_matrix"]["characters"][0]["name"] == "陈平安"
    _reset_db_connection(db)


def test_longform_memory_facade_keeps_legacy_generation_method_names(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)

    from web.api.services.narrative_memory import create_longform_memory

    memory = create_longform_memory(novel_id)
    import asyncio

    asyncio.run(
        memory.init_truth_files(
            {"id": novel_id, "genre": "玄幻", "world_setting": "剑气世界"},
            [{"name": "陈平安", "role": "主角"}],
        )
    )
    context = asyncio.run(memory.build_context(1, include_vector_recall=False))

    assert "truth_files" in context
    assert context["vector_recall"] == ""
    _reset_db_connection(db)


def test_longform_memory_facade_formats_truth_files():
    from web.api.services.narrative_memory import TokenBudgetManager, create_longform_memory

    formatted = create_longform_memory("novel-1").format_truth_files_for_prompt(
        {
            "character_matrix": {
                "characters": [
                    {
                        "name": "陈平安",
                        "current_power": "一境",
                        "location": "小镇",
                        "speech_samples": ["我知道。"],
                    }
                ]
            },
            "pending_hooks": {
                "hooks": [
                    {
                        "status": "active",
                        "urgency": "必须回收",
                        "description": "玉牌来历",
                        "planted_chapter": 1,
                    }
                ]
            },
        },
        budget_manager=TokenBudgetManager(total_budget=4096),
    )

    assert "characters_info" in formatted
    assert "陈平安" in formatted["characters_info"]
