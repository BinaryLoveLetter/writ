from __future__ import annotations

import pytest


def _close_connection(db) -> None:
    connection = getattr(db._local, "db_connection", None)
    if connection is None:
        return
    try:
        connection.close()
    finally:
        delattr(db._local, "db_connection")


@pytest.fixture
def empty_migration_database(tmp_path, monkeypatch):
    import web.database as db

    _close_connection(db)
    database_dir = tmp_path / "migration-data"
    monkeypatch.setattr(db, "DB_DIR", database_dir)
    monkeypatch.setattr(db, "DB_PATH", database_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", database_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", database_dir / "reference_texts")
    database_dir.mkdir(parents=True, exist_ok=True)

    connection = db.get_connection()
    connection.execute(
        """CREATE TABLE _migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.execute(
        """CREATE TABLE novels (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT ''
        )"""
    )
    connection.execute(
        """CREATE TABLE chapters (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_number INTEGER
        )"""
    )
    connection.commit()

    yield db

    _close_connection(db)


def _migration_versions(db) -> set[int]:
    return {
        int(row["version"])
        for row in db.fetch_all("SELECT version FROM _migrations")
    }


def _table_columns(db, table_name: str) -> set[str]:
    connection = db.get_connection()
    return {
        str(row["name"])
        for row in connection.execute(f"PRAGMA table_info('{table_name}')")
    }


def _table_indexes(db, table_name: str) -> set[str]:
    connection = db.get_connection()
    return {
        str(row["name"])
        for row in connection.execute(f"PRAGMA index_list('{table_name}')")
    }


def test_init_db_applies_v26_and_is_idempotent(isolated_database):
    db = isolated_database

    first_columns = _table_columns(db, "longform_runs")
    first_indexes = _table_indexes(db, "longform_runs")

    db.init_db()

    assert 26 in _migration_versions(db)
    assert _table_columns(db, "longform_runs") == first_columns
    assert _table_indexes(db, "longform_runs") == first_indexes
    assert {
        "idx_longform_runs_novel",
        "idx_longform_runs_status",
    }.issubset(first_indexes)


def test_v24_does_not_include_v25_plan_fields(
    empty_migration_database,
):
    db = empty_migration_database
    connection = db.get_connection()
    connection.executemany(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        [
            *[(version, f"legacy-{version}") for version in range(1, 24)],
            (25, "预登记以隔离验证 v24"),
        ],
    )
    connection.commit()

    db._migrate_db()

    columns = _table_columns(db, "chapter_result_contracts")
    assert {24, 25, 26}.issubset(_migration_versions(db))
    assert {"goal", "hook"}.issubset(columns)
    assert "planned_goal" not in columns
    assert "plan_locked_at" not in columns


def test_v25_adds_plan_fields_without_losing_v24_data(
    empty_migration_database,
):
    db = empty_migration_database
    connection = db.get_connection()
    connection.executemany(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        [(version, f"legacy-{version}") for version in range(1, 25)],
    )
    connection.execute(
        """CREATE TABLE chapter_result_contracts (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            chapter_id TEXT,
            chapter_number INTEGER NOT NULL,
            title TEXT DEFAULT '',
            goal TEXT DEFAULT '',
            obstacle TEXT DEFAULT '',
            new_information TEXT DEFAULT '',
            state_change TEXT DEFAULT '',
            cost TEXT DEFAULT '',
            hook TEXT DEFAULT '',
            source TEXT DEFAULT 'heuristic',
            confidence REAL DEFAULT 0,
            missing_fields TEXT DEFAULT '[]',
            audit_json TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE,
            FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE SET NULL,
            UNIQUE(novel_id, chapter_number)
        )"""
    )
    connection.execute(
        "INSERT INTO novels (id, title) VALUES (?, ?)",
        ("v24-novel", "v24 迁移测试小说"),
    )
    connection.execute(
        "INSERT INTO chapters (id, novel_id, chapter_number) VALUES (?, ?, ?)",
        ("v24-chapter", "v24-novel", 1),
    )
    connection.execute(
        """INSERT INTO chapter_result_contracts
           (id, novel_id, chapter_id, chapter_number, title, goal, hook)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            "v24-contract",
            "v24-novel",
            "v24-chapter",
            1,
            "哨兵章节",
            "保留既有目标",
            "保留既有钩子",
        ),
    )
    connection.commit()

    db._migrate_db()

    columns = _table_columns(db, "chapter_result_contracts")
    row = db.fetch_one(
        """SELECT title, goal, hook, planned_goal, planned_hook, plan_locked_at
           FROM chapter_result_contracts WHERE id = ?""",
        ("v24-contract",),
    )
    assert {25, 26}.issubset(_migration_versions(db))
    assert {"planned_goal", "planned_hook", "plan_locked_at"}.issubset(columns)
    assert row == {
        "title": "哨兵章节",
        "goal": "保留既有目标",
        "hook": "保留既有钩子",
        "planned_goal": "",
        "planned_hook": "",
        "plan_locked_at": None,
    }


