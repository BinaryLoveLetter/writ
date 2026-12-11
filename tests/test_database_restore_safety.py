"""只在隔离临时库中验证恢复、导入及其失败保护。"""

from __future__ import annotations

from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3

import pytest


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source_and_current(db, source_name: str = "source.db") -> Path:
    db.execute_query(
        "INSERT INTO novels (id, title) VALUES (?, ?)",
        ("restore-novel", "来源中的小说"),
    )
    source = db.backup_database(source_name)
    db.execute_query(
        "UPDATE novels SET title = ? WHERE id = ?",
        ("当前小说不能丢失", "restore-novel"),
    )
    db._close_thread_connection()
    return source


def _title(path: Path) -> str:
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
        return conn.execute(
            "SELECT title FROM novels WHERE id = ?", ("restore-novel",)
        ).fetchone()[0]


def _recover(db, source: Path, operation: str) -> bool:
    if operation == "restore":
        return db.restore_database(source)
    return db.import_database(source)


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_fixed_protection_file_can_be_source_without_being_overwritten(
    isolated_database, operation
):
    db = isolated_database
    source = _source_and_current(db, f"auto_backup_before_{operation}.db")
    original_source = _digest(source)

    assert _recover(db, source, operation) is True

    assert _title(db.DB_PATH) == "来源中的小说"
    assert _digest(source) == original_source
    protection_files = [path for path in db.BACKUP_DIR.glob("*.db") if path != source]
    assert len(protection_files) == 1
    assert protection_files[0].name.startswith(f"auto_backup_before_{operation}_")
    assert _title(protection_files[0]) == "当前小说不能丢失"


def test_each_restore_retains_its_own_protection_snapshot(isolated_database):
    db = isolated_database
    source = _source_and_current(db)

    first = db.restore_database(source, return_details=True)
    first_path = db.BACKUP_DIR / first["pre_restore_backup"]
    first_digest = _digest(first_path)
    db.execute_query(
        "UPDATE novels SET title = ? WHERE id = ?",
        ("第二次恢复前的小说", "restore-novel"),
    )
    second = db.restore_database(source, return_details=True)

    assert first["success"] is second["success"] is True
    assert first["pre_restore_backup"] != second["pre_restore_backup"]
    assert _digest(first_path) == first_digest
    assert _title(first_path) == "当前小说不能丢失"
    assert _title(db.BACKUP_DIR / second["pre_restore_backup"]) == "第二次恢复前的小说"


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_v26_source_is_migrated_in_a_copy_and_immediately_usable(
    isolated_database, monkeypatch, operation
):
    db = isolated_database
    source = _source_and_current(db)
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute("ALTER TABLE novels DROP COLUMN reference_mode")
        conn.execute("DELETE FROM _migrations WHERE version = ?", (27,))
    original_source = _digest(source)
    actual_path = db.DB_PATH
    original_migrate = db._migrate_db
    observed_connections = []

    def observe_migration(connection=None, **kwargs):
        assert db.DB_PATH == actual_path
        assert connection is not None
        candidate_path = connection.execute("PRAGMA database_list").fetchone()[2]
        assert candidate_path not in (str(actual_path), str(source))
        assert _title(actual_path) == "当前小说不能丢失"
        observed_connections.append(candidate_path)
        return original_migrate(connection, **kwargs)

    monkeypatch.setattr(db, "_migrate_db", observe_migration)

    assert _recover(db, source, operation) is True

    assert db.fetch_one(
        "SELECT title, reference_mode FROM novels WHERE id = ?", ("restore-novel",)
    ) == {"title": "来源中的小说", "reference_mode": None}
    assert db.fetch_one("SELECT version FROM _migrations WHERE version = ?", (27,))
    assert observed_connections
    assert _digest(source) == original_source


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_future_migration_is_rejected_without_changing_source_or_current(
    isolated_database, operation
):
    db = isolated_database
    source = _source_and_current(db)
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute(
            "INSERT INTO _migrations (version, name) VALUES (?, ?)",
            (100, "future_schema"),
        )
    source_digest, current_digest = _digest(source), _digest(db.DB_PATH)

    assert _recover(db, source, operation) is False

    assert _digest(source) == source_digest
    assert _digest(db.DB_PATH) == current_digest
    assert list(db.BACKUP_DIR.glob("*.db")) == [source]


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_migration_failure_does_not_switch_current_database(
    isolated_database, monkeypatch, operation
):
    db = isolated_database
    source = _source_and_current(db)
    source_digest, current_digest = _digest(source), _digest(db.DB_PATH)

    def fail_migration(*args, **kwargs):
        raise db.DatabaseMigrationError("测试注入迁移失败")

    monkeypatch.setattr(db, "_migrate_db", fail_migration)

    assert _recover(db, source, operation) is False

    assert _digest(source) == source_digest
    assert _digest(db.DB_PATH) == current_digest
    assert list(db.BACKUP_DIR.glob("*.db")) == [source]


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_protection_backup_failure_does_not_switch_current_database(
    isolated_database, monkeypatch, operation
):
    db = isolated_database
    source = _source_and_current(db)
    source_digest, current_digest = _digest(source), _digest(db.DB_PATH)

    def fail_backup(*args, **kwargs):
        raise OSError("测试注入保护副本写入失败")

    monkeypatch.setattr(db, "backup_database", fail_backup)

    assert _recover(db, source, operation) is False

    assert _digest(source) == source_digest
    assert _digest(db.DB_PATH) == current_digest


