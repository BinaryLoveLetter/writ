import asyncio
import json
import uuid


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
        (novel_id, "写入服务测试", "测试作者", "玄幻", "用于写入服务测试", 2, 100, "标准模式"),
    )
    return novel_id


def _valid_content(seed: str):
    return (
        f"{seed}发现名册缺页，决定把铜钥匙交给顾管事，拿到外门通行牌。\n"
        f"{seed}拒绝退回山门，打开暗格后又确认了第二枚朱砂指印。\n"
        f"{seed}因此暴露身份，被锁链扣在门内，门后有人问：你终于知道了吗？\n"
    ) * 4


def _contract_content():
    return (
        "林测试决定追查名册缺页，为了拿到外门通行牌，他把铜钥匙交给顾管事。\n"
        "可顾管事突然锁上药堂，追兵脚步停在门外，他因此暴露了朱砂指印。\n"
        "他发现第二枚指印来自失踪师兄，撕开账页后拿到新证据，却也被锁链扣在屋内。\n"
        "门后有人低声问：你终于知道那个姓氏了？"
    )


def _off_outline_content():
    return (
        "林测试决定追查河桥灯绳，为了拿到黑衣人的木牌，他在桥洞里躲开追兵。\n"
        "黑衣人突然阻止他离开，他发现桥下暗号，烧断湿绳后失去木牌。\n"
        "远处有人问：你还敢回来？"
    )


def _plan_outline():
    return (
        "林测试必须调查名册缺页，顾管事却锁上药堂阻止他交换铜钥匙。\n"
        "林测试发现第二枚朱砂指印，确认失踪师兄身份，打开暗格拿到证据，却暴露行踪。\n"
        "章尾锁链扣在屋内，门后有人问：你终于知道那个姓氏了？"
    )


def test_chapter_plan_contract_lock_persists_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_result_contract import (
        build_chapter_plan_contract,
        format_plan_contract_for_prompt,
        save_chapter_plan_contract_async,
    )

    novel_id = _insert_novel(db)
    outline = _plan_outline()

    result = asyncio.run(
        save_chapter_plan_contract_async(
            novel_id=novel_id,
            chapter_number=1,
            title="第一章 名册缺页",
            outline_text=outline,
        )
    )

    assert result["content_included"] is False
    assert result["passed"] is True
    assert all(result["field_status"].values())
    assert "名册缺页" not in json.dumps(result, ensure_ascii=False)

    row = db.fetch_one(
        """SELECT goal, obstacle, new_information, state_change, cost, hook,
                  planned_goal, planned_obstacle, planned_new_information,
                  planned_state_change, planned_cost, planned_hook
           FROM chapter_result_contracts
           WHERE novel_id = ? AND chapter_number = ?""",
        (novel_id, 1),
    )
    assert row is not None
    assert all(row[f"planned_{field}"] for field in ["goal", "obstacle", "new_information", "state_change", "cost", "hook"])
    assert all(row[field] == "" for field in ["goal", "obstacle", "new_information", "state_change", "cost", "hook"])

    prompt_block = format_plan_contract_for_prompt(
        build_chapter_plan_contract(
            novel_id=novel_id,
            chapter_number=1,
            title="第一章 名册缺页",
            outline_text=outline,
        )
    )
    assert "写前章节契约" in prompt_block
    assert "名册缺页" in prompt_block
    assert "不要输出清单" in prompt_block

    _reset_db_connection(db)


