import pytest


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


def _configure_temp_db(db, tmp_path, monkeypatch, name="data"):
    db_dir = tmp_path / name
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()


def _insert_pipeline_chapter(db, novel_id, number, *, with_self_check=False):
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            f"chapter-{number}",
            novel_id,
            number,
            f"Chapter {number}",
            "A focused chapter with enough content for pipeline follow-up metadata.",
            80,
        ),
    )
    if with_self_check:
        db.execute_query(
            """INSERT INTO chapter_self_checks
               (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (
                f"check-{number}",
                novel_id,
                number,
                '{"overall_score": 85}',
                "good",
            ),
        )


@pytest.mark.asyncio
async def test_pipeline_status_survives_memory_store_clear(tmp_path, monkeypatch):
    import web.database as db
    from web.api.routes import generator

    _configure_temp_db(db, tmp_path, monkeypatch)
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("novel-1", "Pipeline Test", "Tester", "玄幻"),
    )

    pipeline_id = "pipeline-persist-test"
    generator._pipeline_store[pipeline_id] = generator._default_pipeline_info()
    await generator._set_pipeline_fields(
        pipeline_id,
        novel_id="novel-1",
        status="generating_outline",
    )
    await generator._append_pipeline_step(
        pipeline_id,
        {"step": "create_novel", "status": "done", "novel_id": "novel-1"},
    )

    generator._pipeline_store.clear()

    response = await generator.get_pipeline_status(pipeline_id)

    assert response["success"] is True
    data = response["data"]
    assert data["pipeline_id"] == pipeline_id
    assert data["status"] == "generating_outline"
    assert data["novel_id"] == "novel-1"
    assert data["steps"] == [
        {"step": "create_novel", "status": "done", "novel_id": "novel-1"}
    ]

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_pipeline_completed_next_actions_prioritize_self_check_queue(tmp_path, monkeypatch):
    import web.database as db
    from web.api.routes import generator

    _configure_temp_db(db, tmp_path, monkeypatch, name="data-self-check-action")
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, target_chapters, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("novel-self-check", "Pipeline Self Check", "Tester", "玄幻", 2, "标准模式"),
    )
    _insert_pipeline_chapter(db, "novel-self-check", 1, with_self_check=True)
    _insert_pipeline_chapter(db, "novel-self-check", 2, with_self_check=False)

    actions = generator._pipeline_next_actions("completed", "novel-self-check")

    assert actions[0]["action"] == "self_check_queue"
    assert actions[0]["method"] == "GET"
    assert actions[0]["target"] == "/api/chapters/self-check-queue/novel-self-check?action_type=all&limit=20"
    assert actions[0]["summary"]["missing_count"] == 1
    assert [action["action"] for action in actions[1:]] == ["publish_readiness", "export"]

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_pipeline_completed_next_actions_skip_self_check_queue_when_ready(tmp_path, monkeypatch):
    import web.database as db
    from web.api.routes import generator

    _configure_temp_db(db, tmp_path, monkeypatch, name="data-self-check-ready")
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, target_chapters, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("novel-self-check-ready", "Pipeline Self Check Ready", "Tester", "玄幻", 2, "标准模式"),
    )
    _insert_pipeline_chapter(db, "novel-self-check-ready", 1, with_self_check=True)
    _insert_pipeline_chapter(db, "novel-self-check-ready", 2, with_self_check=True)

    actions = generator._pipeline_next_actions("completed", "novel-self-check-ready")

    assert [action["action"] for action in actions] == ["publish_readiness", "export"]

    _reset_db_connection(db)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("task_status", "expected_status", "step_status", "expected_action"),
    [
        (
            {
                "status": "completed",
                "completed_chapters": 3,
                "failed_chapters": 0,
                "progress_percent": 100,
            },
            "completed",
            "done",
            "publish_readiness",
        ),
        (
            {
                "status": "completed_with_issues",
                "completed_chapters": 2,
                "failed_chapters": 1,
                "progress_percent": 66.7,
            },
            "completed_with_issues",
            "warning",
            "review_failed_chapters",
        ),
        (
            {
                "status": "failed",
                "completed_chapters": 1,
                "failed_chapters": 1,
                "progress_percent": 33.3,
                "error_message": "provider failed",
            },
            "failed",
            "failed",
            "inspect_checkpoint",
        ),
    ],
)
async def test_pipeline_status_syncs_terminal_generation_task(
    tmp_path,
    monkeypatch,
    task_status,
    expected_status,
    step_status,
    expected_action,
):
    import web.database as db
    from web.api.routes import generator

    _configure_temp_db(db, tmp_path, monkeypatch, name=f"data-{expected_status}")
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("novel-terminal", "Pipeline Terminal Test", "Tester", "玄幻"),
    )

    async def fake_get_task_status(task_id):
        assert task_id == "task-terminal"
        return task_status

    monkeypatch.setattr(generator.task_manager, "get_task_status", fake_get_task_status)

    pipeline_id = f"pipeline-{expected_status}"
    generator._pipeline_store[pipeline_id] = generator._default_pipeline_info(status="generating")
    await generator._set_pipeline_fields(
        pipeline_id,
        novel_id="novel-terminal",
        task_id="task-terminal",
        status="generating",
    )

    response = await generator.get_pipeline_status(pipeline_id)

    assert response["success"] is True
    data = response["data"]
    assert data["status"] == expected_status
    assert data["generation_progress"] == task_status
    assert data["steps"][-1]["step"] == "generation_complete"
    assert data["steps"][-1]["status"] == step_status
    assert data["next_actions"][0]["action"] == expected_action

    generator._pipeline_store.clear()
    response_after_reload = await generator.get_pipeline_status(pipeline_id)
    assert response_after_reload["data"]["status"] == expected_status
    assert response_after_reload["data"]["steps"][-1]["step"] == "generation_complete"

    _reset_db_connection(db)