@pytest.mark.parametrize("operation", ["restore", "import"])
@pytest.mark.parametrize("alias", ["same", "resolved", "hardlink"])
def test_current_database_alias_is_rejected_before_creating_protection(
    isolated_database, monkeypatch, operation, alias
):
    db = isolated_database
    _source_and_current(db)
    source = db.DB_PATH
    if alias == "resolved":
        source = db.DB_DIR / "backups" / ".." / db.DB_PATH.name
    elif alias == "hardlink":
        source = db.BACKUP_DIR / "current_alias.db"
        source.hardlink_to(db.DB_PATH)
    source_digest, current_digest = _digest(source), _digest(db.DB_PATH)
    backup_attempts = []

    def unexpected_backup(*args, **kwargs):
        backup_attempts.append(args)
        raise OSError("同库输入应在保护备份前拒绝")

    monkeypatch.setattr(db, "backup_database", unexpected_backup)

    assert _recover(db, source, operation) is False

    assert backup_attempts == []
    assert _digest(source) == source_digest
    assert _digest(db.DB_PATH) == current_digest


def test_backup_target_cannot_be_the_current_database(isolated_database, monkeypatch):
    db = isolated_database
    _source_and_current(db)
    current_digest = _digest(db.DB_PATH)
    monkeypatch.setattr(db, "BACKUP_DIR", db.DB_DIR)

    def unexpected_connection():
        raise AssertionError("应在开始复制前拒绝同库目标")

    monkeypatch.setattr(db, "get_connection", unexpected_connection)

    with pytest.raises(ValueError):
        db.backup_database(db.DB_PATH.name)

    assert _digest(db.DB_PATH) == current_digest


def test_backup_does_not_overwrite_an_existing_snapshot(isolated_database):
    db = isolated_database
    source = _source_and_current(db)
    original_source = _digest(source)

    with pytest.raises(FileExistsError):
        db.backup_database(source.name)

    assert _digest(source) == original_source


@pytest.mark.parametrize("drift", ["column", "index"])
def test_schema_drift_is_rejected_even_when_file_integrity_is_ok(
    isolated_database, drift
):
    db = isolated_database
    source = _source_and_current(db)
    with closing(sqlite3.connect(source)) as conn, conn:
        if drift == "column":
            conn.execute("ALTER TABLE novels RENAME COLUMN title TO legacy_title")
        else:
            conn.execute("DROP INDEX idx_chapters_number")
            conn.execute("CREATE INDEX idx_chapters_number ON chapters(title)")
    source_digest, current_digest = _digest(source), _digest(db.DB_PATH)
    assert db.inspect_database_file(source)["valid"] is True

    result = db.restore_database(source, return_details=True)

    assert result["success"] is False
    assert _digest(source) == source_digest
    assert _digest(db.DB_PATH) == current_digest


def test_historical_orphans_are_reported_and_not_rewritten(isolated_database):
    db = isolated_database
    source = _source_and_current(db)
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute(
            "INSERT INTO chapters (id, novel_id, chapter_number, content) VALUES (?, ?, ?, ?)",
            ("old-orphan", "missing-novel", 1, "仅测试使用的历史正文"),
        )
    source_digest = _digest(source)

    result = db.restore_database(source, return_details=True)

    assert result["success"] is True
    assert result["source_integrity"]["foreign_key_violation_count"] == 1
    assert db.fetch_one("SELECT novel_id FROM chapters WHERE id = ?", ("old-orphan",)) == {
        "novel_id": "missing-novel"
    }
    assert _digest(source) == source_digest


@pytest.mark.parametrize("operation", ["restore", "import"])
def test_interrupted_destination_copy_keeps_current_database(isolated_database, monkeypatch, operation):
    db = isolated_database
    source = _source_and_current(db)
    original_source, original_current = _digest(source), _digest(db.DB_PATH)
    interrupted = _interrupt_destination_copy(db, monkeypatch)

    assert _recover(db, source, operation) is False

    assert interrupted
    assert _title(db.DB_PATH) == "当前小说不能丢失"
    assert _digest(db.DB_PATH) == original_current
    assert _digest(source) == original_source


