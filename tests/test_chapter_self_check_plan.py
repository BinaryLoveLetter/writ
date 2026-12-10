import asyncio
import json
import uuid

import pytest

from web.api.services.check import _executor as check_executor
from web.api.services.check import _lease as check_lease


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


def _contract_ready_revision_text(label="修订"):
    if "第二" in label or " two" in label or label.endswith("two"):
        return (
            f"{label}决定连夜潜入矿栈，为了救出被押账房，他用假账册换走守卫钥牌。\n"
            f"可矿灯突然熄灭，巡矿使带人封住暗梯，他因此失去退路并被迫亮出黑铁令。\n"
            f"他发现炉底藏着盐税密匣，撬开铜封后拿到新证词，却也确认账房已经投向敌营。\n"
            f"井口传来熟悉的笑声：你救的人，真的还站在你这边吗？"
        )
    return (
        f"{label}决定追查名册缺页，为了拿到外门通行牌，他把铜钥匙交给顾管事。\n"
        f"可顾管事突然锁上药堂，追兵脚步停在门外，他因此暴露了朱砂指印。\n"
        f"他发现第二枚指印来自失踪师兄，撕开账页后拿到新证据，却也被锁链扣在屋内。\n"
        f"门后有人低声问：你终于知道那个姓氏了？"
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


def test_self_check_plan_includes_story_scale_health_action_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_plan

    novel_id = _insert_novel(db)
    manuscript_text = "阶段体检计划不应返回章节正文。"
    for number in range(1, 5):
        _insert_chapter(db, novel_id, number, manuscript_text)
        _insert_self_check(db, novel_id, number, json.dumps({"overall_score": 95}, ensure_ascii=False), "good")

    plan = build_self_check_plan(novel_id)
    payload = json.dumps(plan, ensure_ascii=False)

    assert plan["summary"]["stage_health_action_count"] == 1
    assert plan["story_scale_health"]["mode"] == "short_form"
    assert plan["stage_health_actions"][0]["type"] == "run_story_scale_health_review"
    assert plan["stage_health_actions"][0]["requires_llm"] is False
    assert plan["summary"]["needs_action"] is True
    assert manuscript_text not in payload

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


def test_revision_batch_event_store_redacts_sensitive_metadata(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    db.execute_query(
        """INSERT INTO chapter_revision_batches
           (id, novel_id, status, total_items, content_included)
           VALUES (?, ?, ?, ?, ?)""",
        ("rev-batch-events", novel_id, "running", 1, 0),
    )

    event = chapter_self_check_plan.record_revision_batch_event(
        "rev-batch-events",
        "revision_item_failed",
        novel_id=novel_id,
        severity="error",
        chapter_number=1,
        message=" ".join(["Bearer", "revision-batch-token"]),
        payload={"api_key": "fake-key", "reason": "timeout"},
    )
    events = chapter_self_check_plan.list_revision_batch_events(novel_id=novel_id, limit=5)
    payload = json.dumps(events, ensure_ascii=False)

    assert event["message"] == "[redacted-secret]"
    assert events[0]["event_type"] == "revision_item_failed"
    assert events[0]["severity"] == "error"
    assert events[0]["chapter_number"] == 1
    assert events[0]["message"] == "[redacted-secret]"
    assert events[0]["payload"]["api_key"] == "[redacted-secret]"
    assert "revision-batch-token" not in payload
    assert "fake-key" not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_prepared_revision_batch_records_append_only_events(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "append-only original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    async def fake_create_revision_draft(_novel_id, *, chapter_number, confirm_llm):
        return {
            "chapter_number": chapter_number,
            "draft_content": "append-only revised content",
        }

    async def fake_apply_revision_draft(
        _novel_id,
        *,
        chapter_number,
        draft_content,
        confirm_apply,
        rerun_self_check,
        confirm_llm,
    ):
        return {
            "chapter_id": f"chapter-{chapter_number}",
            "chapter_number": chapter_number,
            "title": f"Chapter {chapter_number}",
            "revision_id": f"revision-{chapter_number}",
            "saved": True,
            "snapshot_created": True,
            "rollback_available": True,
            "passed_after_apply": True,
            "self_check_status": "completed",
            "self_check": {
                "overall_score": 92,
                "overall_rating": "PASS",
            },
        }

    monkeypatch.setattr(check_executor, "create_low_score_revision_draft", fake_create_revision_draft)
    monkeypatch.setattr(check_executor, "apply_low_score_revision_draft", fake_apply_revision_draft)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    completed = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    events = chapter_self_check_plan.list_revision_batch_events(batch_id=started["batch_id"], limit=20)
    event_types = [event["event_type"] for event in events]

    assert completed["status"] == "completed"
    assert "revision_batch_prepared" in event_types
    assert "revision_batch_running" in event_types
    assert "revision_item_running" in event_types
    assert "revision_item_completed" in event_types
    assert "revision_batch_completed" in event_types
    assert all("draft_content" not in json.dumps(event, ensure_ascii=False) for event in events)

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
    assert queue["summary"]["estimated_revision_llm_calls"] == 2
    assert queue["summary"]["estimated_total_llm_calls"] == 4
    assert queue["summary"]["requires_user_confirmation"] is True
    assert queue["summary"]["revision_count"] == 1
    assert by_number[1]["status"] == "invalid"
    assert by_number[1]["llm_required_for_next_step"] is True
    assert by_number[2]["status"] == "low_score"
    assert by_number[2]["requires_revision"] is True
    assert by_number[3]["status"] == "missing"
    assert manuscript_text not in payload

    _reset_db_connection(db)


def test_self_check_queue_can_preview_stage_health_action_without_llm(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services.chapter_self_check_plan import build_self_check_queue

    novel_id = _insert_novel(db)
    manuscript_text = "阶段体检队列不应返回章节正文。"
    for number in range(1, 5):
        _insert_chapter(db, novel_id, number, manuscript_text)
        _insert_self_check(db, novel_id, number, json.dumps({"overall_score": 95}, ensure_ascii=False), "good")

    queue = build_self_check_queue(novel_id, action_type="run_story_scale_health_review", limit=10)
    payload = json.dumps(queue, ensure_ascii=False)

    assert queue["action_type"] == "run_story_scale_health_review"
    assert queue["summary"]["total_items"] == 0
    assert queue["summary"]["stage_health_action_count"] == 1
    assert queue["summary"]["estimated_total_llm_calls"] == 0
    assert queue["summary"]["requires_user_confirmation"] is False
    assert queue["items"] == []
    assert queue["stage_health_actions"][0]["type"] == "run_story_scale_health_review"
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

    monkeypatch.setattr(check_executor, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(check_executor, "_llm_generate", fake_llm_generate)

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
    draft_content = _contract_ready_revision_text("确认后的修订正文")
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


@pytest.mark.asyncio
async def test_low_score_revision_batch_applies_multiple_chapters_with_metadata_only_results(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation, chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_one = "第一章低分原文不应出现在批量响应里。"
    original_two = "第二章低分原文不应出现在批量响应里。"
    first_revision = _contract_ready_revision_text("第一章批量修订正文")
    second_revision = _contract_ready_revision_text("第二章批量修订正文")
    _insert_chapter(db, novel_id, 1, original_one)
    _insert_chapter(db, novel_id, 2, original_two)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60, "fail_count": 2}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62, "fail_count": 1}, ensure_ascii=False), "bad")

    async def fake_revision_llm(_llm_client, **kwargs):
        prompt = kwargs.get("prompt") or ""
        if "Current chapter:" in prompt:
            if "第一章" in prompt:
                return first_revision
            return second_revision
        return "目标明确 PASS\n综合判定 PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(check_executor, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(check_executor, "_llm_generate", fake_revision_llm)
    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_revision_llm)

    result = await chapter_self_check_plan.execute_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
        auto_apply=True,
        rerun_self_check=True,
    )
    payload = json.dumps(result, ensure_ascii=False)

    assert result["status"] == "completed"
    assert result["content_included"] is False
    assert result["draft_content_included"] is False
    assert result["check_result_included"] is False
    assert result["summary"]["total_items"] == 2
    assert result["summary"]["completed_count"] == 2
    assert result["summary"]["llm_calls_performed"] == 4
    assert result["summary"]["rollback_available_count"] == 2
    assert result["summary"]["passed_count"] == 2
    assert all(item["execution_status"] == "completed" for item in result["results"])
    assert all(item["revision_id"] for item in result["results"])
    assert original_one not in payload
    assert original_two not in payload
    assert "第一章批量修订正文" not in payload
    assert "第二章批量修订正文" not in payload
    assert "目标明确 PASS" not in payload

    snapshots = db.fetch_all(
        "SELECT id, before_content, after_content, status FROM chapter_revision_snapshots WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    assert len(snapshots) == 2
    assert snapshots[0]["before_content"] == original_one
    assert snapshots[0]["after_content"] == first_revision

    batch = db.fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (result["batch_id"],))
    assert batch["status"] == "completed"
    assert batch["completed_count"] == 2
    assert batch["llm_calls_performed"] == 4

    batch_items = db.fetch_all(
        "SELECT execution_status, revision_id FROM chapter_revision_batch_items WHERE batch_id = ? ORDER BY chapter_number",
        (result["batch_id"],),
    )
    assert [item["execution_status"] for item in batch_items] == ["completed", "completed"]
    assert all(item["revision_id"] for item in batch_items)

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_requires_confirmation_and_llm_call_guard(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "低分章节正文。")
    _insert_chapter(db, novel_id, 2, "低分章节正文。")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 61}, ensure_ascii=False), "bad")

    with pytest.raises(ValueError) as exc_info:
        await chapter_self_check_plan.execute_low_score_revision_batch(
            novel_id,
            limit=1,
            confirm_llm=False,
            max_llm_calls=2,
        )
    assert "confirm_llm" in str(exc_info.value)

    with pytest.raises(ValueError) as exc_info:
        await chapter_self_check_plan.execute_low_score_revision_batch(
            novel_id,
            limit=2,
            confirm_llm=True,
            max_llm_calls=2,
            rerun_self_check=True,
        )
    assert "max_llm_calls" in str(exc_info.value)

    assert db.fetch_one("SELECT id FROM chapter_revision_batches LIMIT 1") is None
    assert db.fetch_one("SELECT id FROM chapter_revision_snapshots LIMIT 1") is None

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_isolates_failed_chapter(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation, chapter_self_check_plan

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "第一章低分原文。")
    _insert_chapter(db, novel_id, 2, "第二章低分原文。")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    async def fake_revision_llm(_llm_client, **kwargs):
        prompt = kwargs.get("prompt") or ""
        if "Current chapter:" in prompt and "第二章" in prompt:
            raise RuntimeError("mock chapter 2 failed")
        if "Current chapter:" in prompt:
            return _contract_ready_revision_text("第一章成功修订正文")
        return "目标明确 PASS\n综合判定 PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(check_executor, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(check_executor, "_llm_generate", fake_revision_llm)
    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_revision_llm)

    result = await chapter_self_check_plan.execute_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )
    by_number = {item["chapter_number"]: item for item in result["results"]}

    assert result["status"] == "completed_with_issues"
    assert result["summary"]["completed_count"] == 1
    assert result["summary"]["failed_count"] == 1
    assert by_number[1]["execution_status"] == "completed"
    assert by_number[2]["execution_status"] == "failed"
    assert by_number[2]["error"] == "RuntimeError: details redacted"

    snapshots = db.fetch_all("SELECT chapter_number FROM chapter_revision_snapshots WHERE novel_id = ?", (novel_id,))
    assert [item["chapter_number"] for item in snapshots] == [1]

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_prepared_revision_batch_runs_as_background_status_flow(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation, chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_one = "background batch low score original one"
    original_two = "background batch low score original two"
    _insert_chapter(db, novel_id, 1, original_one)
    _insert_chapter(db, novel_id, 2, original_two)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")
    background_one_revision = _contract_ready_revision_text("background batch revised content one")
    background_two_revision = _contract_ready_revision_text("background batch revised content two")

    async def fake_revision_llm(_llm_client, **kwargs):
        prompt = kwargs.get("prompt") or ""
        if "Current chapter:" in prompt:
            if "original one" in prompt:
                return background_one_revision
            return background_two_revision
        return "target clear PASS\noverall PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(check_executor, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(check_executor, "_llm_generate", fake_revision_llm)
    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_revision_llm)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
        auto_apply=True,
        rerun_self_check=True,
    )
    started_payload = json.dumps(started, ensure_ascii=False)

    assert started["status"] == "pending"
    assert started["summary"]["total_items"] == 2
    assert started["summary"]["pending_count"] == 2
    assert started["summary"]["estimated_llm_calls"] == 4
    assert all(item["execution_status"] == "pending" for item in started["results"])
    assert original_one not in started_payload
    assert original_two not in started_payload

    completed = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    completed_payload = json.dumps(completed, ensure_ascii=False)

    assert completed["status"] == "completed"
    assert completed["summary"]["completed_count"] == 2
    assert completed["summary"]["pending_count"] == 0
    assert completed["summary"]["llm_calls_performed"] == 4
    assert completed["summary"]["rollback_available_count"] == 2
    assert all(item["execution_status"] == "completed" for item in completed["results"])
    assert original_one not in completed_payload
    assert original_two not in completed_payload
    assert "background batch revised content" not in completed_payload
    assert "target clear PASS" not in completed_payload

    loaded = chapter_self_check_plan.get_low_score_revision_batch(started["batch_id"])
    assert loaded["status"] == "completed"
    assert loaded["summary"]["completed_count"] == 2

    _reset_db_connection(db)


