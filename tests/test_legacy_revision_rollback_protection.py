"""旧来源修订回滚不得覆盖新编辑，所有写入仅发生在隔离测试数据库。"""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException


NOVEL_ID = "legacy-rollback-novel"
CHAPTER_ID = "legacy-rollback-chapter"
REVISION_ID = "legacy-rollback-revision"
BEFORE_CONTENT = "原稿：她把钥匙留在值房，转身去找失踪的人。"
AFTER_CONTENT = "修订稿：她带着账页回到值房，发现钥匙已被取走。"
ROLLED_BACK_AT = "2026-08-27T12:00:00+00:00"
BEFORE_SUMMARY = {"overall_rating": "bad", "overall_score": 60, "checked_at": "2026-08-26T12:00:00Z"}
AFTER_SUMMARY = {"overall_rating": "PASS", "overall_score": 92, "checked_at": "2026-08-27T11:00:00Z"}


@pytest.fixture
def legacy_store(isolated_database, monkeypatch):
    """复用临时数据库；不调用模型，也不写入派生成稿契约。"""
    import llm_client
    from web.api.services import chapter_result_contract
    from web.api.services.check import _rollback

    def forbid_model(*args, **kwargs):
        pytest.fail("回滚测试不允许调用真实模型")

    monkeypatch.setattr(llm_client, "get_router", forbid_model)
    monkeypatch.setattr(llm_client.LLMClient, "__init__", forbid_model)
    contract_save = Mock(return_value={})
    monkeypatch.setattr(chapter_result_contract, "save_chapter_result_contract_sync", contract_save)
    db = isolated_database
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        (NOVEL_ID, "隔离回滚测试", "测试作者", "现实"),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (CHAPTER_ID, NOVEL_ID, 1, "修订时的标题", AFTER_CONTENT, len(AFTER_CONTENT)),
    )
    db.execute_query(
        """INSERT INTO chapter_revision_snapshots
           (id, novel_id, chapter_id, chapter_number, title, source,
            before_content, after_content, before_word_count, after_word_count,
            before_self_check, after_self_check, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            REVISION_ID, NOVEL_ID, CHAPTER_ID, 1, "修订时的标题", "low_score_revision_draft",
            BEFORE_CONTENT, AFTER_CONTENT, len(BEFORE_CONTENT), len(AFTER_CONTENT),
            json.dumps(BEFORE_SUMMARY), json.dumps(AFTER_SUMMARY), "applied",
        ),
    )
    db.execute_query(
        """INSERT INTO chapter_self_checks
           (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        ("legacy-check", NOVEL_ID, 1, json.dumps(AFTER_SUMMARY), "PASS", AFTER_SUMMARY["checked_at"]),
    )
    return SimpleNamespace(db=db, rollback=_rollback, contract_save=contract_save)


def _chapter(store):
    return store.db.fetch_one("SELECT * FROM chapters WHERE id = ?", (CHAPTER_ID,))


def _snapshot(store):
    return store.db.fetch_one("SELECT * FROM chapter_revision_snapshots WHERE id = ?", (REVISION_ID,))


def _self_check(store):
    return store.db.fetch_one(
        "SELECT * FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?", (NOVEL_ID, 1)
    )


@pytest.mark.parametrize("changed_field", ["content", "word_count", "chapter_number"])
def test_legacy_rollback_conflict_returns_409_without_overwriting_new_state(legacy_store, changed_field):
    from web.api.routes.chapters import ChapterRevisionRollbackRequest, rollback_chapter_revision_route
    from web.api.services.chapter_edit_store import chapter_content_version

    store = legacy_store
    if changed_field == "content":
        store.db.execute_query(
            "UPDATE chapters SET content = ? WHERE id = ?", ("新" * len(AFTER_CONTENT), CHAPTER_ID)
        )
    elif changed_field == "word_count":
        store.db.execute_query(
            "UPDATE chapters SET word_count = ? WHERE id = ?", (len(AFTER_CONTENT) + 1, CHAPTER_ID)
        )
    else:
        store.db.execute_query("UPDATE chapters SET chapter_number = ? WHERE id = ?", (2, CHAPTER_ID))
    current_chapter = _chapter(store)
    current_check = _self_check(store)

    with pytest.raises(HTTPException) as error:
        rollback_chapter_revision_route(REVISION_ID, ChapterRevisionRollbackRequest(confirm_rollback=True))

    assert error.value.status_code == 409
    assert error.value.detail["code"] == "chapter_version_conflict"
    assert error.value.detail["current_content_version"] == chapter_content_version(current_chapter)
    assert _chapter(store) == current_chapter
    assert _self_check(store) == current_check
    assert _snapshot(store)["status"] == "applied"
    store.contract_save.assert_not_called()


@pytest.mark.parametrize("existing_check", [True, False])
def test_matching_legacy_snapshot_restores_original_body_and_self_check(legacy_store, existing_check):
    store = legacy_store
    if not existing_check:
        store.db.execute_query("DELETE FROM chapter_self_checks WHERE novel_id = ?", (NOVEL_ID,))

    result = store.rollback.rollback_chapter_revision(REVISION_ID, confirm_rollback=True)

    assert _chapter(store)["content"] == BEFORE_CONTENT
    assert _chapter(store)["word_count"] == len(BEFORE_CONTENT)
    assert _snapshot(store)["status"] == "rolled_back"
    assert result["self_check_restored"] is True
    restored_summary = json.loads(_self_check(store)["check_result"])
    assert restored_summary["overall_score"] == BEFORE_SUMMARY["overall_score"]
    assert restored_summary["source"] == "revision_rollback"
    assert restored_summary["restored_from_revision_id"] == REVISION_ID
    assert restored_summary["checked_at"] == BEFORE_SUMMARY["checked_at"]
    assert BEFORE_CONTENT not in json.dumps(result, ensure_ascii=False)
    assert AFTER_CONTENT not in json.dumps(result, ensure_ascii=False)


def test_title_only_edit_is_preserved_without_assuming_snapshot_after_title(legacy_store):
    store = legacy_store
    store.db.execute_query("UPDATE chapters SET title = ? WHERE id = ?", ("用户后来修改的新标题", CHAPTER_ID))

    result = store.rollback.rollback_chapter_revision(REVISION_ID, confirm_rollback=True)

    assert result["rolled_back"] is True
    assert _chapter(store)["content"] == BEFORE_CONTENT
    assert _chapter(store)["title"] == "用户后来修改的新标题"


@pytest.mark.parametrize("current_status", ["rolled_back", "pending"])
def test_legacy_rollback_rechecks_snapshot_status_in_transaction(legacy_store, current_status):
    store = legacy_store
    stale_snapshot = _snapshot(store)
    store.db.execute_query(
        "UPDATE chapter_revision_snapshots SET status = ? WHERE id = ?", (current_status, REVISION_ID)
    )

    with pytest.raises(ValueError, match="not rollbackable"):
        store.rollback._rollback_revision_snapshot(stale_snapshot, BEFORE_SUMMARY, ROLLED_BACK_AT)

    assert _chapter(store)["content"] == AFTER_CONTENT
    assert _snapshot(store)["status"] == current_status
    assert json.loads(_self_check(store)["check_result"]) == AFTER_SUMMARY


def test_legacy_rollback_rechecks_snapshot_existence_in_transaction(legacy_store):
    store = legacy_store
    stale_snapshot = _snapshot(store)
    store.db.execute_query("DELETE FROM chapter_revision_snapshots WHERE id = ?", (REVISION_ID,))

    with pytest.raises(LookupError, match="snapshot not found"):
        store.rollback._rollback_revision_snapshot(stale_snapshot, BEFORE_SUMMARY, ROLLED_BACK_AT)

    assert _chapter(store)["content"] == AFTER_CONTENT
    assert json.loads(_self_check(store)["check_result"]) == AFTER_SUMMARY


def test_legacy_rollback_uses_fresh_snapshot_and_self_check_data(legacy_store):
    store = legacy_store
    stale_snapshot = _snapshot(store)
    fresh_before_content = "事务内重新读取的原稿快照。"
    fresh_summary = {**BEFORE_SUMMARY, "overall_score": 61}
    store.db.execute_query(
        """UPDATE chapter_revision_snapshots
           SET before_content = ?, before_word_count = ?, before_self_check = ? WHERE id = ?""",
        (fresh_before_content, len(fresh_before_content), json.dumps(fresh_summary), REVISION_ID),
    )

    restored = store.rollback._rollback_revision_snapshot(stale_snapshot, BEFORE_SUMMARY, ROLLED_BACK_AT)

    assert restored is True
    assert _chapter(store)["content"] == fresh_before_content
    assert _chapter(store)["word_count"] == len(fresh_before_content)
    assert json.loads(_self_check(store)["check_result"])["overall_score"] == 61


def test_legacy_snapshot_and_current_chapter_are_read_under_immediate_write_transaction(legacy_store):
    store = legacy_store
    snapshot = _snapshot(store)
    conn = store.db.get_connection()
    statements = []
    conn.set_trace_callback(lambda sql: statements.append(" ".join(sql.split())))
    try:
        store.rollback._rollback_revision_snapshot(snapshot, BEFORE_SUMMARY, ROLLED_BACK_AT)
    finally:
        conn.set_trace_callback(None)

    assert statements[0] == "BEGIN IMMEDIATE"
    first_update = next(index for index, sql in enumerate(statements) if sql.startswith("UPDATE chapters"))
    assert any(sql.startswith("SELECT") and "FROM chapter_revision_snapshots" in sql for sql in statements[:first_update])
    assert any(sql.startswith("SELECT") and "FROM chapters" in sql for sql in statements[:first_update])
    assert statements[-1] == "COMMIT"


def test_legacy_rollback_reverts_body_and_self_check_if_snapshot_update_fails(legacy_store):
    store = legacy_store
    store.db.execute_query(
        """CREATE TRIGGER fail_legacy_rollback BEFORE UPDATE ON chapter_revision_snapshots
           BEGIN SELECT RAISE(ABORT, 'isolated rollback status failure'); END"""
    )

    with pytest.raises(sqlite3.DatabaseError, match="isolated rollback status failure"):
        store.rollback.rollback_chapter_revision(REVISION_ID, confirm_rollback=True)

    assert _chapter(store)["content"] == AFTER_CONTENT
    assert _snapshot(store)["status"] == "applied"
    assert json.loads(_self_check(store)["check_result"]) == AFTER_SUMMARY
    store.contract_save.assert_not_called()


def test_completed_legacy_rollback_reports_metadata_failure_as_warning(legacy_store):
    store = legacy_store
    store.contract_save.side_effect = sqlite3.OperationalError("isolated contract update failure")

    result = store.rollback.rollback_chapter_revision(REVISION_ID, confirm_rollback=True)

    assert result["rolled_back"] is True
    assert result["status"] == "rolled_back"
    assert result["post_rollback_warning"]
    assert "isolated contract update failure" not in json.dumps(result)
    assert _chapter(store)["content"] == BEFORE_CONTENT
    assert _snapshot(store)["status"] == "rolled_back"


def test_two_legacy_rollbacks_with_same_loaded_snapshot_cannot_both_apply(legacy_store):
    store = legacy_store
    snapshot = _snapshot(store)

    def rollback_once():
        try:
            store.rollback._rollback_revision_snapshot(snapshot, BEFORE_SUMMARY, ROLLED_BACK_AT)
            return "applied"
        except ValueError:
            return "rejected"
        finally:
            connection = getattr(store.db._local, "db_connection", None)
            if connection is not None:
                connection.close()
                delattr(store.db._local, "db_connection")

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(rollback_once) for _ in range(2)]
        outcomes = [future.result(timeout=10) for future in futures]

    assert sorted(outcomes) == ["applied", "rejected"]
    assert _chapter(store)["content"] == BEFORE_CONTENT
    assert _snapshot(store)["status"] == "rolled_back"


def test_editor_save_snapshot_keeps_its_existing_rollback_delegate(legacy_store, monkeypatch):
    from web.api.services import chapter_edit_store

    delegate = Mock()
    monkeypatch.setattr(chapter_edit_store, "rollback_editor_snapshot", delegate)
    result = legacy_store.rollback._rollback_revision_snapshot(
        {"id": "editor-revision", "source": "editor_save"}, {}, ROLLED_BACK_AT
    )

    delegate.assert_called_once_with("editor-revision", ROLLED_BACK_AT)
    assert result is False
