import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

collect_ignore = [
    "test_e2e_5chapters.py",
]


def _close_thread_database_connection(database_module) -> None:
    connection = getattr(database_module._local, "db_connection", None)
    if connection is None:
        return
    try:
        connection.close()
    finally:
        delattr(database_module._local, "db_connection")


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    """将会写数据库的测试隔离到 pytest 临时目录。"""

    import web.database as db

    _close_thread_database_connection(db)
    database_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", database_dir)
    monkeypatch.setattr(db, "DB_PATH", database_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", database_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", database_dir / "reference_texts")
    db.init_db()

    yield db

    _close_thread_database_connection(db)