def test_cancel_prepared_revision_batch_skips_pending_items_without_content(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_one = "cancel batch original one"
    original_two = "cancel batch original two"
    _insert_chapter(db, novel_id, 1, original_one)
    _insert_chapter(db, novel_id, 2, original_two)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )

    with pytest.raises(ValueError) as exc_info:
        chapter_self_check_plan.cancel_low_score_revision_batch(
            started["batch_id"],
            confirm_cancel=False,
        )
    assert "confirm_cancel" in str(exc_info.value)

    cancelled = chapter_self_check_plan.cancel_low_score_revision_batch(
        started["batch_id"],
        confirm_cancel=True,
    )
    payload = json.dumps(cancelled, ensure_ascii=False)

    assert cancelled["status"] == "cancelled"
    assert cancelled["summary"]["skipped_count"] == 2
    assert cancelled["summary"]["pending_count"] == 0
    assert all(item["execution_status"] == "skipped" for item in cancelled["results"])
    assert original_one not in payload
    assert original_two not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_worker_schedules_once_and_recovers_pending_batches(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "worker pending original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    run_calls = []
    release_run = asyncio.Event()

    async def fake_run_prepared(batch_id, *, lease_owner=None):
        if lease_owner:
            chapter_self_check_plan.release_revision_batch_lease(
                batch_id,
                lease_owner=lease_owner,
            )
        run_calls.append(batch_id)
        await release_run.wait()
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id)

    monkeypatch.setattr(chapter_self_check_plan, "run_prepared_low_score_revision_batch", fake_run_prepared)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    worker = RevisionBatchWorker()

    assert worker.schedule(started["batch_id"]) is True
    assert worker.schedule(started["batch_id"]) is False
    await asyncio.sleep(0)
    assert run_calls == [started["batch_id"]]
    assert worker.running_batch_ids() == [started["batch_id"]]

    release_run.set()
    await worker.wait_for_idle()
    assert worker.running_batch_ids() == []

    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'pending', updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (started["batch_id"],),
    )
    release_run = asyncio.Event()
    recovered = await worker.recover_pending_batches()
    assert recovered == [started["batch_id"]]
    release_run.set()
    await worker.wait_for_idle()

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_worker_lease_blocks_second_worker(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "worker lease original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    run_calls = []
    release_run = asyncio.Event()

    async def fake_run_prepared(batch_id, *, lease_owner=None):
        run_calls.append((batch_id, lease_owner))
        await release_run.wait()
        chapter_self_check_plan.release_revision_batch_lease(
            batch_id,
            lease_owner=lease_owner,
        )
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id)

    monkeypatch.setattr(chapter_self_check_plan, "run_prepared_low_score_revision_batch", fake_run_prepared)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    first_worker = RevisionBatchWorker()
    second_worker = RevisionBatchWorker()

    assert first_worker.schedule(started["batch_id"]) is True
    assert second_worker.schedule(started["batch_id"]) is False
    await asyncio.sleep(0)

    leased = chapter_self_check_plan.get_low_score_revision_batch(started["batch_id"])
    assert leased["lease"]["leased"] is True
    assert len(run_calls) == 1
    assert run_calls[0][0] == started["batch_id"]
    assert run_calls[0][1]

    release_run.set()
    await first_worker.wait_for_idle()
    released = chapter_self_check_plan.get_low_score_revision_batch(started["batch_id"])

    assert released["lease"]["leased"] is False
    assert first_worker.running_batch_ids() == []
    assert second_worker.running_batch_ids() == []

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_worker_heartbeats_lease_during_long_run(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "worker heartbeat original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    run_started = asyncio.Event()
    release_run = asyncio.Event()
    heartbeat_calls = []
    original_refresh = chapter_self_check_plan.refresh_revision_batch_lease

    def tracking_refresh(batch_id, *, lease_owner, ttl_seconds=chapter_self_check_plan.REVISION_BATCH_LEASE_SECONDS):
        heartbeat_calls.append((batch_id, lease_owner))
        return original_refresh(batch_id, lease_owner=lease_owner, ttl_seconds=ttl_seconds)

    async def fake_run_prepared(batch_id, *, lease_owner=None):
        run_started.set()
        await release_run.wait()
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id)

    monkeypatch.setattr(chapter_self_check_plan, "refresh_revision_batch_lease", tracking_refresh)
    monkeypatch.setattr(chapter_self_check_plan, "run_prepared_low_score_revision_batch", fake_run_prepared)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    worker = RevisionBatchWorker(lease_heartbeat_interval=5)
    worker._lease_heartbeat_interval = 0.01

    assert worker.schedule(started["batch_id"]) is True
    await run_started.wait()
    await asyncio.sleep(0.04)

    assert heartbeat_calls
    assert heartbeat_calls[-1][0] == started["batch_id"]
    assert heartbeat_calls[-1][1]

    release_run.set()
    await worker.wait_for_idle()

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_worker_recovers_stale_running_batches(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "worker stale original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    run_calls = []

    async def fake_run_prepared(batch_id, *, lease_owner=None):
        if lease_owner:
            chapter_self_check_plan.release_revision_batch_lease(
                batch_id,
                lease_owner=lease_owner,
            )
        run_calls.append(batch_id)
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id)

    monkeypatch.setattr(chapter_self_check_plan, "run_prepared_low_score_revision_batch", fake_run_prepared)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    item = db.fetch_one(
        "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ?",
        (started["batch_id"],),
    )
    old_timestamp = "2000-01-01T00:00:00Z"
    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'running', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, started["batch_id"]),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, item["id"]),
    )

    worker = RevisionBatchWorker()
    recovered = await worker.recover_pending_batches()
    await worker.wait_for_idle()
    loaded = chapter_self_check_plan.get_low_score_revision_batch(started["batch_id"])

    assert recovered == [started["batch_id"]]
    assert run_calls == [started["batch_id"]]
    assert loaded["status"] == "pending"
    assert loaded["results"][0]["execution_status"] == "pending"

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_revision_batch_worker_skips_active_lease_during_recovery(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan
    from web.api.services.revision_batch_worker import RevisionBatchWorker

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "worker active lease original")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")

    run_calls = []

    async def fake_run_prepared(batch_id, *, lease_owner=None):
        run_calls.append((batch_id, lease_owner))
        return chapter_self_check_plan.get_low_score_revision_batch(batch_id)

    monkeypatch.setattr(chapter_self_check_plan, "run_prepared_low_score_revision_batch", fake_run_prepared)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=1,
        confirm_llm=True,
        max_llm_calls=2,
    )
    item = db.fetch_one(
        "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ?",
        (started["batch_id"],),
    )
    old_timestamp = "2000-01-01T00:00:00Z"
    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'running', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, started["batch_id"]),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, item["id"]),
    )
    assert chapter_self_check_plan.acquire_revision_batch_lease(
        started["batch_id"],
        lease_owner="active-worker",
        ttl_seconds=120,
    ) is True

    worker = RevisionBatchWorker()
    recovered = await worker.recover_pending_batches()
    loaded = chapter_self_check_plan.get_low_score_revision_batch(started["batch_id"])

    assert recovered == []
    assert run_calls == []
    assert loaded["recoverable"] is False
    assert loaded["lease"]["leased"] is True

    chapter_self_check_plan.release_revision_batch_lease(
        started["batch_id"],
        lease_owner="active-worker",
    )
    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_cancel_running_revision_batch_stops_before_next_item(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "running cancel original one")
    _insert_chapter(db, novel_id, 2, "running cancel original two")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    draft_started = asyncio.Event()
    release_draft = asyncio.Event()
    applied_chapters = []

    async def fake_create_revision_draft(_novel_id, *, chapter_number, confirm_llm):
        if chapter_number == 1:
            draft_started.set()
            await release_draft.wait()
        return {
            "chapter_number": chapter_number,
            "draft_content": f"running cancel revised content {chapter_number}",
        }

    async def fake_apply_revision_draft(
        _novel_id,
        *,
        chapter_number,
        draft_content,
        confirm_apply,
        rerun_self_check,
        confirm_llm,
    ):
        applied_chapters.append(chapter_number)
        return {
            "chapter_id": f"chapter-{chapter_number}",
            "chapter_number": chapter_number,
            "title": f"Chapter {chapter_number}",
            "revision_id": f"revision-{chapter_number}",
            "saved": True,
            "snapshot_created": True,
            "rollback_available": True,
            "passed_after_apply": True,
            "self_check_status": "completed",
            "self_check": {
                "overall_score": 92,
                "overall_rating": "PASS",
            },
        }

    monkeypatch.setattr(check_executor, "create_low_score_revision_draft", fake_create_revision_draft)
    monkeypatch.setattr(check_executor, "apply_low_score_revision_draft", fake_apply_revision_draft)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )
    runner = asyncio.create_task(
        chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    )

    await asyncio.wait_for(draft_started.wait(), timeout=1)
    cancel_requested = chapter_self_check_plan.cancel_low_score_revision_batch(
        started["batch_id"],
        confirm_cancel=True,
    )
    release_draft.set()
    cancelled = await runner

    assert cancel_requested["status"] == "cancel_requested"
    assert cancelled["status"] == "cancelled"
    assert cancelled["summary"]["completed_count"] == 1
    assert cancelled["summary"]["skipped_count"] == 1
    assert cancelled["summary"]["pending_count"] == 0
    assert applied_chapters == [1]

    by_number = {item["chapter_number"]: item for item in cancelled["results"]}
    assert by_number[1]["execution_status"] == "completed"
    assert by_number[2]["execution_status"] == "skipped"

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_run_prepared_revision_batch_honors_persisted_cancel_request(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    _insert_chapter(db, novel_id, 1, "persisted cancel original one")
    _insert_chapter(db, novel_id, 2, "persisted cancel original two")
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    llm_calls = []

    async def fake_create_revision_draft(_novel_id, *, chapter_number, confirm_llm):
        llm_calls.append(chapter_number)
        return {
            "chapter_number": chapter_number,
            "draft_content": f"should not be generated {chapter_number}",
        }

    monkeypatch.setattr(check_executor, "create_low_score_revision_draft", fake_create_revision_draft)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )
    items = db.fetch_all(
        "SELECT id FROM chapter_revision_batch_items WHERE batch_id = ? ORDER BY chapter_number",
        (started["batch_id"],),
    )
    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'cancel_requested', updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (started["batch_id"],),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (items[0]["id"],),
    )

    cancelled = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])

    assert cancelled["status"] == "cancelled"
    assert cancelled["summary"]["completed_count"] == 0
    assert cancelled["summary"]["skipped_count"] == 2
    assert cancelled["summary"]["pending_count"] == 0
    assert llm_calls == []
    assert {item["execution_status"] for item in cancelled["results"]} == {"skipped"}

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_retry_failed_revision_batch_items(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import ai_generation, chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_one = "retry batch original one"
    original_two = "retry batch original two"
    _insert_chapter(db, novel_id, 1, original_one)
    _insert_chapter(db, novel_id, 2, original_two)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    draft_attempts = {"chapter_two": 0}
    retry_one_revision = _contract_ready_revision_text("retry batch revised content one")
    retry_two_revision = _contract_ready_revision_text("retry batch revised content two")

    async def fake_revision_llm(_llm_client, **kwargs):
        prompt = kwargs.get("prompt") or ""
        if "Current chapter:" in prompt:
            if "original two" in prompt:
                draft_attempts["chapter_two"] += 1
                if draft_attempts["chapter_two"] == 1:
                    raise RuntimeError("mock retry chapter two failed")
                return retry_two_revision
            return retry_one_revision
        return "target clear PASS\noverall PASS"

    class FakeLLMClient:
        pass

    monkeypatch.setattr(check_executor, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(check_executor, "_llm_generate", fake_revision_llm)
    monkeypatch.setattr(ai_generation, "LLMClient", FakeLLMClient)
    monkeypatch.setattr(ai_generation, "_llm_generate", fake_revision_llm)

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )
    first = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    by_number = {item["chapter_number"]: item for item in first["results"]}

    assert first["status"] == "completed_with_issues"
    assert first["summary"]["completed_count"] == 1
    assert first["summary"]["failed_count"] == 1
    assert by_number[2]["execution_status"] == "failed"
    assert by_number[2]["error"] == "RuntimeError: details redacted"

    retried = chapter_self_check_plan.retry_failed_low_score_revision_batch(started["batch_id"])
    retried_by_number = {item["chapter_number"]: item for item in retried["results"]}
    assert retried["status"] == "pending"
    assert retried["summary"]["completed_count"] == 1
    assert retried["summary"]["failed_count"] == 0
    assert retried["summary"]["pending_count"] == 1
    assert retried_by_number[2]["execution_status"] == "pending"

    second = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    payload = json.dumps(second, ensure_ascii=False)

    assert second["status"] == "completed"
    assert second["summary"]["completed_count"] == 2
    assert second["summary"]["failed_count"] == 0
    assert second["summary"]["llm_calls_performed"] == 4
    assert draft_attempts["chapter_two"] == 2
    assert original_one not in payload
    assert original_two not in payload
    assert "retry batch revised content" not in payload

    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_resume_interrupted_revision_batch_continues_pending_items_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    from web.api.services import chapter_self_check_plan

    novel_id = _insert_novel(db)
    original_one = "resume batch original one"
    original_two = "resume batch original two"
    _insert_chapter(db, novel_id, 1, original_one)
    _insert_chapter(db, novel_id, 2, original_two)
    _insert_self_check(db, novel_id, 1, json.dumps({"overall_score": 60}, ensure_ascii=False), "bad")
    _insert_self_check(db, novel_id, 2, json.dumps({"overall_score": 62}, ensure_ascii=False), "bad")

    started = chapter_self_check_plan.prepare_low_score_revision_batch(
        novel_id,
        limit=2,
        confirm_llm=True,
        max_llm_calls=4,
    )

    with pytest.raises(ValueError) as fresh_exc:
        chapter_self_check_plan.resume_interrupted_low_score_revision_batch(
            started["batch_id"],
            confirm_resume=True,
        )
    assert "stale" in str(fresh_exc.value)

    items = db.fetch_all(
        "SELECT id, chapter_number FROM chapter_revision_batch_items WHERE batch_id = ? ORDER BY chapter_number",
        (started["batch_id"],),
    )
    old_timestamp = "2026-05-10T00:00:00Z"
    db.execute_query(
        """UPDATE chapter_revision_batches
           SET status = 'running', completed_count = 1, llm_calls_performed = 2, updated_at = ?
           WHERE id = ?""",
        (old_timestamp, started["batch_id"]),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'completed', revision_id = 'resume-rev-1',
               overall_score_after = 91, overall_rating_after = 'PASS', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, items[0]["id"]),
    )
    db.execute_query(
        """UPDATE chapter_revision_batch_items
           SET execution_status = 'running', updated_at = ?
           WHERE id = ?""",
        (old_timestamp, items[1]["id"]),
    )

    plan = chapter_self_check_plan.build_self_check_plan(novel_id)
    latest = plan["latest_revision_batch"]
    assert latest["batch_id"] == started["batch_id"]
    assert latest["recoverable"] is True
    assert latest["summary"]["completed_count"] == 1

    with pytest.raises(ValueError) as confirm_exc:
        chapter_self_check_plan.resume_interrupted_low_score_revision_batch(
            started["batch_id"],
            confirm_resume=False,
        )
    assert "confirm_resume" in str(confirm_exc.value)

    resumed = chapter_self_check_plan.resume_interrupted_low_score_revision_batch(
        started["batch_id"],
        confirm_resume=True,
    )
    resumed_by_number = {item["chapter_number"]: item for item in resumed["results"]}
    assert resumed["status"] == "pending"
    assert resumed["summary"]["completed_count"] == 1
    assert resumed["summary"]["pending_count"] == 1
    assert resumed_by_number[1]["execution_status"] == "completed"
    assert resumed_by_number[2]["execution_status"] == "pending"

    applied_chapters = []

    async def fake_create_revision_draft(_novel_id, *, chapter_number, confirm_llm):
        return {
            "chapter_number": chapter_number,
            "draft_content": f"resume batch revised content {chapter_number}",
        }

    async def fake_apply_revision_draft(
        _novel_id,
        *,
        chapter_number,
        draft_content,
        confirm_apply,
        rerun_self_check,
        confirm_llm,
    ):
        applied_chapters.append(chapter_number)
        return {
            "chapter_id": f"chapter-{chapter_number}",
            "chapter_number": chapter_number,
            "title": f"Chapter {chapter_number}",
            "revision_id": f"resume-rev-{chapter_number}",
            "saved": True,
            "snapshot_created": True,
            "rollback_available": True,
            "passed_after_apply": True,
            "self_check_status": "completed",
            "self_check": {
                "overall_score": 92,
                "overall_rating": "PASS",
            },
        }

    monkeypatch.setattr(check_executor, "create_low_score_revision_draft", fake_create_revision_draft)
    monkeypatch.setattr(check_executor, "apply_low_score_revision_draft", fake_apply_revision_draft)

    completed = await chapter_self_check_plan.run_prepared_low_score_revision_batch(started["batch_id"])
    payload = json.dumps(completed, ensure_ascii=False)

    assert completed["status"] == "completed"
    assert completed["summary"]["completed_count"] == 2
    assert completed["summary"]["llm_calls_performed"] == 4
    assert applied_chapters == [2]
    assert original_one not in payload
    assert original_two not in payload

    _reset_db_connection(db)
