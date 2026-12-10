import pytest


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


def test_all_presets_include_observation_case_outlines_and_concept_cards():
    from web.api.services.prompts import get_all_presets

    presets = get_all_presets()

    assert len(presets["observation_case_outlines"]) == 210
    assert presets["observation_case_outlines"][0]["title"] == "抢走橡皮的那一刻没人觉得自己错了"
    assert len(presets["observation_concept_cards"]) >= 5
    assert presets["observation_concept_cards"][0]["concept_name"] == "同伴排斥"


@pytest.mark.asyncio
async def test_observation_preset_routes_return_structured_data():
    from web.api.routes.presets import (
        get_observation_case_outlines,
        get_observation_concept_cards,
        get_quick_setup,
    )

    outlines = await get_observation_case_outlines()
    cards = await get_observation_concept_cards()
    quick_setup = await get_quick_setup("纪实")

    assert outlines["success"] is True
    assert len(outlines["data"]) == 210
    assert cards["success"] is True
    assert any(card["concept_name"] == "补偿心理" for card in cards["data"])
    assert quick_setup["data"]["recommended_volume_preset"] == "持刃观生观察录(210篇)"


@pytest.mark.asyncio
async def test_apply_observation_case_outlines_to_novel_preserves_existing_by_default(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes.presets import apply_observation_case_outlines

    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("novel-observation", "持刃观生", "测试", "纪实", 210, 3000),
    )

    first = await apply_observation_case_outlines("novel-observation")
    assert first["success"] is True
    assert first["data"]["inserted"] == 210

    rows = db.fetch_all(
        "SELECT chapter_number, title, outline, word_count_target FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        ("novel-observation",),
    )
    assert len(rows) == 210
    assert rows[0]["title"] == "抢走橡皮的那一刻没人觉得自己错了"
    assert rows[-1]["chapter_number"] == 210
    assert rows[-1]["title"] == "万物归寂"

    db.execute_query(
        "UPDATE chapter_outlines SET title = ? WHERE novel_id = ? AND chapter_number = ?",
        ("人工改过的标题", "novel-observation", 1),
    )

    second = await apply_observation_case_outlines("novel-observation")
    assert second["data"]["inserted"] == 0
    assert second["data"]["skipped"] == 210
    assert db.fetch_one(
        "SELECT title FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        ("novel-observation", 1),
    )["title"] == "人工改过的标题"

    third = await apply_observation_case_outlines("novel-observation", replace_existing=True)
    assert third["data"]["updated"] == 210
    assert db.fetch_one(
        "SELECT title FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
        ("novel-observation", 1),
    )["title"] == "抢走橡皮的那一刻没人觉得自己错了"

    _reset_db_connection(db)