def _interrupt_destination_copy(db, monkeypatch) -> list[bool]:
    original_connect = sqlite3.connect
    interrupted = []

    class InterruptedBackupConnection(sqlite3.Connection):
        def backup(self, target, **kwargs):
            destination = Path(target.execute("PRAGMA database_list").fetchone()[2])
            if destination == db.DB_PATH:
                def fail_during_copy(status, remaining, total):
                    assert remaining > 0
                    interrupted.append(True)
                    raise OSError("测试中断尚未提交的页面复制")

                return super().backup(target, pages=1, progress=fail_during_copy)
            return super().backup(target, **kwargs)

    def connect_with_failure(*args, **kwargs):
        kwargs["factory"] = InterruptedBackupConnection
        return original_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect_with_failure)
    return interrupted


def test_failed_first_restore_does_not_leave_an_empty_current_database(
    isolated_database, monkeypatch
):
    db = isolated_database
    source = _source_and_current(db)
    original_source = _digest(source)
    monkeypatch.setattr(db, "DB_PATH", db.DB_DIR / "not_created_yet.db")
    interrupted = _interrupt_destination_copy(db, monkeypatch)

    result = db.restore_database(source, return_details=True)

    assert result["success"] is False
    assert interrupted
    assert not db.DB_PATH.exists()
    assert _digest(source) == original_source


def test_cleanup_error_after_commit_does_not_report_an_unchanged_database(
    isolated_database, monkeypatch
):
    db = isolated_database
    source = _source_and_current(db)
    original_source = _digest(source)
    original_temporary_directory = db.TemporaryDirectory

    class FailingCleanupDirectory(original_temporary_directory):
        def __exit__(self, exc_type, exc, traceback):
            super().__exit__(exc_type, exc, traceback)
            raise OSError("仅临时目录清理失败，恢复事务已完成")

    monkeypatch.setattr(db, "TemporaryDirectory", FailingCleanupDirectory)

    result = db.restore_database(source, return_details=True)

    assert result["success"] is True
    assert result["cleanup_warning"]
    assert _title(db.DB_PATH) == "来源中的小说"
    assert _digest(source) == original_source


def test_early_backup_restores_missing_tables_and_fields_in_a_copy(isolated_database):
    db = isolated_database
    source = _source_and_current(db)
    with closing(sqlite3.connect(source)) as conn, conn:
        for table in (
            "chapter_result_contracts",
            "narrative_shadow_prompt_audits",
            "longform_run_events",
            "longform_runs",
        ):
            conn.execute(f"DROP TABLE {table}")
        conn.execute("ALTER TABLE novels DROP COLUMN reference_mode")
        conn.execute("ALTER TABLE novels DROP COLUMN ending_style")
        for column in ("core_positioning", "story_types", "volume_theme"):
            conn.execute(f"ALTER TABLE volumes DROP COLUMN {column}")
        conn.execute("DELETE FROM _migrations WHERE version > ?", (6,))
    original_source = _digest(source)

    result = db.restore_database(source, return_details=True)

    assert result["success"] is True
    assert result["compatibility"]["source_version"] == 6
    assert result["compatibility"]["current_version"] == 30
    assert result["compatibility"]["applied_migrations"] == list(range(7, 31))
    assert db.fetch_all("SELECT planned_goal FROM chapter_result_contracts") == []
    assert db.fetch_all("SELECT status FROM longform_runs") == []
    assert _title(db.DB_PATH) == "来源中的小说"
    assert _digest(source) == original_source


def test_conflicting_protection_target_is_rejected_without_touching_source(
    isolated_database, monkeypatch
):
    db = isolated_database
    source = _source_and_current(db)
    original_source, original_current = _digest(source), _digest(db.DB_PATH)
    monkeypatch.setattr(db, "_unique_backup_name", lambda prefix: source.name)

    result = db.restore_database(source, return_details=True)

    assert result["success"] is False
    assert _digest(db.DB_PATH) == original_current
    assert _digest(source) == original_source


def test_busy_destination_rejects_restore_without_changing_current(isolated_database):
    db = isolated_database
    source = _source_and_current(db)
    original_source, original_current = _digest(source), _digest(db.DB_PATH)
    with closing(sqlite3.connect(str(db.DB_PATH))) as writer:
        writer.execute("BEGIN IMMEDIATE")
        result = db.restore_database(source, return_details=True)
        writer.rollback()

    assert result["success"] is False
    assert "正在使用" in result["error"]
    assert result["pre_restore_backup"]
    assert _title(db.DB_PATH) == "当前小说不能丢失"
    assert _digest(db.DB_PATH) == original_current
    assert _digest(source) == original_source
