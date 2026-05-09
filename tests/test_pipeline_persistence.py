import pytest


def _reset_db_connection(db_module):
    conn = getattr(db_module._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db_module._local.db_connection = None


@pytest.mark.asyncio
async def test_pipeline_status_survives_memory_store_clear(tmp_path, monkeypatch):
    import web.database as db
    from web.api.routes import generator

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    _reset_db_connection(db)
    db.init_db()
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