def test_chapter_write_service_persists_result_contract(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_write_service import save_chapter_content_async

    novel_id = _insert_novel(db)
    content = _contract_content()

    result = asyncio.run(
        save_chapter_content_async(
            novel_id=novel_id,
            chapter_number=1,
            title="第一章 名册缺页",
            content=content,
        )
    )

    contract = result["chapter_result_contract"]
    assert contract["content_included"] is False
    assert contract["passed"] is True
    assert all(contract["field_status"].values())

    row = db.fetch_one(
        "SELECT goal, obstacle, new_information, state_change, cost, hook FROM chapter_result_contracts WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert row is not None
    assert all(row[field] for field in row.keys())

    _reset_db_connection(db)


def test_chapter_write_service_reports_outline_misalignment(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_write_service import (
        ChapterContractBlockedError,
        save_chapter_content_async,
    )

    novel_id = _insert_novel(db)
    db.execute_query(
        """INSERT INTO chapter_outlines
           (id, novel_id, chapter_number, title, outline)
           VALUES (?, ?, ?, ?, ?)""",
        (
            str(uuid.uuid4()),
            novel_id,
            1,
            "第一章 名册缺页",
            "林测试必须调查名册缺页，向顾管事交换铜钥匙，确认第二枚朱砂指印，章尾被锁链扣在药堂。",
        ),
    )

    try:
        asyncio.run(
            save_chapter_content_async(
                novel_id=novel_id,
                chapter_number=1,
                title="第一章 名册缺页",
                content=_off_outline_content(),
            )
        )
        raise AssertionError("outline misalignment should be blocked before save")
    except ChapterContractBlockedError as exc:
        codes = {issue["code"] for issue in exc.report["issues"]}
        assert exc.report["content_included"] is False
        assert "chapter_contract.outline_misaligned" in codes

    rows = db.fetch_all("SELECT chapter_number FROM chapters WHERE novel_id = ?", (novel_id,))
    assert rows == []

    _reset_db_connection(db)


def test_chapter_write_service_blocks_missing_result_contract_core(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_write_service import (
        ChapterContractBlockedError,
        save_chapter_content_async,
    )

    novel_id = _insert_novel(db)

    try:
        asyncio.run(
            save_chapter_content_async(
                novel_id=novel_id,
                chapter_number=1,
                title="第一章 空镜",
                content="青灰帘布贴着窗沿，旧杯压住账页，屋角灯影斜斜落在地面。",
            )
        )
        raise AssertionError("missing core result contract should be blocked")
    except ChapterContractBlockedError as exc:
        codes = {issue["code"] for issue in exc.report["issues"]}
        assert exc.report["content_included"] is False
        assert "chapter_contract.missing_core_fields" in codes

    rows = db.fetch_all("SELECT chapter_number FROM chapters WHERE novel_id = ?", (novel_id,))
    assert rows == []

    _reset_db_connection(db)


def test_chapter_write_service_contract_override_saves_and_reports(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_write_service import save_chapter_content_async

    novel_id = _insert_novel(db)
    result = asyncio.run(
        save_chapter_content_async(
            novel_id=novel_id,
            chapter_number=1,
            title="第一章 空镜",
            content="青灰帘布贴着窗沿，旧杯压住账页，屋角灯影斜斜落在地面。",
            allow_contract_override=True,
        )
    )

    assert result["chapter_contract_gate"]["passed"] is False
    assert any(
        issue["code"] == "chapter_contract.missing_core_fields"
        for issue in result["chapter_contract_gate"]["issues"]
    )
    rows = db.fetch_all("SELECT chapter_number FROM chapters WHERE novel_id = ?", (novel_id,))
    assert [row["chapter_number"] for row in rows] == [1]

    _reset_db_connection(db)


def test_chapter_write_service_blocks_duplicate_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_write_service import (
        ChapterIntegrityBlockedError,
        save_chapter_content_async,
    )

    novel_id = _insert_novel(db)
    content = _valid_content("林测试")

    asyncio.run(
        save_chapter_content_async(
            novel_id=novel_id,
            chapter_number=1,
            title="第一章 名册",
            content=content,
        )
    )

    try:
        asyncio.run(
            save_chapter_content_async(
                novel_id=novel_id,
                chapter_number=2,
                title="第二章 名册",
                content=content,
            )
        )
        raise AssertionError("duplicate content should be blocked")
    except ChapterIntegrityBlockedError as exc:
        assert exc.report["content_included"] is False
        assert any(issue["code"] == "manuscript.duplicate_content" for issue in exc.report["issues"])

    rows = db.fetch_all("SELECT chapter_number FROM chapters WHERE novel_id = ? ORDER BY chapter_number", (novel_id,))
    assert [row["chapter_number"] for row in rows] == [1]

    _reset_db_connection(db)
