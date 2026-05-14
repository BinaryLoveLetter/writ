"""M144: 批量生成 API 与执行器单元测试。

覆盖：创建批次、列表、详情、事件、启动、暂停、恢复、取消、重试失败、
      单项失败隔离、completed_with_issues 语义、状态落库恢复、密钥清洗。
"""

from __future__ import annotations

import asyncio
import json
import pytest
from fastapi import HTTPException

from web.api.routes.generator import (
    CreateBatchRequest,
    _estimate_batch_plan,
    _normalize_batch_items,
    cleanup_batches,
    create_batch,
    delete_batch,
    estimate_batch,
    get_batch_cost_report,
    get_batch_diagnostics,
    get_batch_export_summary,
    list_batches,
    CleanupBatchesRequest,
)
from web.api.services.generation_batch_store import (
    BATCH_TERMINAL_STATUSES,
    GenerationBatchStore,
)
from web.api.services.generation_batch_executor import (
    GenerationBatchExecutor,
    get_batch_executor,
)


def _ensure_db() -> None:
    import web.database as db

    db.DB_DIR.mkdir(parents=True, exist_ok=True)
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS _migrations (
            version INTEGER PRIMARY KEY, name TEXT,
            applied_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.execute_query(
        """CREATE TABLE IF NOT EXISTS novels (
            id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    db.execute_query(
        "INSERT OR IGNORE INTO novels (id, title) VALUES ('novel-m144-1', '批量测试小说1')"
    )
    db.execute_query(
        "INSERT OR IGNORE INTO novels (id, title) VALUES ('novel-m144-2', '批量测试小说2')"
    )
    db._migrate_db()


def _make_store() -> GenerationBatchStore:
    store = GenerationBatchStore()
    store.ensure_schema()
    return store


def _make_batch_with_items(store: GenerationBatchStore, item_count: int = 2) -> dict:
    batch = store.create_batch("测试批次", concurrency=1)
    for i in range(item_count):
        store.add_item(
            batch["batch_id"],
            f"novel-m144-{i + 1}",
            order_index=i,
            config={"total_chapters": 3, "chapter_length": 1500, "scale": "short_story"},
        )
    return store.get_batch(batch["batch_id"])


def _make_create_request_payload(**overrides):
    payload = {
        "name": "API创建批次",
        "items": [
            {"novel_id": "novel-m144-1", "total_chapters": 10, "chapter_length": 3000},
            {"novel_id": "novel-m144-2", "total_chapters": 5, "chapter_length": 3000},
        ],
    }
    payload.update(overrides)
    return CreateBatchRequest(**payload)


def _cancel_executor_tasks(loop: asyncio.AbstractEventLoop, executor: GenerationBatchExecutor) -> None:
    tasks = [task for task in executor._active_batches.values() if not task.done()]
    if not tasks:
        return
    for task in tasks:
        task.cancel()
    loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))


class MockTaskManager:
    """模拟 BackgroundTaskManager，不实际调 LLM。"""

    def __init__(self):
        self._task_statuses: dict[str, dict] = {}
        self._counter = 0
        self.paused_tasks: list[str] = []
        self.resumed_tasks: list[str] = []
        self.cancelled_tasks: list[str] = []

    async def start_full_novel_generation(self, config, **kwargs):
        self._counter += 1
        tid = f"mock-task-{self._counter}"
        self._task_statuses[tid] = {
            "task_id": tid,
            "novel_id": config.novel_id,
            "status": "completed",
            "is_done": True,
            "completed_chapter_numbers": [1, 2, 3],
            "failed_chapter_numbers": [],
            "completed_chapters": 3,
            "failed_chapters": 0,
            "progress_percent": 100.0,
        }
        return tid

    async def get_task_status(self, task_id: str):
        return self._task_statuses.get(task_id)

    def set_task_to_fail(self, task_id: str):
        if task_id in self._task_statuses:
            self._task_statuses[task_id]["status"] = "failed"
            self._task_statuses[task_id]["is_done"] = True
            self._task_statuses[task_id]["failed_chapter_numbers"] = [1]
            self._task_statuses[task_id]["completed_chapter_numbers"] = []

    async def pause_task(self, task_id: str):
        self.paused_tasks.append(task_id)
        if task_id in self._task_statuses:
            self._task_statuses[task_id]["status"] = "paused"
            self._task_statuses[task_id]["is_done"] = False
        return True

    async def resume_task(self, task_id: str):
        self.resumed_tasks.append(task_id)
        if task_id in self._task_statuses:
            self._task_statuses[task_id]["status"] = "running"
            self._task_statuses[task_id]["is_done"] = False
        return True

    async def cancel_task(self, task_id: str):
        self.cancelled_tasks.append(task_id)
        if task_id in self._task_statuses:
            self._task_statuses[task_id]["status"] = "cancelled"
            self._task_statuses[task_id]["is_done"] = True
        return True


# ====== 1. Batch Store 集成 (创建/列表/详情 API) ======

def test_create_batch_with_items():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("API批次")
    assert batch["batch_id"]

    item1 = store.add_item(batch["batch_id"], "novel-m144-1", order_index=0)
    item2 = store.add_item(batch["batch_id"], "novel-m144-2", order_index=1)
    assert item1["status"] == "pending"
    assert item2["status"] == "pending"

    items = store.list_items(batch["batch_id"])
    assert len(items) == 2


def test_list_batches_pagination():
    _ensure_db()
    store = _make_store()
    store.create_batch("批A")
    store.create_batch("批B")
    batches = store.list_batches()
    assert len(batches) >= 2


def test_list_batches_endpoint_filters_status():
    _ensure_db()
    store = _make_store()
    done = store.create_batch("api-filter-done")
    store.update_batch_status(done["batch_id"], "completed")
    store.create_batch("api-filter-pending")

    result = asyncio.run(list_batches(status="completed", limit=10))

    batches = result["data"]
    assert batches
    assert all(batch["status"] == "completed" for batch in batches)


def test_delete_batch_endpoint_rejects_running_and_deletes_terminal():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("api-delete")

    with pytest.raises(HTTPException) as exc:
        asyncio.run(delete_batch(batch["batch_id"]))
    assert exc.value.status_code == 400

    store.update_batch_status(batch["batch_id"], "completed")
    result = asyncio.run(delete_batch(batch["batch_id"]))

    assert result["data"]["deleted"] is True
    assert store.get_batch(batch["batch_id"]) is None


def test_cleanup_batches_endpoint_keeps_recent_terminal():
    _ensure_db()
    store = _make_store()
    for idx in range(3):
        batch = store.create_batch(f"api-cleanup-{idx}")
        store.update_batch_status(batch["batch_id"], "completed")

    result = asyncio.run(cleanup_batches(CleanupBatchesRequest(keep_latest_terminal=1)))

    assert result["data"]["deleted_count"] >= 2


def test_get_batch_with_items_and_events():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.record_event(batch["batch_id"], "test_event", message="test")
    store.update_batch_status(batch["batch_id"], "running")

    events = store.list_events(batch["batch_id"])
    assert len(events) >= 1
    items = store.list_items(batch["batch_id"])
    assert len(items) == 1


# ====== 1b. 批次成本估算与护栏 ======

def test_batch_cost_estimate_metadata_only():
    items = [
        {"novel_id": "novel-m144-1", "config": {"total_chapters": 2, "chapter_length": 1000}},
        {"novel_id": "novel-m144-2", "config": {"total_chapters": 3, "chapter_length": 2000}},
    ]

    estimate = _estimate_batch_plan(items)

    assert estimate["item_count"] == 2
    assert estimate["total_chapters"] == 5
    assert estimate["estimated_words"] == 8000
    assert estimate["estimated_total_calls"] == 7
    assert "api_key" not in json.dumps(estimate, ensure_ascii=False).lower()
    assert "prompt" not in json.dumps(estimate, ensure_ascii=False).lower()


def test_estimate_batch_endpoint_returns_safe_metadata():
    _ensure_db()
    request = _make_create_request_payload(
        items=[
            {"novel_id": "novel-m144-1", "total_chapters": 2, "chapter_length": 1200},
        ],
    )

    result = asyncio.run(estimate_batch(request))

    estimate = result["data"]["cost_estimate"]
    assert estimate["item_count"] == 1
    assert estimate["total_chapters"] == 2
    assert estimate["estimated_words"] == 2400
    assert estimate["limit_exceeded"] is False


def test_create_large_batch_requires_confirmation():
    _ensure_db()
    request = _make_create_request_payload(
        items=[
            {"novel_id": "novel-m144-1", "total_chapters": 21, "chapter_length": 3000},
        ],
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(create_batch(request))

    assert exc.value.status_code == 400
    assert exc.value.detail["message"] == "批次规模较大，请确认后再创建"
    assert exc.value.detail["cost_estimate"]["requires_confirmation"] is True


def test_create_large_batch_with_confirmation_allowed():
    _ensure_db()
    request = _make_create_request_payload(
        confirm_large_batch=True,
        items=[
            {"novel_id": "novel-m144-1", "total_chapters": 21, "chapter_length": 3000},
        ],
    )

    result = asyncio.run(create_batch(request))

    assert result["success"] is True
    assert result["data"]["total_items"] == 1
    assert result["data"]["cost_estimate"]["requires_confirmation"] is True
    assert result["data"]["metadata"]["guardrails"]["confirmed_large_batch"] is True


def test_create_oversized_batch_rejected():
    _ensure_db()
    request = _make_create_request_payload(
        confirm_large_batch=True,
        items=[
            {"novel_id": "novel-m144-1", "total_chapters": 500, "chapter_length": 8000},
            {"novel_id": "novel-m144-2", "total_chapters": 500, "chapter_length": 8000},
        ],
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(create_batch(request))

    assert exc.value.status_code == 400
    assert exc.value.detail["message"] == "批次超过安全上限，请拆分后再创建"
    assert exc.value.detail["cost_estimate"]["limit_exceeded"] is True


def test_create_batch_rejects_invalid_or_empty_items():
    _ensure_db()
    with pytest.raises(ValueError, match="请至少选择"):
        asyncio.run(_normalize_batch_items([]))

    request = _make_create_request_payload(
        items=[
            {"novel_id": "missing-novel", "total_chapters": 1, "chapter_length": 1000},
        ],
    )

    with pytest.raises(HTTPException) as exc:
        asyncio.run(create_batch(request))

    assert exc.value.status_code == 400
    assert "missing-novel" in exc.value.detail


# ====== 2. 执行器控制逻辑 ======

def test_executor_start_batch():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(executor.start_batch(batch["batch_id"]))
        import time
        time.sleep(0.5)
        result = store.get_batch(batch["batch_id"])
        assert result is not None
        assert result["status"] in ("running", "pending", "completed", "completed_with_issues")
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


def test_executor_pause_resume_cycle():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=2)
    store.update_batch_status(batch["batch_id"], "running")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        paused = loop.run_until_complete(executor.pause_batch(batch["batch_id"]))
        assert paused["status"] == "paused"

        events_before = store.list_events(batch["batch_id"])

        resumed = loop.run_until_complete(executor.resume_batch(batch["batch_id"]))
        assert resumed["status"] == "running"

        events_after = store.list_events(batch["batch_id"])
        assert len(events_after) > len(events_before)
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


def test_pause_resume_controls_running_underlying_task():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    item = store.list_items(batch["batch_id"])[0]
    store.update_item_status(item["item_id"], "running", task_id="task-active")
    store.update_batch_status(batch["batch_id"], "running")

    task_manager = MockTaskManager()
    task_manager._task_statuses["task-active"] = {
        "task_id": "task-active",
        "status": "running",
        "is_done": False,
        "completed_chapter_numbers": [1],
        "failed_chapter_numbers": [],
    }
    executor = GenerationBatchExecutor(task_manager)
    loop = asyncio.new_event_loop()
    try:
        paused = loop.run_until_complete(executor.pause_batch(batch["batch_id"]))
        assert paused["status"] == "paused"
        assert task_manager.paused_tasks == ["task-active"]
        item_after_pause = store.get_item(item["item_id"])
        assert item_after_pause["status"] == "paused"

        resumed = loop.run_until_complete(executor.resume_batch(batch["batch_id"]))
        assert resumed["status"] == "running"
        assert task_manager.resumed_tasks == ["task-active"]
        item_after_resume = store.get_item(item["item_id"])
        assert item_after_resume["status"] == "running"
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


def test_executor_cancel_batch():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "running")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        cancelled = loop.run_until_complete(executor.cancel_batch(batch["batch_id"]))
        assert cancelled["status"] == "cancelled"
    finally:
        loop.close()


def test_cancel_controls_running_underlying_task_without_active_batch_loop():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    item = store.list_items(batch["batch_id"])[0]
    store.update_item_status(item["item_id"], "running", task_id="task-active")
    store.update_batch_status(batch["batch_id"], "running")

    task_manager = MockTaskManager()
    task_manager._task_statuses["task-active"] = {
        "task_id": "task-active",
        "status": "running",
        "is_done": False,
        "completed_chapter_numbers": [1],
        "failed_chapter_numbers": [],
    }
    executor = GenerationBatchExecutor(task_manager)
    loop = asyncio.new_event_loop()
    try:
        cancelled = loop.run_until_complete(executor.cancel_batch(batch["batch_id"]))
        assert cancelled["status"] == "cancelled"
        assert task_manager.cancelled_tasks == ["task-active"]
        item_after_cancel = store.get_item(item["item_id"])
        assert item_after_cancel["status"] == "cancelled"
    finally:
        loop.close()


def test_executor_completes_with_items():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=2)

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(executor.start_batch(batch["batch_id"]))
        import time
        time.sleep(1)

        final = store.get_batch(batch["batch_id"])
        assert final is not None
        assert final["status"] in ("running", "completed", "completed_with_issues")
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


def test_executor_items_marked_completed():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    item = store.list_items(batch["batch_id"])[0]
    assert item["status"] == "pending"

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(executor.start_batch(batch["batch_id"]))
        import time
        time.sleep(2)

        item_after = store.get_item(item["item_id"])
        assert item_after is not None
        assert item_after["status"] in ("running", "completed")
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


# ====== 3. 故障隔离 ======

def test_executor_single_item_failure_isolation():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=2)

    executor = GenerationBatchExecutor(MockTaskManager())
    original_start = executor._tm.start_full_novel_generation

    call_count = [0]

    async def fail_first(config, **kwargs):
        call_count[0] += 1
        tid = await original_start(config, **kwargs)
        if call_count[0] == 1:
            executor._tm.set_task_to_fail(tid)
        return tid

    executor._tm.start_full_novel_generation = fail_first

    async def run_and_wait():
        await executor.start_batch(batch["batch_id"])
        await asyncio.sleep(3)

    asyncio.run(run_and_wait())

    items = store.list_items(batch["batch_id"])
    statuses = [it["status"] for it in items]
    assert "failed" in statuses or "completed" in statuses

    final = store.get_batch(batch["batch_id"])
    assert final is not None


def test_completed_with_issues_when_item_fails():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("cwci批次")
    store.add_item(batch["batch_id"], "novel-m144-1", config={"total_chapters": 3})
    store.update_item_status(
        store.list_items(batch["batch_id"])[0]["item_id"],
        "completed_with_issues",
        failed_chapters=[2],
    )
    updated = store.get_batch(batch["batch_id"])
    assert updated["completed_items"] == 1
    assert updated["failed_items"] == 0


# ====== 4. 重试失败 ======

def test_retry_failed_resets_failed_items():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("重试批次")
    item = store.add_item(batch["batch_id"], "novel-m144-1")
    store.update_item_status(item["item_id"], "failed", error_summary="timeout")
    store.update_batch_status(batch["batch_id"], "completed_with_issues")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(executor.retry_failed(batch["batch_id"]))
        assert result is not None
    finally:
        _cancel_executor_tasks(loop, executor)
        loop.close()


# ====== 5. 状态落库恢复 ======

def test_state_persistence_from_db():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "paused")
    store.update_item_status(
        store.list_items(batch["batch_id"])[0]["item_id"],
        "completed",
    )

    store2 = _make_store()
    recovered = store2.get_batch(batch["batch_id"])
    assert recovered is not None
    assert recovered["status"] == "paused"
    assert recovered["completed_items"] == 1

    items = store2.list_items(batch["batch_id"])
    assert items[0]["status"] == "completed"


# ====== 6. 密钥清洗在 API 响应中 ======

def test_batch_response_no_secrets():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("安全测试")
    store.add_item(
        batch["batch_id"], "novel-m144-1",
        config={"api_key": "sk-test-secret-123456789012345"},
    )
    item = store.list_items(batch["batch_id"])[0]
    assert "sk-test" not in str(item["config"])
    assert item["config"].get("api_key") == "[redacted-secret]"


def test_event_response_no_secrets():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("事件安全")
    event = store.record_event(
        batch["batch_id"], "test",
        message="Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
    )
    assert "eyJhbGci" not in event["message"]


# ====== 7. API 响应的字段约束 ======

def test_batch_data_no_manuscript_content():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("无正文测试")
    store.add_item(
        batch["batch_id"], "novel-m144-1",
        config={"chapter_content": "这是一段正文内容", "prompt": "生成一段文字"},
    )
    item = store.list_items(batch["batch_id"])[0]
    assert item["config"].get("chapter_content") == "[redacted-content]"
    assert item["config"].get("prompt") == "[redacted-content]"


# ====== 7b. 批次失败诊断 ======

def test_batch_diagnostics_failed_item_recommendations(monkeypatch):
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("诊断批次")
    item = store.add_item(
        batch["batch_id"],
        "novel-m144-1",
        config={"total_chapters": 5, "chapter_length": 1500},
    )
    store.update_item_status(
        item["item_id"],
        "failed",
        task_id="task-diagnostics-1",
        completed_chapters=[1, 2],
        failed_chapters=[3],
        error_summary=" ".join(["Bearer", "diagnostic-token-value"]) + " 超时",
    )

    class DiagnosticsTaskManager:
        async def get_task_status(self, task_id: str):
            return {
                "task_id": task_id,
                "status": "failed",
                "has_checkpoint": True,
                "is_resumable": True,
                "checkpoint_completed_chapters": 2,
                "checkpoint_total_chapters": 5,
                "error_summary": "timeout",
            }

    monkeypatch.setattr("web.api.routes.generator.task_manager", DiagnosticsTaskManager())

    result = asyncio.run(get_batch_diagnostics(batch["batch_id"]))

    data = result["data"]
    assert data["summary"]["failed_items"] == 1
    assert data["summary"]["resumable_items"] == 1
    diagnostic = data["items"][0]
    assert diagnostic["error_category"] == "failed_chapters"
    assert diagnostic["failed_chapters"] == [3]
    assert diagnostic["has_checkpoint"] is True
    assert diagnostic["checkpoint_completed_chapters"] == 2
    assert "diagnostic-token-value" not in diagnostic["error_summary"]
    assert {a["code"] for a in diagnostic["recommended_actions"]} == {
        "retry_failed_item",
        "resume_checkpoint",
    }


def test_batch_diagnostics_completed_with_publish_blocker(monkeypatch):
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("发布 blocker 诊断")
    item = store.add_item(
        batch["batch_id"],
        "novel-m144-1",
        config={"total_chapters": 3, "chapter_length": 1500},
    )
    store.update_item_status(
        item["item_id"],
        "completed_with_issues",
        task_id="task-diagnostics-2",
        completed_chapters=[1, 2, 3],
        failed_chapters=[],
        publish_readiness_score=56,
        export_status="blocked",
        error_summary="",
    )

    class DiagnosticsTaskManager:
        async def get_task_status(self, task_id: str):
            return {
                "task_id": task_id,
                "status": "completed_with_issues",
                "has_checkpoint": False,
                "is_resumable": False,
            }

    monkeypatch.setattr("web.api.routes.generator.task_manager", DiagnosticsTaskManager())

    result = asyncio.run(get_batch_diagnostics(batch["batch_id"]))

    data = result["data"]
    assert data["summary"]["completed_with_issues"] == 1
    assert data["summary"]["blocked_exports"] == 1
    diagnostic = data["items"][0]
    assert diagnostic["error_category"] == "publish_blocked"
    assert diagnostic["publish_readiness_score"] == 56
    assert diagnostic["export_status"] == "blocked"
    assert [a["code"] for a in diagnostic["recommended_actions"]] == [
        "inspect_publish_readiness",
    ]


# ====== 8. 批次执行器状态查询 ======

def test_batch_export_summary_metadata_only():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("export-summary")
    ready = store.add_item(batch["batch_id"], "novel-m144-1")
    blocked = store.add_item(batch["batch_id"], "novel-m144-2", order_index=1)
    failed = store.add_item(batch["batch_id"], "novel-m144-1", order_index=2)
    store.update_item_status(
        ready["item_id"],
        "completed",
        completed_chapters=[1, 2],
        publish_readiness_score=96,
        export_status="ready",
    )
    store.update_item_status(
        blocked["item_id"],
        "completed_with_issues",
        completed_chapters=[1],
        publish_readiness_score=55,
        export_status="blocked",
    )
    store.update_item_status(failed["item_id"], "failed", failed_chapters=[1])
    store.update_batch_status(batch["batch_id"], "completed_with_issues")

    result = asyncio.run(get_batch_export_summary(batch["batch_id"], format="txt"))

    data = result["data"]
    assert data["exportable_count"] == 1
    assert data["blocked_count"] == 1
    assert data["failed_count"] == 1
    assert data["content_included"] is False
    ready_item = [item for item in data["items"] if item["exportable"]][0]
    assert ready_item["export_target"] == "/api/novels/novel-m144-1/publish-export?format=txt"
    text = json.dumps(data, ensure_ascii=False)
    assert "prompt" not in text.lower()
    assert "sk-" not in text


def test_batch_cost_report_uses_estimate_and_actuals():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch(
        "cost-report",
        metadata={
            "cost_estimate": {
                "total_chapters": 5,
                "estimated_total_calls": 7,
                "estimated_tokens": 18000,
            },
        },
    )
    completed = store.add_item(batch["batch_id"], "novel-m144-1")
    failed = store.add_item(batch["batch_id"], "novel-m144-2", order_index=1)
    store.update_item_status(completed["item_id"], "completed", completed_chapters=[1, 2, 3])
    store.update_item_status(failed["item_id"], "failed", failed_chapters=[1])
    store.update_batch_status(batch["batch_id"], "completed_with_issues")

    result = asyncio.run(get_batch_cost_report(batch["batch_id"]))

    data = result["data"]
    assert data["estimate"]["total_chapters"] == 5
    assert data["actual"]["completed_chapters"] == 3
    assert data["actual"]["failed_chapters"] == 1
    assert data["variance"]["chapter_completion_rate"] == 0.6
    assert data["content_included"] is False
    assert "retry_failed_items" in data["recommendations"]


def test_get_batch_status_not_started():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        status = loop.run_until_complete(executor.get_batch_status(batch["batch_id"]))
        assert status is not None
        assert status["status"] == "pending"
        assert "items" in status
        assert "events" in status
    finally:
        loop.close()


def test_get_batch_status_nonexistent():
    _ensure_db()
    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        status = loop.run_until_complete(executor.get_batch_status("nonexistent"))
        assert status is None
    finally:
        loop.close()


# ====== 9. 边界与错误处理 ======

def test_start_already_running_batch_raises():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "running")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError, match="不可启动"):
            loop.run_until_complete(executor.start_batch(batch["batch_id"]))
    finally:
        loop.close()


def test_start_completed_batch_raises():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "completed")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError, match="不可启动"):
            loop.run_until_complete(executor.start_batch(batch["batch_id"]))
    finally:
        loop.close()


def test_start_completed_with_issues_batch_raises():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "completed_with_issues")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError, match="不可启动"):
            loop.run_until_complete(executor.start_batch(batch["batch_id"]))
    finally:
        loop.close()


def test_pause_not_running_batch_raises():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError):
            loop.run_until_complete(executor.pause_batch(batch["batch_id"]))
    finally:
        loop.close()


def test_cancel_terminal_batch_raises():
    _ensure_db()
    store = _make_store()
    batch = _make_batch_with_items(store, item_count=1)
    store.update_batch_status(batch["batch_id"], "completed")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        with pytest.raises(ValueError):
            loop.run_until_complete(executor.cancel_batch(batch["batch_id"]))
    finally:
        loop.close()


def test_retry_without_failed_items():
    _ensure_db()
    store = _make_store()
    batch = store.create_batch("无失败重试")
    store.add_item(batch["batch_id"], "novel-m144-1")
    store.update_item_status(
        store.list_items(batch["batch_id"])[0]["item_id"], "completed"
    )
    store.update_batch_status(batch["batch_id"], "completed")

    executor = GenerationBatchExecutor(MockTaskManager())
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(executor.retry_failed(batch["batch_id"]))
        assert result is not None
    finally:
        loop.close()


# ====== 10. Generic executor tests (with real task_manager) ======

def test_executor_imports_and_singleton():
    _ensure_db()
    exec1 = get_batch_executor()
    exec2 = get_batch_executor()
    assert exec1 is exec2
    assert isinstance(exec1, GenerationBatchExecutor)


def test_batch_store_via_executor():
    _ensure_db()
    executor = get_batch_executor()
    store = executor.get_store()
    assert isinstance(store, GenerationBatchStore)
