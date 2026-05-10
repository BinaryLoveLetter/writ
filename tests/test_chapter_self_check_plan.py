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


def _insert_novel(db):
    novel_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO novels
           (id, title, author, genre, description, target_chapters, chapter_length, quality_threshold)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            novel_id,
            "自检计划测试",
            "测试作者",
            "玄幻",
            "用于自检计划测试",
            4,
            100,
            "严格模式",
        ),
    )
    return novel_id


def _insert_chapter(db, novel_id, number, content):
    db.execute_query(
        """INSERT INTO chapters
           (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(uuid.uuid4()), novel_id, number, f"第{number}章", content, len(content)),
    )


def _insert_self_check(db, novel_id, number, result, rating="good"):
    db.execute_query(
        """INSERT INTO chapter_self_checks
           (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (str(uuid.uuid4()), novel_id, number, result, rating),
    )


def test_self_check_plan_reports_missing_invalid_and_low_score_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_plan

    novel_id = _insert_novel(db)
    manuscript_text = "林测试站在山门前，夜风把衣角吹得猎猎作响。"
    _insert_chapter(db, novel_id, 1, manuscript_text)
    _insert_chapter(db, novel_id, 2, manuscript_text)
    _insert_chapter(db, novel_id, 3, manuscript_text)
    _insert_chapter(db, novel_id, 4, manuscript_text)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 92}, ensure_ascii=False), "good")
    _insert_self_check(db, novel_id, 2, "{bad json", "bad")
    _insert_self_check(db, novel_id, 3, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    plan = build_self_check_plan(novel_id)
    rendered = json.dumps(plan, ensure_ascii=False)
    by_number = {item["chapter_number"]: item for item in plan["chapters"]}

    assert plan["llm_calls"] is False
    assert plan["content_included"] is False
    assert plan["summary"]["total_chapters"] == 4
    assert plan["summary"]["checked_count"] == 3
    assert plan["summary"]["missing_count"] == 1
    assert plan["summary"]["invalid_count"] == 1
    assert plan["summary"]["low_score_count"] == 1
    assert by_number[1]["status"] == "ok"
    assert by_number[2]["status"] == "invalid"
    assert by_number[3]["status"] == "low_score"
    assert by_number[4]["status"] == "missing"
    assert manuscript_text not in rendered

    _reset_db_connection(db)


def test_self_check_plan_api_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "章节正文不应出现在计划里。")

    response = chapters.get_self_check_plan(novel_id)
    payload = json.dumps(response, ensure_ascii=False)

    assert response["success"] is True
    assert response["data"]["summary"]["missing_count"] == 1
    assert response["data"]["actions"][0]["requires_llm"] is True
    assert "章节正文不应出现在计划里" not in payload

    _reset_db_connection(db)


