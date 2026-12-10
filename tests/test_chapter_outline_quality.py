import asyncio
import uuid

from fastapi import HTTPException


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
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "大纲质量测试", "测试作者", "玄幻", "用于大纲质量闸门测试", 2, 100, "标准模式"),
    )
    return novel_id


def _good_outline():
    return """第1章：名册缺页
本章目标：林测试决定调查名册缺页，必须拿到外门通行牌。
阻力/冲突：顾管事却锁上药堂，追兵阻止他离开。
新增信息：林测试发现第二枚朱砂指印，确认失踪师兄身份。
状态变化：他打开暗格拿到证据，撕开账页后被锁链扣在屋内。
代价/后果：他暴露行踪，欠下顾管事一个人情。
章尾钩子：门后有人问：你终于知道那个姓氏了？

第2章：河桥木牌
本章目标：林测试为了追回黑衣人的木牌，准备进入河桥暗洞。
阻力/冲突：黑衣人突然拦住退路，桥上追兵逼近。
新增信息：林测试发现桥下暗号，确认木牌来自外门旧案。
状态变化：他烧断湿绳拿到半块木牌，却失去铜钥匙。
代价/后果：他受伤暴露位置，顾管事的债务变成追杀令。
章尾钩子：水下传来脚步声，谁在桥洞里等他？"""


def test_parse_outline_sections_and_audit_contract_ready():
    from web.api.services.chapter_outline_quality import analyze_outline_text

    result = analyze_outline_text(_good_outline(), expected_chapters=2)

    assert len(result["sections"]) == 2
    assert result["sections"][0]["chapter_number"] == 1
    assert "名册缺页" in result["sections"][0]["outline"]
    assert "河桥木牌" not in result["sections"][0]["outline"]
    assert result["report"]["content_included"] is False
    assert result["report"]["passed"] is True


def test_outline_quality_blocks_generic_chapter_outline():
    from web.api.services.chapter_outline_quality import analyze_outline_text

    result = analyze_outline_text("第1章：推进主线\n推进主线并留下钩子", expected_chapters=1)
    blocker_codes = {
        issue["code"]
        for issue in result["report"]["issues"]
        if issue["severity"] == "blocker"
    }

    assert result["report"]["passed"] is False
    assert "outline.chapter_plan_missing_core_fields" in blocker_codes


def test_save_outline_saves_per_chapter_sections_and_locks_plan(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes.generator import SaveOutlineRequest, save_ai_outline

    novel_id = _insert_novel(db)
    response = asyncio.run(
        save_ai_outline(
            SaveOutlineRequest(
                novel_id=novel_id,
                outline_text=_good_outline(),
            )
        )
    )

    rows = db.fetch_all(
        "SELECT chapter_number, title, outline FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    plan_rows = db.fetch_all(
        "SELECT chapter_number, planned_goal, planned_obstacle, planned_hook FROM chapter_result_contracts WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )

    assert response["success"] is True
    assert response["data"]["outline_quality"]["passed"] is True
    assert [row["chapter_number"] for row in rows] == [1, 2]
    assert "名册缺页" in rows[0]["outline"]
    assert "河桥木牌" not in rows[0]["outline"]
    assert "河桥木牌" in rows[1]["outline"]
    assert len(plan_rows) == 2
    assert all(row["planned_goal"] and row["planned_obstacle"] and row["planned_hook"] for row in plan_rows)

    _reset_db_connection(db)


def test_save_outline_blocks_weak_outline_by_default(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes.generator import SaveOutlineRequest, save_ai_outline

    novel_id = _insert_novel(db)

    try:
        asyncio.run(
            save_ai_outline(
                SaveOutlineRequest(
                    novel_id=novel_id,
                    outline_text="第1章：推进主线\n推进主线并留下钩子",
                )
            )
        )
        raise AssertionError("weak outline should be blocked")
    except HTTPException as exc:
        assert exc.status_code == 422
        assert exc.detail["outline_quality"]["content_included"] is False

    rows = db.fetch_all("SELECT * FROM chapter_outlines WHERE novel_id = ?", (novel_id,))
    assert rows == []

    _reset_db_connection(db)