def test_v26_adopts_service_created_tables_without_losing_data(
    empty_migration_database,
):
    db = empty_migration_database
    connection = db.get_connection()
    connection.executemany(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        [(version, f"legacy-{version}") for version in range(1, 26)],
    )
    connection.execute(
        "INSERT INTO novels (id, title) VALUES (?, ?)",
        ("migration-novel", "迁移测试小说"),
    )
    connection.commit()

    from web.api.services.longform_run_orchestrator import ensure_schema

    ensure_schema()
    db.execute_query(
        """INSERT INTO longform_runs
           (id, novel_id, status, phase)
           VALUES (?, ?, 'pending', 'created')""",
        ("migration-run", "migration-novel"),
    )
    db.execute_query(
        """INSERT INTO longform_run_events
           (id, run_id, novel_id, phase, event_type)
           VALUES (?, ?, ?, ?, ?)""",
        (
            "migration-event",
            "migration-run",
            "migration-novel",
            "created",
            "run_created",
        ),
    )

    db._migrate_db()

    assert db.fetch_one(
        "SELECT id FROM longform_runs WHERE id = ?",
        ("migration-run",),
    ) == {"id": "migration-run"}
    assert db.fetch_one(
        "SELECT id FROM longform_run_events WHERE id = ?",
        ("migration-event",),
    ) == {"id": "migration-event"}
    assert 26 in _migration_versions(db)


def test_recorded_v26_rejects_missing_schema(isolated_database):
    db = isolated_database
    db.execute_query("DROP INDEX idx_longform_runs_status")

    with pytest.raises(db.DatabaseMigrationError, match="缺少索引"):
        db._migrate_db()


def test_recorded_v26_rejects_wrong_index_definition(isolated_database):
    db = isolated_database
    db.execute_query("DROP INDEX idx_longform_runs_status")
    db.execute_query(
        "CREATE INDEX idx_longform_runs_status ON longform_runs(phase, status)"
    )

    with pytest.raises(db.DatabaseMigrationError, match="索引定义不匹配"):
        db._migrate_db()