def test_self_check_queue_is_dry_run_and_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_queue

    novel_id = _insert_novel(db)
    manuscript_text = "章节正文不应出现在队列预览里。"
    _insert_chapter(db, novel_id, 1, manuscript_text)
    _insert_chapter(db, novel_id, 2, manuscript_text)
    _insert_chapter(db, novel_id, 3, manuscript_text)
    _insert_self_check(db, novel_id, 1, "{bad json", "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    queue = build_self_check_queue(novel_id, action_type="all", limit=10)
    payload = json.dumps(queue, ensure_ascii=False)
    by_number = {item["chapter_number"]: item for item in queue["items"]}

    assert queue["llm_calls"] is False
    assert queue["content_included"] is False
    assert queue["dry_run"] is True
    assert queue["summary"]["total_items"] == 3
    assert queue["summary"]["estimated_llm_calls"] == 2
    assert queue["summary"]["revision_count"] == 1
    assert by_number[1]["status"] == "invalid"
    assert by_number[1]["llm_required_for_next_step"] is True
    assert by_number[2]["status"] == "low_score"
    assert by_number[2]["requires_revision"] is True
    assert by_number[3]["status"] == "missing"
    assert manuscript_text not in payload

    _reset_db_connection(db)


def test_self_check_queue_api_filters_by_action_type(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "正文不返回。")
    _insert_chapter(db, novel_id, 2, "正文不返回。")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    response = chapters.get_self_check_queue(novel_id, action_type="revise_low_score_chapters")

    assert response["success"] is True
    assert response["data"]["action_type"] == "revise_low_score_chapters"
    assert response["data"]["summary"]["total_items"] == 1
    assert response["data"]["items"][0]["chapter_number"] == 2
    assert response["data"]["summary"]["estimated_llm_calls"] == 0

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_self_check_queue_execution_runs_missing_and_invalid_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation
    from web.api.services.chapter_self_check_plan import execute_self_check_queue

    novel_id = _insert_novel(db)
    manuscript_text = "批处理响应不应该返回这一段章节正文。"
    _insert_chapter(db, novel_id, 1, manuscript_text)
    _insert_chapter(db, novel_id, 2, manuscript_text)
    _insert_chapter(db, novel_id, 3, manuscript_text)
    _insert_self_check(db, novel_id, 1, "{bad json", "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    async def fake_llm_generate(_llm_client, **_kwargs):
        return "RAW_SELF_CHECK_TEXT\n目标明确 PASS\n综合判定 PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_llm_generate)

    result = await execute_self_check_queue(
        novel_id,
        action_type="all",
        limit=10,
        confirm_llm=True,
        max_llm_calls=3,
    )
    payload = json.dumps(result, ensure_ascii=False)
    by_number = {item["chapter_number"]: item for item in result["results"]}

    assert result["llm_calls"] is True
    assert result["content_included"] is False
    assert result["dry_run"] is False
    assert result["summary"]["completed_count"] == 2
    assert result["summary"]["skipped_count"] == 1
    assert result["summary"]["llm_calls_performed"] == 2
    assert by_number[1]["execution_status"] == "completed"
    assert by_number[2]["execution_status"] == "skipped"
    assert by_number[2]["reason"] == "requires_revision"
    assert by_number[3]["saved"] is True
    assert manuscript_text not in payload
    assert "RAW_SELF_CHECK_TEXT" not in payload

    records = db.fetch_all(
        "SELECT chapter_number, overall_rating, check_result FROM chapter_self_checks WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    assert [row["chapter_number"] for row in records] == [1, 2, 3]
    assert records[0]["overall_rating"] == "PASS"
    assert records[2]["overall_rating"] == "PASS"
    assert "RAW_SELF_CHECK_TEXT" in records[2]["check_result"]

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_self_check_queue_execute_api_requires_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from fastapi import HTTPException
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "确认前不应触发真实 LLM。")

    with pytest.raises(HTTPException) as exc_info:
        await chapters.execute_self_check_queue_route(
            novel_id,
            chapters.SelfCheckQueueExecuteRequest(
                action_type="run_missing_self_checks",
                limit=1,
                confirm_llm=False,
                max_llm_calls=1,
            ),
        )

    assert exc_info.value.status_code == 400
    assert "confirm_llm" in str(exc_info.value.detail)
    assert db.fetch_one("SELECT id FROM chapter_self_checks LIMIT 1") is None

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_low_score_revision_draft_is_draft_only_and_requires_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_content = "低分章节原文不应该被接口返回，也不应该被覆盖。"
    _insert_chapter(db, novel_id, 1, original_content)
    _insert_self_check(
        db,
        novel_id,
        1,
        json.dumps({"overall_score": 60, "fail_count": 2}, ensure_ascii=False),
        "bad",
    )

    async def fake_llm_generate(_llm_client, **_kwargs):
        return "这是只供人工确认的修订草稿。"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(chapter_self_check_plan, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(chapter_self_check_plan, "_llm_generate", fake_llm_generate)

    with pytest.raises(ValueError) as exc_info:
        await chapter_self_check_plan.create_low_score_revision_draft(
            novel_id,
            chapter_number=1,
            confirm_llm=False,
        )
    assert "confirm_llm" in str(exc_info.value)

    result = await chapter_self_check_plan.create_low_score_revision_draft(
        novel_id,
        chapter_number=1,
        confirm_llm=True,
    )
    payload = json.dumps(result, ensure_ascii=False)

    assert result["llm_calls"] is True
    assert result["saved"] is False
    assert result["draft_only"] is True
    assert result["original_content_included"] is False
    assert result["check_result_included"] is False
    assert result["draft_content_included"] is True
    assert result["draft_content"] == "这是只供人工确认的修订草稿。"
    assert original_content not in payload

    stored_chapter = db.fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert stored_chapter["content"] == original_content

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_draft_api_rejects_without_confirmation(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from fastapi import HTTPException
    from web.api.routes import chapters

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "低分章节原文。")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    with pytest.raises(HTTPException) as exc_info:
        await chapters.create_self_check_revision_draft_route(
            novel_id,
            chapters.LowScoreRevisionDraftRequest(chapter_number=1, confirm_llm=False),
        )

    assert exc_info.value.status_code == 400
    assert "confirm_llm" in str(exc_info.value.detail)

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_apply_revision_draft_saves_snapshot_reruns_check_and_excludes_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation, chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_content = "低分章节原文只应保存到本地快照，不应被应用接口返回。"
    draft_content = "这是确认后的修订正文，应该覆盖章节并触发复检。"
    _insert_chapter(db, novel_id, 1, original_content)
    _insert_self_check(
        db,
        novel_id,
        1,
        json.dumps({"overall_score": 60, "fail_count": 2}, ensure_ascii=False),
        "bad",
    )

    async def fake_self_check_llm(_llm_client, **_kwargs):
        return "目标明确 PASS\n综合判定 PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_self_check_llm)

    with pytest.raises(ValueError) as exc_info:
        await chapter_self_check_plan.apply_low_score_revision_draft(
            novel_id,
            chapter_number=1,
            draft_content=draft_content,
            confirm_apply=False,
            rerun_self_check=True,
            confirm_llm=True,
        )
    assert "confirm_apply" in str(exc_info.value)

    result = await chapter_self_check_plan.apply_low_score_revision_draft(
        novel_id,
        chapter_number=1,
        draft_content=draft_content,
        confirm_apply=True,
        rerun_self_check=True,
        confirm_llm=True,
    )
    payload = json.dumps(result, ensure_ascii=False)

    assert result["saved"] is True
    assert result["draft_applied"] is True
    assert result["snapshot_created"] is True
    assert result["rollback_available"] is True
    assert result["self_check_status"] == "completed"
    assert result["self_check"]["overall_rating"] == "PASS"
    assert result["passed_after_apply"] is True
    assert result["content_included"] is False
    assert result["original_content_included"] is False
    assert result["draft_content_included"] is False
    assert result["check_result_included"] is False
    assert original_content not in payload
    assert draft_content not in payload
    assert "目标明确 PASS" not in payload

    stored_chapter = db.fetch_one(
        "SELECT content, word_count FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert stored_chapter["content"] == draft_content
    assert stored_chapter["word_count"] == len(draft_content)

    snapshot = db.fetch_one(
        "SELECT * FROM chapter_revision_snapshots WHERE id = ?",
        (result["revision_id"],),
    )
    assert snapshot["before_content"] == original_content
    assert snapshot["after_content"] == draft_content
    assert snapshot["status"] == "applied"
    assert json.loads(snapshot["after_self_check"])["overall_rating"] == "PASS"

    _reset_db_connection(db)


def test_rollback_revision_restores_previous_content_and_marks_snapshot(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_content = "回滚后应该恢复的正文。"
    applied_content = "已经应用但需要回滚的修订正文。"
    _insert_chapter(db, novel_id, 1, applied_content)
    before_summary = {
        "overall_rating": "bad",
        "overall_score": 60,
        "fail_count": 2,
        "partial_count": 1,
        "checked_at": "2026-05-11T00:00:00Z",
    }
    chapter = db.fetch_one(
        "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    revision_id = "rev_test_rollback"
    db.execute_query(
        """INSERT INTO chapter_revision_snapshots
           (id, novel_id, chapter_id, chapter_number, title, before_content, after_content,
            before_word_count, after_word_count, before_self_check, after_self_check, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            revision_id,
            novel_id,
            chapter["id"],
            1,
            "第一章",
            original_content,
            applied_content,
            len(original_content),
            len(applied_content),
            json.dumps(before_summary, ensure_ascii=False),
            json.dumps({"overall_rating": "PASS", "overall_score": 92}, ensure_ascii=False),
            "applied",
        ),
    )

    with pytest.raises(ValueError) as exc_info:
        chapter_self_check_plan.rollback_chapter_revision(revision_id, confirm_rollback=False)
    assert "confirm_rollback" in str(exc_info.value)

    result = chapter_self_check_plan.rollback_chapter_revision(revision_id, confirm_rollback=True)
    payload = json.dumps(result, ensure_ascii=False)

    assert result["rolled_back"] is True
    assert result["self_check_restored"] is True
    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["check_result_included"] is False
    assert original_content not in payload
    assert applied_content not in payload

    restored = db.fetch_one(
        "SELECT content, word_count FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert restored["content"] == original_content
    assert restored["word_count"] == len(original_content)

    snapshot = db.fetch_one("SELECT status, rolled_back_at FROM chapter_revision_snapshots WHERE id = ?", (revision_id,))
    assert snapshot["status"] == "rolled_back"
    assert snapshot["rolled_back_at"]

    restored_check = db.fetch_one(
        "SELECT check_result, overall_rating FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    assert restored_check["overall_rating"] == "bad"
    assert json.loads(restored_check["check_result"])["source"] == "revision_rollback"

    _reset_db_connection(db)
