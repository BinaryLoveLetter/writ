from __future__ import annotations

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture
def reference_settings_client(isolated_database):
    from web.api.routes.novels import router

    app = FastAPI()
    app.include_router(router, prefix="/api/novels")
    with TestClient(app) as client:
        yield client


def test_reference_mode_migration_preserves_legacy_novels(isolated_database):
    db = isolated_database
    connection = db.get_connection()
    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info('novels')")
    }
    if "reference_mode" in columns:
        connection.execute("ALTER TABLE novels DROP COLUMN reference_mode")
        connection.execute("DELETE FROM _migrations WHERE version = ?", (27,))
    connection.executemany(
        """INSERT INTO novels (id, title, description, reference_ids)
           VALUES (?, ?, ?, ?)""",
        [
            ("legacy-auto", "旧自动参考小说", "保留原有设定", ""),
            ("legacy-manual", "旧手动参考小说", "保留原有设定", "ref-a,ref-b"),
        ],
    )
    connection.commit()

    db.init_db()
    db.init_db()

    rows = db.fetch_all(
        """SELECT id, title, description, reference_ids, reference_mode
           FROM novels ORDER BY id"""
    )
    assert rows == [
        {
            "id": "legacy-auto",
            "title": "旧自动参考小说",
            "description": "保留原有设定",
            "reference_ids": "",
            "reference_mode": None,
        },
        {
            "id": "legacy-manual",
            "title": "旧手动参考小说",
            "description": "保留原有设定",
            "reference_ids": "ref-a,ref-b",
            "reference_mode": None,
        },
    ]
    assert db.fetch_one(
        "SELECT name FROM _migrations WHERE version = ?", (27,)
    ) == {"name": "novel_reference_mode"}


def test_create_and_read_novel_reference_settings(reference_settings_client):
    client = reference_settings_client
    response = client.post(
        "/api/novels/",
        json={
            "title": "手动参考测试",
            "reference_mode": "manual",
            "reference_ids": [" ref-a ", "ref-b", "ref-a", ""],
        },
    )
    assert response.status_code == 200
    novel_id = response.json()["data"]["novel_id"]

    detail = client.get(f"/api/novels/{novel_id}")
    assert detail.status_code == 200
    novel = detail.json()["data"]
    assert novel["reference_mode"] == "manual"
    assert novel["reference_ids"] == "ref-a,ref-b"


@pytest.mark.parametrize(
    ("reference_ids", "stored_mode", "expected_mode"),
    [("", None, "auto"), (None, None, "auto"), ("ref-a", None, "manual"),
     ("ref-a", "", "manual"), ("", "", "auto")],
)
def test_legacy_reference_mode_is_resolved_on_read_without_backfill(
    reference_settings_client, isolated_database, reference_ids, stored_mode,
    expected_mode,
):
    db = isolated_database
    db.execute_query(
        """INSERT INTO novels (id, title, reference_ids, reference_mode)
           VALUES (?, ?, ?, ?)""",
        ("legacy-reference", "旧参考设置", reference_ids, stored_mode),
    )

    detail = reference_settings_client.get("/api/novels/legacy-reference")
    assert detail.status_code == 200
    assert detail.json()["data"]["reference_mode"] == expected_mode

    listing = reference_settings_client.get("/api/novels/")
    assert listing.status_code == 200
    assert listing.json()["data"][0]["reference_mode"] == expected_mode
    assert listing.json()["data"][0]["reference_ids"] == reference_ids
    assert db.fetch_one(
        "SELECT reference_mode FROM novels WHERE id = ?", ("legacy-reference",)
    ) == {"reference_mode": stored_mode}


def test_update_reference_mode_preserves_selection_and_allows_manual_empty(
    reference_settings_client,
):
    client = reference_settings_client
    created = client.post(
        "/api/novels/",
        json={"title": "切换参考模式", "reference_mode": "manual",
              "reference_ids": ["ref-a", "ref-b"]},
    )
    novel_id = created.json()["data"]["novel_id"]
    novel_url = f"/api/novels/{novel_id}"

    disabled = client.put(novel_url, json={"reference_mode": "off"})
    assert disabled.status_code == 200
    novel = client.get(novel_url).json()["data"]
    assert novel["reference_mode"] == "off"
    assert novel["reference_ids"] == "ref-a,ref-b"

    selection_changed = client.put(novel_url, json={"reference_ids": "ref-c, ref-c"})
    assert selection_changed.status_code == 200
    novel = client.get(novel_url).json()["data"]
    assert novel["reference_mode"] == "off"
    assert novel["reference_ids"] == "ref-c"

    empty_manual = client.put(
        novel_url, json={"reference_mode": "manual", "reference_ids": []}
    )
    assert empty_manual.status_code == 200
    novel = client.get(novel_url).json()["data"]
    assert novel["reference_mode"] == "manual"
    assert novel["reference_ids"] == ""


@pytest.mark.parametrize(
    "reference_ids", [["ref-a", "ref-b", "ref-c", "ref-d"], "a,b,c,d"]
)
def test_reference_selection_rejects_more_than_three_distinct_ids(
    reference_settings_client, reference_ids,
):
    client = reference_settings_client
    response = client.post(
        "/api/novels/",
        json={"title": "超过参考数量", "reference_mode": "manual",
              "reference_ids": reference_ids},
    )
    assert response.status_code == 422
    assert client.get("/api/novels/").json()["data"] == []

    created = client.post("/api/novels/", json={"title": "保留原有参考设置"})
    novel_id = created.json()["data"]["novel_id"]
    response = client.put(
        f"/api/novels/{novel_id}", json={"reference_ids": reference_ids}
    )
    assert response.status_code == 422
    novel = client.get(f"/api/novels/{novel_id}").json()["data"]
    assert novel["reference_mode"] == "auto"
    assert novel["reference_ids"] == ""


