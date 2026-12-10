import sqlite3
from types import SimpleNamespace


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


def test_backup_strategy_and_restore_details(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)

    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        ("novel-backup", "备份前", 1, 1000),
    )
    backup_path = db.backup_database("manual_backup.db")
    db.execute_query("UPDATE novels SET title = ? WHERE id = ?", ("备份后", "novel-backup"))

    strategy = db.get_backup_strategy()
    assert strategy["backup_count"] == 1
    assert strategy["latest_backup"]["filename"] == "manual_backup.db"
    assert strategy["restore_protection"]["enabled"] is True
    assert "api" not in str(strategy).lower()

    result = db.restore_database(backup_path, return_details=True)
    restored = db.fetch_one("SELECT title FROM novels WHERE id = ?", ("novel-backup",))

    assert result["success"] is True
    assert result["backup_name"] == "manual_backup.db"
    assert result["pre_restore_backup"].startswith("auto_backup_before_restore_")
    assert (db.BACKUP_DIR / result["pre_restore_backup"]).is_file()
    assert result["source_integrity"]["valid"] is True
    assert result["source_integrity"]["quick_check"] == "ok"
    assert result["source_integrity"]["foreign_key_clean"] is True
    assert restored["title"] == "备份前"

    _reset_db_connection(db)


def test_database_file_inspection_reports_historical_foreign_key_violations(tmp_path):
    from web.database import inspect_database_file

    legacy_path = tmp_path / "legacy_orphans.db"
    with sqlite3.connect(legacy_path) as conn:
        conn.execute("CREATE TABLE novels (id TEXT PRIMARY KEY)")
        conn.execute(
            """CREATE TABLE chapters (
                id TEXT PRIMARY KEY,
                novel_id TEXT NOT NULL,
                FOREIGN KEY (novel_id) REFERENCES novels(id)
            )"""
        )
        conn.execute(
            "INSERT INTO chapters (id, novel_id) VALUES (?, ?)",
            ("chapter-orphan", "missing-novel"),
        )

    result = inspect_database_file(legacy_path)

    assert result["valid"] is True
    assert result["quick_check"] == "ok"
    assert result["foreign_key_clean"] is False
    assert result["foreign_key_violation_count"] == 1
    assert result["foreign_key_violation_tables"] == ["chapters"]


def test_import_uses_sqlite_backup_and_preserves_pre_import_snapshot(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        ("novel-import", "导入来源", 1, 1000),
    )
    import_path = db.backup_database("import_source.db")
    db.execute_query(
        "UPDATE novels SET title = ? WHERE id = ?",
        ("导入前当前值", "novel-import"),
    )

    assert db.import_database(import_path) is True
    imported = db.fetch_one("SELECT title FROM novels WHERE id = ?", ("novel-import",))

    assert imported["title"] == "导入来源"
    assert len(list(db.BACKUP_DIR.glob("auto_backup_before_import_*.db"))) == 1

    _reset_db_connection(db)


def test_restore_and_import_reject_corrupt_database_before_overwrite(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    db.execute_query(
        "INSERT INTO novels (id, title, target_chapters, chapter_length) VALUES (?, ?, ?, ?)",
        ("novel-safe", "保留数据", 1, 1000),
    )
    corrupt_path = tmp_path / "corrupt.db"
    corrupt_path.write_bytes(b"not a sqlite database")

    inspection = db.inspect_database_file(corrupt_path)
    restore_result = db.restore_database(corrupt_path, return_details=True)
    import_result = db.import_database(corrupt_path)
    current = db.fetch_one("SELECT title FROM novels WHERE id = ?", ("novel-safe",))

    assert inspection["valid"] is False
    assert inspection["quick_check"] == "failed"
    assert restore_result["success"] is False
    assert restore_result["pre_restore_backup"] is None
    assert restore_result["source_integrity"]["valid"] is False
    assert import_result is False
    assert current["title"] == "保留数据"
    assert not (db.BACKUP_DIR / "auto_backup_before_restore.db").exists()
    assert not (db.BACKUP_DIR / "auto_backup_before_import.db").exists()

    _reset_db_connection(db)


def test_backup_strategy_route_returns_safe_metadata(tmp_path, monkeypatch):
    _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import db_management

    monkeypatch.setattr(db_management, "ADMIN_TOKEN", "test-admin-token")

    response = db_management.get_db_backup_strategy(
        SimpleNamespace(headers={"Authorization": "Bearer test-admin-token"})
    )

    assert response["success"] is True
    assert response["data"]["manual_backup_enabled"] is True
    assert response["data"]["restore_protection"]["pre_restore_backup_name"].startswith(
        "auto_backup_before_restore_"
    )
    assert response["data"]["restore_protection"]["unique_per_operation"] is True


def test_database_management_requires_admin_token(tmp_path, monkeypatch):
    _setup_tmp_db(tmp_path, monkeypatch)
    from fastapi import HTTPException
    from web.api.routes import db_management

    monkeypatch.setattr(db_management, "ADMIN_TOKEN", "")

    try:
        db_management.get_db_backup_strategy(SimpleNamespace(headers={}))
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("database management endpoint should require ADMIN_TOKEN")
