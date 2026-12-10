"""M143: generation_batch_store 单元测试。

覆盖：建表、创建/读取/更新 batch、添加/读取/更新 item、
       事件记录、状态校验、密钥清洗、totals 重算。
"""

from __future__ import annotations

import pytest

from web.api.services.generation_batch_store import (
    BATCH_STATUSES,
    BATCH_TERMINAL_STATUSES,
    ITEM_STATUSES,
    GenerationBatchStore,
)

pytestmark = pytest.mark.usefixtures("isolated_database")


def _ensure_db() -> None:
    import web.database as db

    db.DB_DIR.mkdir(parents=True, exist_ok=True)
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS _migrations (
            version INTEGER PRIMARY KEY,
            name TEXT,
            applied_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS novels (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.execute_query(
        "INSERT OR IGNORE INTO novels (id, title) VALUES ('novel-test-1', '测试小说1')"
    )
    db.execute_query(
        "INSERT OR IGNORE INTO novels (id, title) VALUES ('novel-test-2', '测试小说2')"
    )
    db._migrate_db()


def _make_store() -> GenerationBatchStore:
    store = GenerationBatchStore()
    store.ensure_schema()
    return store


# ====== 1. 建表 ======

def test_schema_creation():
    _ensure_db()
    store = _make_store()
    store.ensure_schema()


def test_migration_v16():
    _ensure_db()
    import web.database as db
    row = db.fetch_one("SELECT version FROM _migrations WHERE version = 16")
    assert row is not None, "迁移 v16 未应用"


# ====== 2. 批次基础 CRUD ======

def test_create_and_get_batch():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("批量测试1", concurrency=1)
    assert batch["batch_id"]
    assert batch["status"] == "pending"
    assert batch["name"] == "批量测试1"
    assert batch["concurrency"] == 1

    fetched = store.get_batch(batch["batch_id"])
    assert fetched is not None
    assert fetched["name"] == "批量测试1"


def test_get_nonexistent_batch():
    _ensure_db()
    store = _make_store()
    assert store.get_batch("nonexistent-id") is None


def test_list_batches():
    _ensure_db()
    store = _make_store()
    store.create_batch("A")
    store.create_batch("B")
    batches = store.list_batches()
    assert len(batches) >= 2
    names = {b["name"] for b in batches}
    assert "A" in names and "B" in names


def test_list_batches_filters_status_and_limit():
    _ensure_db()
    store = _make_store()
    pending = store.create_batch("filter-pending")
    done = store.create_batch("filter-done")
    store.update_batch_status(done["batch_id"], "completed")

    completed = store.list_batches(status="completed", limit=1)

    assert len(completed) == 1
    assert completed[0]["status"] == "completed"
    assert completed[0]["batch_id"] == done["batch_id"]
    assert pending["batch_id"] not in {b["batch_id"] for b in completed}


# ====== 3. 批次状态更新 ======

def test_update_batch_status_valid():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("状态测试")
    bid = batch["batch_id"]

    for status in sorted(BATCH_STATUSES):
        updated = store.update_batch_status(bid, status)
        assert updated is not None
        assert updated["status"] == status

    final = store.get_batch(bid)
    assert final is not None
    if final["status"] in BATCH_TERMINAL_STATUSES:
        assert final["is_done"]
    else:
        assert not final["is_done"]


def test_update_batch_status_invalid():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("无效状态")
    with pytest.raises(ValueError):
        store.update_batch_status(batch["batch_id"], "not_a_status")


def test_delete_batch_only_allows_terminal_statuses():
    _ensure_db()
    store = _make_store()
    running = store.create_batch("delete-running")
    item = store.add_item(running["batch_id"], "novel-test-1")
    store.record_event(running["batch_id"], "created")

    with pytest.raises(ValueError):
        store.delete_batch(running["batch_id"])

    store.update_item_status(item["item_id"], "completed")
    store.update_batch_status(running["batch_id"], "completed")
    assert store.delete_batch(running["batch_id"]) is True
    assert store.get_batch(running["batch_id"]) is None
    assert store.list_items(running["batch_id"]) == []
    assert store.list_events(running["batch_id"]) == []


def test_cleanup_terminal_batches_keeps_latest_terminal():
    _ensure_db()
    store = _make_store()
    terminal_ids = []
    for idx in range(3):
        batch = store.create_batch(f"cleanup-{idx}")
        store.update_batch_status(batch["batch_id"], "completed")
        terminal_ids.append(batch["batch_id"])
    active = store.create_batch("cleanup-active")

    result = store.cleanup_terminal_batches(keep_latest=1)

    assert result["deleted_count"] >= 2
    assert store.get_batch(active["batch_id"]) is not None
    remaining_terminal = [
        batch for batch in store.list_batches(status="completed", limit=20)
        if batch["batch_id"] in terminal_ids
    ]
    assert len(remaining_terminal) == 1


def test_update_batch_status_with_error_summary():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("错误批次")
    updated = store.update_batch_status(
        batch["batch_id"], "failed", error_summary="item3 超时"
    )
    assert updated["error_summary"] == "item3 超时"


# ====== 4. 批次计数更新 ======

def test_update_batch_counts():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("计数组")
    bid = batch["batch_id"]

    updated = store.update_batch_counts(
        bid, total_items=5, completed_items=3, failed_items=1, running_items=1
    )
    assert updated["total_items"] == 5
    assert updated["completed_items"] == 3
    assert updated["failed_items"] == 1
    assert updated["running_items"] == 1


# ====== 5. Item CRUD ======

def test_add_item():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("item测试")
    item = store.add_item(batch["batch_id"], "novel-test-1", order_index=0)
    assert item["item_id"]
    assert item["status"] == "pending"
    assert item["novel_id"] == "novel-test-1"

    batch = store.get_batch(batch["batch_id"])
    assert batch["total_items"] == 1


def test_list_items():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("多item")
    store.add_item(batch["batch_id"], "novel-test-1", order_index=0)
    store.add_item(batch["batch_id"], "novel-test-2", order_index=1)

    items = store.list_items(batch["batch_id"])
    assert len(items) == 2
    assert items[0]["order_index"] == 0
    assert items[1]["order_index"] == 1


def test_update_item_status():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("更新item")
    item = store.add_item(batch["batch_id"], "novel-test-1")

    updated = store.update_item_status(
        item["item_id"],
        "completed",
        task_id="task-123",
        completed_chapters=[1, 2, 3],
        failed_chapters=[],
        publish_readiness_score=95.5,
        export_status="exported",
    )
    assert updated["status"] == "completed"
    assert updated["task_id"] == "task-123"
    assert updated["completed_chapters"] == [1, 2, 3]
    assert updated["completed_chapter_count"] == 3
    assert updated["failed_chapters"] == []
    assert updated["publish_readiness_score"] == 95.5
    assert updated["export_status"] == "exported"


def test_update_item_status_invalid():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("无效item状态")
    item = store.add_item(batch["batch_id"], "novel-test-1")
    with pytest.raises(ValueError):
        store.update_item_status(item["item_id"], "not_a_status")


def test_update_item_status_error_summary():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("错误item")
    item = store.add_item(batch["batch_id"], "novel-test-1")
    updated = store.update_item_status(
        item["item_id"], "failed", error_summary="第3章生成超时"
    )
    assert updated["error_summary"] == "第3章生成超时"


# ====== 6. 批次 totals 自动重算 ======

def test_batch_totals_recalc_on_add():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("totals加")
    store.add_item(batch["batch_id"], "novel-test-1")
    store.add_item(batch["batch_id"], "novel-test-2")
    updated = store.get_batch(batch["batch_id"])
    assert updated["total_items"] == 2


def test_batch_totals_recalc_on_status_change():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("totals状态")
    item1 = store.add_item(batch["batch_id"], "novel-test-1")
    item2 = store.add_item(batch["batch_id"], "novel-test-2")

    store.update_item_status(item1["item_id"], "completed")
    store.update_item_status(item2["item_id"], "failed")

    updated = store.get_batch(batch["batch_id"])
    assert updated["completed_items"] == 1
    assert updated["failed_items"] == 1


def test_batch_totals_completed_with_issues_counts_as_completed():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("cwci")
    item = store.add_item(batch["batch_id"], "novel-test-1")
    store.update_item_status(item["item_id"], "completed_with_issues")

    updated = store.get_batch(batch["batch_id"])
    assert updated["completed_items"] == 1
    assert updated["failed_items"] == 0


# ====== 7. 事件记录 ======

def test_record_event():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("事件测试")
    event = store.record_event(
        batch["batch_id"],
        "batch_started",
        severity="info",
        message="批次开始执行",
        payload={"total": 3},
    )
    assert event["event_type"] == "batch_started"
    assert event["message"] == "批次开始执行"
    assert event["payload"]["total"] == 3


def test_list_events():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("列事件")
    store.record_event(batch["batch_id"], "e1", message="事件1")
    store.record_event(batch["batch_id"], "e2", message="事件2")

    events = store.list_events(batch["batch_id"])
    assert len(events) == 2


# ====== 8. 密钥清洗 ======

def test_event_message_secret_redaction():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("清洗")
    event = store.record_event(
        batch["batch_id"],
        "test",
        message="key=" + "sk-" + "cp-" + "1234567890123456789",
    )
    assert "sk-cp-" not in event["message"]
    assert "redacted" in event["message"]


def test_item_error_summary_redaction():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("item清洗")
    item = store.add_item(batch["batch_id"], "novel-test-1")
    updated = store.update_item_status(
        item["item_id"],
        "failed",
        error_summary="api_key=" + "sk-" + "ant-" + "abcdefghijklmnopq",
    )
    assert "sk-ant-" not in updated["error_summary"]


def test_config_json_sanitized():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("配置清洗")
    item = store.add_item(
        batch["batch_id"],
        "novel-test-1",
        config={"api_key": "sk-secret-value", "chapters": 5},
    )
    assert item["config"].get("api_key") == "[redacted-secret]"
    assert item["config"].get("chapters") == 5


def test_metadata_token_counts_are_not_redacted():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch(
        "估算元数据",
        metadata={
            "cost_estimate": {
                "estimated_tokens": 361800,
                "max_estimated_tokens": 3600000,
                "token_label": "public-count",
                "api_token": "secret-token-value",
            },
        },
    )

    estimate = batch["metadata"]["cost_estimate"]
    assert estimate["estimated_tokens"] == 361800
    assert estimate["max_estimated_tokens"] == 3600000
    assert estimate["token_label"] == "[redacted-secret]"
    assert estimate["api_token"] == "[redacted-secret]"


def test_batch_error_summary_redaction():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("batch清洗")
    updated = store.update_batch_status(
        batch["batch_id"], "failed", error_summary="Bearer token123456 leaked"
    )
    assert "token123456" not in updated["error_summary"]


# ====== 9. 并发限制 ======

def test_concurrency_max_2():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("并发限制", concurrency=5)
    assert batch["concurrency"] == 2

    batch2 = store.create_batch("并发1", concurrency=1)
    assert batch2["concurrency"] == 1


# ====== 10. 不影响现有单本 ======

def test_no_interference_with_task_store():
    _ensure_db()
    from web.api.services.generation_task_store import GenerationTaskStore

    task_store = GenerationTaskStore()
    tasks_before = task_store.list_tasks()

    store = _make_store()
    batch = store.create_batch("隔离测试")
    store.add_item(batch["batch_id"], "novel-test-1")
    store.record_event(batch["batch_id"], "test")

    tasks_after = task_store.list_tasks()
    assert len(tasks_after) == len(tasks_before)


# ====== 11. id 不存在时的健壮性 ======

def test_list_items_empty_batch():
    _ensure_db()
    store = _make_store()
    items = store.list_items("nonexistent-batch")
    assert items == []


def test_list_events_empty_batch():
    _ensure_db()
    store = _make_store()
    events = store.list_events("nonexistent-batch")
    assert events == []


# ====== 12. 状态常量完整性 ======

def test_status_sets():
    assert "pending" in BATCH_STATUSES
    assert "running" in BATCH_STATUSES
    assert "paused" in BATCH_STATUSES
    assert "cancelling" in BATCH_STATUSES
    assert "completed_with_issues" in BATCH_STATUSES

    assert "completed_with_issues" in ITEM_STATUSES
    assert "completed_with_issues" in BATCH_TERMINAL_STATUSES


# ====== 13. 发布就绪汇总计算 ======

def test_readiness_summary_all_publishable():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("汇总-全通过")
    item1 = store.add_item(batch["batch_id"], "novel-test-1")
    item2 = store.add_item(batch["batch_id"], "novel-test-2")
    store.update_item_status(item1["item_id"], "completed", publish_readiness_score=95.0, export_status="ready")
    store.update_item_status(item2["item_id"], "completed", publish_readiness_score=88.0, export_status="ready")

    items = store.list_items(batch["batch_id"])
    completed = [i for i in items if i["status"] in ("completed", "completed_with_issues")]
    publishable = [i for i in completed if i.get("export_status") == "ready"]
    with_warnings = [i for i in completed if i.get("export_status") == "warnings"]
    with_blockers = [i for i in completed if i.get("export_status") == "blocked"]
    failed = [i for i in items if i["status"] == "failed"]
    scores = [i["publish_readiness_score"] for i in completed if i.get("publish_readiness_score") is not None]

    assert len(completed) == 2
    assert len(publishable) == 2
    assert len(with_warnings) == 0
    assert len(with_blockers) == 0
    assert len(failed) == 0
    assert len(scores) == 2
    avg = round(sum(scores) / len(scores), 1)
    assert avg == 91.5


def test_readiness_summary_mixed():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("汇总-混合")
    item1 = store.add_item(batch["batch_id"], "novel-test-1")
    item2 = store.add_item(batch["batch_id"], "novel-test-2")
    item3 = store.add_item(batch["batch_id"], "novel-test-1", order_index=2)
    store.update_item_status(item1["item_id"], "completed", publish_readiness_score=95.0, export_status="ready")
    store.update_item_status(item2["item_id"], "completed_with_issues", publish_readiness_score=60.0, export_status="blocked")
    store.update_item_status(item3["item_id"], "failed", error_summary="超时")

    items = store.list_items(batch["batch_id"])
    completed = [i for i in items if i["status"] in ("completed", "completed_with_issues")]
    publishable = [i for i in completed if i.get("export_status") == "ready"]
    with_blockers = [i for i in completed if i.get("export_status") == "blocked"]
    failed_items = [i for i in items if i["status"] == "failed"]

    assert len(completed) == 2
    assert len(publishable) == 1
    assert len(with_blockers) == 1
    assert len(failed_items) == 1


def test_readiness_summary_next_actions():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("汇总-操作")
    item1 = store.add_item(batch["batch_id"], "novel-test-1")
    item2 = store.add_item(batch["batch_id"], "novel-test-2")
    item3 = store.add_item(batch["batch_id"], "novel-test-1", order_index=2)
    store.update_item_status(item1["item_id"], "completed", publish_readiness_score=95.0, export_status="ready")
    store.update_item_status(item2["item_id"], "completed_with_issues", publish_readiness_score=60.0, export_status="warnings")
    store.update_item_status(item3["item_id"], "failed", error_summary="超时")

    items = store.list_items(batch["batch_id"])
    actions = []
    publishable = [i for i in items if i.get("export_status") == "ready"]
    failed_items = [i for i in items if i["status"] == "failed"]
    with_warnings = [i for i in items if i.get("export_status") == "warnings"]

    if publishable:
        actions.append("export_all_passed")
    if failed_items:
        actions.append("retry_failed")
    if with_warnings:
        actions.append("view_warnings")

    assert "export_all_passed" in actions
    assert "retry_failed" in actions
    assert "view_warnings" in actions


def test_readiness_summary_no_scores():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("汇总-无分数")
    item1 = store.add_item(batch["batch_id"], "novel-test-1")
    store.update_item_status(item1["item_id"], "completed")

    items = store.list_items(batch["batch_id"])
    scores = [i["publish_readiness_score"] for i in items if i.get("publish_readiness_score") is not None]
    assert len(scores) == 0
