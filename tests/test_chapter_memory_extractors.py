import json
import uuid
import pytest

from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_memory_extractors import extract_character_states, extract_foreshadowing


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


def _insert_novel(db):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "记忆抽取测试", "测试作者", "玄幻", "测试", 2, 1000),
    )
    return novel_id


def _insert_character(db, novel_id, name):
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role)
           VALUES (?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, name, "主角"),
    )


def test_extract_character_states_writes_and_merges_memory(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "林轩")
    db.execute_query(
        """INSERT INTO novel_memory
           (novel_id, memory_type, memory_key, memory_data)
           VALUES (?, ?, ?, ?)""",
        (
            novel_id,
            "character_states",
            "char_state_林轩",
            json.dumps(
                {
                    "character_name": "林轩",
                    "last_updated_chapter": 1,
                    "changes": {"受伤": "林轩此前受伤"},
                },
                ensure_ascii=False,
            ),
        ),
    )

    extract_character_states(novel_id, 2, "林轩在危急关头突破境界，并获得青玉令。")
    row = db.fetch_one(
        'SELECT memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = "character_states" AND memory_key = ?',
        (novel_id, "char_state_林轩"),
    )
    payload = json.loads(row["memory_data"])

    assert payload["last_updated_chapter"] == 2
    assert "受伤" in payload["changes"]
    assert "突破" in payload["changes"]
    assert "获得" in payload["changes"]
    _reset_db_connection(db)


def test_extract_foreshadowing_writes_auto_memory(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)

    extract_foreshadowing(novel_id, 3, "石门背后似乎暗藏神秘纹路，众人都觉得不简单。")
    row = db.fetch_one(
        'SELECT memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = "foreshadowing" AND memory_key = ?',
        (novel_id, "fs_auto_3"),
    )
    payload = json.loads(row["memory_data"])

    assert payload["chapter_planted"] == 3
    assert payload["status"] == "planted"
    assert payload["source"] == "auto_extracted"
    assert "神秘" in payload["description"]
    _reset_db_connection(db)


def test_legacy_engine_memory_extractor_entrypoints_still_work(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "林轩")

    ChapterGenerationEngine._extract_character_states(novel_id, 4, "林轩重伤之后终于觉醒。")
    ChapterGenerationEngine._extract_foreshadowing(novel_id, 4, "他若有所思地看向背后阴影。")
    rows = db.fetch_all(
        "SELECT memory_type, memory_key FROM novel_memory WHERE novel_id = ? ORDER BY memory_type, memory_key",
        (novel_id,),
    )

    assert [dict(row) for row in rows] == [
        {"memory_type": "character_states", "memory_key": "char_state_林轩"},
        {"memory_type": "foreshadowing", "memory_key": "fs_auto_4"},
    ]
    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_memory_context_uses_semantic_search_for_vector_recall(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    db.execute_query(
        """INSERT INTO chapter_outlines
           (id, novel_id, chapter_number, title, outline)
           VALUES (?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, 1, "旧碑裂响", "旧碑裂开，露出宗门秘辛。"),
    )

    from web.api.services import vector_search
    from web.api.services.memory_system import NovelMemorySystem

    captured = {}

    def fake_semantic_search(query, n_results=50, filter_analyzed=False, genre=None, min_words=0):
        captured["query"] = query
        captured["n_results"] = n_results
        return [
            {"title": "参考一", "summary": "宗门秘辛需要逐步揭开。"},
            {"title": "参考二", "preview": "旧碑之下藏着被抹去的试炼记录。"},
        ]

    monkeypatch.setattr(vector_search, "semantic_search", fake_semantic_search)

    context = await NovelMemorySystem(novel_id).build_context(1)

    assert captured == {"query": "旧碑裂开，露出宗门秘辛。", "n_results": 3}
    assert "宗门秘辛需要逐步揭开" in context["vector_recall"]
    assert "旧碑之下藏着被抹去的试炼记录" in context["vector_recall"]
    _reset_db_connection(db)