def test_recorded_v26_rejects_wrong_column_definition(isolated_database):
    db = isolated_database
    connection = db.get_connection()
    connection.execute("PRAGMA foreign_keys = OFF")
    connection.execute("DROP TABLE longform_runs")
    connection.execute(
        """CREATE TABLE longform_runs (
            id TEXT PRIMARY KEY,
            novel_id TEXT NOT NULL,
            status INTEGER NOT NULL DEFAULT 0,
            phase TEXT NOT NULL DEFAULT 'created',
            target_chapters INTEGER,
            chapter_length INTEGER,
            long_serial_mode INTEGER DEFAULT 1,
            policy_json TEXT DEFAULT '{}',
            latest_batch_id TEXT DEFAULT '',
            latest_repair_required INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT DEFAULT '',
            error_summary TEXT DEFAULT '',
            FOREIGN KEY (novel_id) REFERENCES novels(id) ON DELETE CASCADE
        )"""
    )
    connection.execute(
        "CREATE INDEX idx_longform_runs_novel ON longform_runs(novel_id)"
    )
    connection.execute(
        "CREATE INDEX idx_longform_runs_status ON longform_runs(status)"
    )
    connection.commit()
    connection.execute("PRAGMA foreign_keys = ON")

    with pytest.raises(db.DatabaseMigrationError, match="字段定义不匹配"):
        db._migrate_db()


def test_recorded_v26_rejects_orphaned_longform_data(isolated_database):
    db = isolated_database
    connection = db.get_connection()
    connection.execute("PRAGMA foreign_keys = OFF")
    connection.execute(
        """INSERT INTO longform_runs (id, novel_id, status, phase)
           VALUES (?, ?, 'pending', 'created')""",
        ("orphan-run", "missing-novel"),
    )
    connection.commit()
    connection.execute("PRAGMA foreign_keys = ON")

    with pytest.raises(db.DatabaseMigrationError, match="外键数据违规"):
        db._migrate_db()


def test_strict_migration_without_validator_is_rejected(isolated_database):
    db = isolated_database

    with pytest.raises(db.DatabaseMigrationError, match="缺少结构验证器"):
        db._validate_strict_migration(db.get_connection().cursor(), 999)


def test_v26_rolls_back_partial_schema_on_validation_failure(
    empty_migration_database,
    monkeypatch,
):
    db = empty_migration_database
    connection = db.get_connection()
    connection.executemany(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        [(version, f"legacy-{version}") for version in range(1, 26)],
    )
    connection.commit()

    def fail_validation(cursor, version):
        if version == 26:
            raise db.DatabaseMigrationError("注入迁移验证失败")

    monkeypatch.setattr(db, "_validate_strict_migration", fail_validation)

    with pytest.raises(db.DatabaseMigrationError, match="v26"):
        db._migrate_db()

    assert db.fetch_one(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'longform_runs'"
    ) is None
    assert 26 not in _migration_versions(db)


def test_v26_rolls_back_sql_failure_and_can_retry(empty_migration_database):
    db = empty_migration_database
    connection = db.get_connection()
    connection.executemany(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        [(version, f"legacy-{version}") for version in range(1, 26)],
    )
    connection.commit()

    with pytest.raises(db.DatabaseMigrationError, match="v26"):
        db._apply_strict_migration(
            connection.cursor(),
            26,
            "注入 SQL 失败",
            [
                "CREATE TABLE longform_runs (id TEXT PRIMARY KEY)",
                "CREATE TABL invalid_sql",
            ],
        )

    assert db.fetch_one(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'longform_runs'"
    ) is None
    assert 26 not in _migration_versions(db)

    db._migrate_db()

    assert 26 in _migration_versions(db)
    assert db._table_columns(db.get_connection().cursor(), "longform_runs")["status"] == (
        "TEXT",
        True,
        "'pending'",
        0,
    )


def test_init_db_propagates_recorded_v26_schema_error(isolated_database):
    db = isolated_database
    db.execute_query("DROP INDEX idx_longform_runs_status")
    db.execute_query(
        "CREATE INDEX idx_longform_runs_status ON longform_runs(phase)"
    )

    with pytest.raises(db.DatabaseMigrationError, match="索引定义不匹配"):
        db.init_db()


def test_unknown_future_migration_is_preserved(isolated_database):
    db = isolated_database
    db.execute_query(
        "INSERT INTO _migrations (version, name) VALUES (?, ?)",
        (100, "external_future_migration"),
    )

    db._migrate_db()

    assert {26, 100}.issubset(_migration_versions(db))
