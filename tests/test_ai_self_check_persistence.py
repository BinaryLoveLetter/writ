import json
import uuid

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


def _insert_novel_with_chapter(db):
    novel_id = str(uuid.uuid4())
    chapter_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "自检保存测试", "测试作者", "玄幻", "测试", 1, 1000, "标准模式"),
    )
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (chapter_id, novel_id, 1, "第一章", "林测试推开石门。", 8),
    )
    return novel_id, chapter_id


@pytest.mark.asyncio
async def test_ai_self_check_auto_saves_structured_result(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation

    novel_id, chapter_id = _insert_novel_with_chapter(db)

    async def fake_llm_generate(_llm_client, **_kwargs):
        return "目标明确 PASS\n冲突有效 PASS\n综合判定 PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_llm_generate)

    response = await ai_generation.self_check_chapter(
        ai_generation.SelfCheckRequest(
            content="林测试推开石门，发现新的试炼。",
            chapter_num=1,
            genre="玄幻",
            novel_id=novel_id,
            chapter_id=chapter_id,
        )
    )

    assert response["success"] is True
    assert response["data"]["saved"] is True
    assert response["data"]["overall_rating"] == "PASS"
    assert response["data"]["overall_score"] == 92.0

    record = db.fetch_one(
        "SELECT * FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert record is not None
    assert record["overall_rating"] == "PASS"
    payload = json.loads(record["check_result"])
    assert payload["overall_score"] == 92.0
    assert payload["source"] == "editor_self_check"
    assert "真实" not in json.dumps(payload, ensure_ascii=False)

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_ai_self_check_skips_save_without_novel_id(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation

    async def fake_llm_generate(_llm_client, **_kwargs):
        return "综合判定 PARTIAL\n目标 PARTIAL"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_llm_generate)

    response = await ai_generation.self_check_chapter(
        ai_generation.SelfCheckRequest(
            content="只有临时文本。",
            chapter_num=1,
            genre="玄幻",
            auto_save=True,
        )
    )

    assert response["success"] is True
    assert response["data"]["saved"] is False
    assert db.fetch_one("SELECT id FROM chapter_self_checks LIMIT 1") is None

    _reset_db_connection(db)
