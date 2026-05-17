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
    assert result["pre_restore_backup"] == "auto_backup_before_restore.db"
    assert restored["title"] == "备份前"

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
    assert response["data"]["restore_protection"]["pre_restore_backup_name"] == "auto_backup_before_restore.db"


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
