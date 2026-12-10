from __future__ import annotations

import pytest


def _close_database_connection(db) -> None:
    connection = getattr(db._local, "db_connection", None)
    if connection is None:
        return
    try:
        connection.close()
    finally:
        delattr(db._local, "db_connection")


@pytest.fixture
def fresh_task_store_database(tmp_path, monkeypatch):
    import web.database as db

    _close_database_connection(db)
    database_dir = tmp_path / "generation-task-store"
    monkeypatch.setattr(db, "DB_DIR", database_dir)
    monkeypatch.setattr(db, "DB_PATH", database_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", database_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", database_dir / "reference_texts")
    database_dir.mkdir(parents=True, exist_ok=True)

    connection = db.get_connection()
    connection.execute(
        """CREATE TABLE novels (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL
        )"""
    )
    connection.commit()

    yield db

    _close_database_connection(db)


def _foreign_key_signatures(
    db,
    table_name: str,
) -> set[tuple[str, str, str, str, str]]:
    return {
        (
            str(row["from"]),
            str(row["table"]),
            str(row["to"]),
            str(row["on_update"]),
            str(row["on_delete"]),
        )
        for row in db.get_connection().execute(
            f"PRAGMA foreign_key_list('{table_name}')"
        )
    }


def test_ensure_schema_creates_generation_task_foreign_keys(fresh_task_store_database):
    from web.api.services.generation_task_store import GenerationTaskStore

    db = fresh_task_store_database
    GenerationTaskStore().ensure_schema()

    assert _foreign_key_signatures(db, "generation_tasks") == {
        ("novel_id", "novels", "id", "NO ACTION", "SET NULL"),
    }
    assert _foreign_key_signatures(db, "generation_task_events") == {
        ("task_id", "generation_tasks", "id", "NO ACTION", "CASCADE"),
        ("novel_id", "novels", "id", "NO ACTION", "SET NULL"),
    }


def test_record_event_normalizes_missing_novel_id(fresh_task_store_database):
    from web.api.services.generation_task_store import GenerationTaskStore

    db = fresh_task_store_database
    store = GenerationTaskStore()
    store.ensure_schema()
    db.execute_query(
        "INSERT INTO generation_tasks (id, status) VALUES (?, ?)",
        ("task-with-missing-novel", "cancelled"),
    )

    event = store.record_event(
        "task-with-missing-novel",
        "task_cancelled",
        novel_id="missing-novel",
    )

    assert event["novel_id"] is None
    assert store.list_events("task-with-missing-novel")[0]["novel_id"] is None


def test_record_event_preserves_existing_novel_id(fresh_task_store_database):
    from web.api.services.generation_task_store import GenerationTaskStore

    db = fresh_task_store_database
    store = GenerationTaskStore()
    store.ensure_schema()
    db.execute_query(
        "INSERT INTO novels (id, title) VALUES (?, ?)",
        ("existing-novel", "已存在小说"),
    )
    db.execute_query(
        "INSERT INTO generation_tasks (id, novel_id, status) VALUES (?, ?, ?)",
        ("task-with-existing-novel", "existing-novel", "completed"),
    )

    event = store.record_event(
        "task-with-existing-novel",
        "task_completed",
        novel_id="existing-novel",
    )

    assert event["novel_id"] == "existing-novel"
    assert store.list_events("task-with-existing-novel")[0]["novel_id"] == "existing-novel"