@pytest.mark.parametrize(
    "invalid_settings",
    [
        {"reference_mode": "invalid"},
        {"reference_mode": "AUTO"},
        {"reference_mode": ""},
        {"reference_ids": [1]},
        {"reference_ids": [None]},
        {"reference_ids": {"id": "ref-a"}},
        {"reference_ids": ["ref-a,ref-b"]},
    ],
)
def test_reference_settings_reject_invalid_input_without_partial_changes(
    reference_settings_client, invalid_settings,
):
    client = reference_settings_client
    invalid_create = client.post(
        "/api/novels/", json={"title": "无效参考设置", **invalid_settings}
    )
    assert invalid_create.status_code == 422
    assert client.get("/api/novels/").json()["data"] == []

    created = client.post(
        "/api/novels/", json={"title": "原小说", "reference_mode": "off"}
    )
    novel_id = created.json()["data"]["novel_id"]
    invalid_update = client.put(
        f"/api/novels/{novel_id}", json={"title": "不应写入", **invalid_settings}
    )
    assert invalid_update.status_code == 422
    novel = client.get(f"/api/novels/{novel_id}").json()["data"]
    assert novel["title"] == "原小说"
    assert novel["reference_mode"] == "off"


@pytest.mark.parametrize(
    ("settings", "expected_mode", "expected_ids"),
    [
        ({}, "auto", ""),
        ({"reference_ids": " ref-a,ref-b,ref-a "}, "manual", "ref-a,ref-b"),
        ({"reference_mode": "manual", "reference_ids": []}, "manual", ""),
        ({"reference_mode": "auto", "reference_ids": ["a", "b", "c"]},
         "auto", "a,b,c"),
        ({"reference_mode": "off", "reference_ids": ["ref-a"]}, "off", "ref-a"),
    ],
)
def test_new_novel_saves_explicit_reference_mode_and_accepts_legacy_csv(
    reference_settings_client, isolated_database, settings, expected_mode,
    expected_ids,
):
    created = reference_settings_client.post(
        "/api/novels/", json={"title": "新小说参考设置", **settings}
    )
    assert created.status_code == 200
    novel_id = created.json()["data"]["novel_id"]
    assert isolated_database.fetch_one(
        "SELECT reference_mode, reference_ids FROM novels WHERE id = ?", (novel_id,)
    ) == {"reference_mode": expected_mode, "reference_ids": expected_ids}


def test_recorded_reference_mode_migration_rejects_schema_drift(isolated_database):
    db = isolated_database
    connection = db.get_connection()
    connection.execute("ALTER TABLE novels DROP COLUMN reference_mode")
    connection.execute(
        "ALTER TABLE novels ADD COLUMN reference_mode TEXT DEFAULT 'auto'"
    )
    connection.commit()

    with pytest.raises(db.DatabaseMigrationError, match="字段定义不匹配"):
        db.init_db()


def test_reference_mode_migration_rolls_back_failed_validation(
    isolated_database, monkeypatch
):
    db = isolated_database
    connection = db.get_connection()
    connection.execute("ALTER TABLE novels DROP COLUMN reference_mode")
    connection.execute("DELETE FROM _migrations WHERE version = ?", (27,))
    connection.commit()

    def reject_reference_schema(cursor):
        raise db.DatabaseMigrationError("注入参考模式结构验证失败")

    monkeypatch.setitem(db._STRICT_MIGRATION_VALIDATORS, 27, reject_reference_schema)

    with pytest.raises(db.DatabaseMigrationError, match="v27"):
        db.init_db()

    assert "reference_mode" not in {
        row["name"] for row in connection.execute("PRAGMA table_info('novels')")
    }
    assert db.fetch_one(
        "SELECT version FROM _migrations WHERE version = ?", (27,)
    ) is None


def test_database_export_roundtrip_includes_recent_reference_settings(
    isolated_database, tmp_path
):
    db = isolated_database
    db.get_connection().execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.execute_query(
        """INSERT INTO novels (id, title, reference_mode, reference_ids)
           VALUES (?, ?, ?, ?)""",
        ("export-reference", "导出参考设置", "off", "ref-a,ref-b"),
    )

    exported_path = db.export_database(tmp_path / "reference-export.db")

    with sqlite3.connect(
        f"{exported_path.resolve().as_uri()}?mode=ro", uri=True
    ) as exported:
        row = exported.execute(
            "SELECT reference_mode, reference_ids FROM novels WHERE id = ?",
            ("export-reference",),
        ).fetchone()
    assert row == ("off", "ref-a,ref-b")

    db.execute_query(
        "UPDATE novels SET reference_mode = ?, reference_ids = ? WHERE id = ?",
        ("auto", "", "export-reference"),
    )
    assert db.import_database(exported_path) is True
    assert db.fetch_one(
        "SELECT reference_mode, reference_ids FROM novels WHERE id = ?",
        ("export-reference",),
    ) == {"reference_mode": "off", "reference_ids": "ref-a,ref-b"}


def test_database_export_rejects_current_database_path(isolated_database):
    db = isolated_database
    with pytest.raises(ValueError, match="当前数据库"):
        db.export_database(db.DB_PATH)
    assert db.fetch_one(
        "SELECT name FROM _migrations WHERE version = ?", (27,)
    ) == {"name": "novel_reference_mode"}
