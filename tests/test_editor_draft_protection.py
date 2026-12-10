"""编辑器候选稿、章节版本与旧稿快照的隔离回归。"""

import asyncio
import json
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


NOVEL_ID = "editor-protection-novel"
CHAPTER_ID = "editor-protection-chapter"
ORIGINAL = "旧稿：她把铜钥匙留在桌上，转身去找失踪的值班人。"
CANDIDATE = "候选稿：雨停后，她带着账页走进值房，发现了被撕去的姓名。"


@pytest.fixture
def editor_api(isolated_database, monkeypatch):
    from web.api.routes import chapters
    from web.api.services import chapter_write_service

    db = isolated_database
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        (NOVEL_ID, "隔离测试作品", "测试作者", "现实"),
    )
    db.execute_query(
        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (CHAPTER_ID, NOVEL_ID, 1, "旧标题", ORIGINAL, len(ORIGINAL)),
    )
    passed = {"passed": True, "issues": [], "summary": {}, "content_included": False}
    monkeypatch.setattr(chapter_write_service, "ensure_chapter_integrity_async", AsyncMock(return_value=passed))
    monkeypatch.setattr(chapter_write_service, "ensure_chapter_contract_async", AsyncMock(return_value=passed))
    monkeypatch.setattr(chapter_write_service, "save_chapter_result_contract_async", AsyncMock(return_value=passed))
    monkeypatch.setattr(chapter_write_service, "_index_narrative_sidecar", Mock())
    app = FastAPI()
    app.include_router(chapters.router, prefix="/api/chapters")
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, db


def _detail(client):
    response = client.get(f"/api/chapters/detail/{CHAPTER_ID}")
    assert response.status_code == 200
    return response.json()["data"]


def _snapshots(db):
    return db.fetch_all("SELECT * FROM chapter_revision_snapshots WHERE chapter_id = ?", (CHAPTER_ID,))


def _write(client, **changes):
    return client.put(f"/api/chapters/detail/{CHAPTER_ID}", json=changes)


def test_list_and_detail_include_same_opaque_content_version(editor_api):
    client, _ = editor_api
    detail = _detail(client)
    listed = client.get("/api/chapters/", params={"novel_id": NOVEL_ID}).json()["data"][0]
    assert re.fullmatch(r"[0-9a-f]{64}", detail.get("content_version", ""))
    assert listed["content_version"] == detail["content_version"]


def test_explicit_empty_content_creates_an_editable_draft_with_a_version(editor_api):
    client, db = editor_api
    response = client.post("/api/chapters/", json={
        "novel_id": NOVEL_ID, "title": "空白草稿", "content": "",
    })
    assert response.status_code == 200
    data = response.json()["data"]
    assert data.get("chapter_id")
    draft = client.get(f"/api/chapters/detail/{data['chapter_id']}").json()["data"]
    assert draft["content"] == ""
    assert draft["chapter_number"] == 2
    assert draft["word_count"] == 0
    assert re.fullmatch(r"[0-9a-f]{64}", data.get("content_version", ""))
    assert data["content_version"] == draft["content_version"]
    assert db.fetch_all("SELECT * FROM chapter_outlines WHERE novel_id = ?", (NOVEL_ID,)) == []


def test_empty_draft_creation_never_erases_an_existing_chapter(editor_api):
    client, db = editor_api
    response = client.post("/api/chapters/", json={
        "novel_id": NOVEL_ID, "chapter_number": 1, "title": "空白草稿", "content": "",
    })
    assert response.status_code == 409
    assert _detail(client)["content"] == ORIGINAL
    assert _snapshots(db) == []


def test_omitted_content_preserves_outline_only_creation(editor_api):
    client, db = editor_api
    response = client.post("/api/chapters/", json={
        "novel_id": NOVEL_ID, "chapter_number": 2, "title": "大纲占位",
    })
    assert response.status_code == 200
    assert "chapter_id" not in response.json()["data"]
    assert len(db.fetch_all("SELECT * FROM chapters WHERE novel_id = ?", (NOVEL_ID,))) == 1
    assert db.fetch_one("SELECT title FROM chapter_outlines WHERE novel_id = ?", (NOVEL_ID,))["title"] == "大纲占位"


def test_update_keeps_a_snapshot_even_for_legacy_clients(editor_api):
    client, db = editor_api
    response = _write(client, title="新标题", content=CANDIDATE, word_count=len(CANDIDATE))
    assert response.status_code == 200
    snapshots = _snapshots(db)
    assert len(snapshots) == 1
    assert snapshots[0]["before_content"] == ORIGINAL
    assert snapshots[0]["after_content"] == CANDIDATE
    assert snapshots[0]["title"] == "旧标题"
    data = response.json()["data"]
    assert data["saved"] is True
    assert data["snapshot_created"] is True
    assert data["revision_id"] == snapshots[0]["id"]
    assert data["content_version"] == _detail(client)["content_version"]


def test_stale_version_does_not_write_or_create_snapshot(editor_api):
    client, db = editor_api
    response = _write(client, content=CANDIDATE, expected_content_version="0" * 64)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "chapter_version_conflict"
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == ORIGINAL
    assert _snapshots(db) == []
    assert ORIGINAL not in response.text
    assert CANDIDATE not in response.text


def test_noop_request_cannot_claim_a_stale_version_was_saved(editor_api):
    client, _ = editor_api
    response = _write(client, expected_content_version="0" * 64)
    assert response.status_code == 409


def test_edit_during_quality_check_cannot_be_overwritten(editor_api, monkeypatch):
    from web.api.services import chapter_write_service

    client, db = editor_api
    version = _detail(client)["content_version"]
    newer_content = "质量检查期间，另一个写入者保存了这段新正文。"

    async def concurrent_edit(*args, **kwargs):
        await db.async_execute_query(
            "UPDATE chapters SET content = ?, word_count = ? WHERE id = ?",
            (newer_content, len(newer_content), CHAPTER_ID),
        )
        return {"passed": True, "issues": []}

    monkeypatch.setattr(chapter_write_service, "ensure_chapter_contract_async", concurrent_edit)
    response = _write(client, content=CANDIDATE, expected_content_version=version)
    assert response.status_code == 409
    assert _detail(client)["content"] == newer_content
    assert _snapshots(db) == []


@pytest.mark.parametrize("invalid_version", ["", "bad", "A" * 64, "f" * 63, 17, True])
def test_invalid_version_is_rejected_before_writing(editor_api, invalid_version):
    client, db = editor_api
    response = _write(client, content=CANDIDATE, expected_content_version=invalid_version)
    assert response.status_code == 422
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == ORIGINAL
    assert _snapshots(db) == []


def test_successful_save_changes_version_and_old_version_cannot_be_reused(editor_api):
    client, db = editor_api
    before = _detail(client)
    version = before.get("content_version", "0" * 64)
    first = _write(client, content=CANDIDATE, expected_content_version=version)
    assert first.status_code == 200
    new_version = first.json()["data"].get("content_version")
    assert new_version and new_version != version
    second = _write(client, content="另一个过期结果", expected_content_version=version)
    assert second.status_code == 409
    assert len(_snapshots(db)) == 1
    assert _detail(client)["content"] == CANDIDATE


def test_title_only_change_also_invalidates_version(editor_api):
    client, _ = editor_api
    version = _detail(client).get("content_version", "0" * 64)
    first = _write(client, title="已经改过的标题", expected_content_version=version)
    assert first.status_code == 200
    second = _write(client, content=CANDIDATE, expected_content_version=version)
    assert second.status_code == 409


def test_identical_save_does_not_create_duplicate_snapshot(editor_api):
    client, db = editor_api
    version = _detail(client).get("content_version", "0" * 64)
    response = _write(client, title="旧标题", content=ORIGINAL, word_count=len(ORIGINAL), expected_content_version=version)
    assert response.status_code == 200
    assert response.json()["data"].get("snapshot_created") is False
    assert response.json()["data"]["content_version"] == version
    assert _snapshots(db) == []


def test_two_concurrent_saves_with_same_version_cannot_both_win(editor_api):
    client, db = editor_api
    version = _detail(client).get("content_version", "0" * 64)
    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(
            lambda text: _write(client, content=text, expected_content_version=version),
            [CANDIDATE, "另一个窗口写下的不同正文"],
        ))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert len(_snapshots(db)) == 1


def test_snapshot_and_content_update_are_one_transaction(editor_api):
    client, db = editor_api
    db.execute_query(
        """CREATE TRIGGER fail_editor_update BEFORE UPDATE ON chapters
           BEGIN SELECT RAISE(ABORT, 'isolated update failure'); END"""
    )
    response = _write(client, content=CANDIDATE)
    assert response.status_code == 500
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == ORIGINAL
    assert _snapshots(db) == []


def test_snapshot_failure_prevents_content_update(editor_api):
    client, db = editor_api
    db.execute_query(
        """CREATE TRIGGER fail_editor_snapshot BEFORE INSERT ON chapter_revision_snapshots
           BEGIN SELECT RAISE(ABORT, 'isolated snapshot failure'); END"""
    )
    response = _write(client, content=CANDIDATE)
    assert response.status_code == 500
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == ORIGINAL


def test_metadata_failure_after_committed_save_is_not_reported_as_unsaved(editor_api, monkeypatch):
    from web.api.services import chapter_write_service

    client, db = editor_api
    monkeypatch.setattr(
        chapter_write_service, "save_chapter_result_contract_async",
        AsyncMock(side_effect=sqlite3.OperationalError("isolated metadata write failure")),
    )
    response = _write(client, content=CANDIDATE)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["saved"] is True
    assert data["post_save_warning"]
    assert data["content_version"] == _detail(client)["content_version"]
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == CANDIDATE
    assert len(_snapshots(db)) == 1


def test_editor_snapshot_reuses_confirmed_rollback_and_restores_title(editor_api, monkeypatch):
    from web.api.services import chapter_result_contract

    client, db = editor_api
    monkeypatch.setattr(chapter_result_contract, "save_chapter_result_contract_sync", Mock(return_value={}))
    response = _write(client, title="新标题", content=CANDIDATE)
    assert response.status_code == 200
    revision_id = response.json()["data"].get("revision_id")
    assert revision_id
    result = client.post(f"/api/chapters/revisions/{revision_id}/rollback", json={"confirm_rollback": True})
    assert result.status_code == 200
    assert result.json()["data"]["rolled_back"] is True
    restored = _detail(client)
    assert restored["content"] == ORIGINAL
    assert restored["title"] == "旧标题"
    assert _snapshots(db)[0]["status"] == "rolled_back"


def test_old_editor_snapshot_cannot_rollback_over_a_newer_edit(editor_api, monkeypatch):
    from web.api.services import chapter_result_contract

    client, _ = editor_api
    monkeypatch.setattr(chapter_result_contract, "save_chapter_result_contract_sync", Mock(return_value={}))
    first = _write(client, content=CANDIDATE)
    first_revision = first.json()["data"].get("revision_id")
    assert first_revision
    latest_content = "已经在候选之后继续手写的新正文"
    assert _write(client, content=latest_content).status_code == 200
    rollback = client.post(f"/api/chapters/revisions/{first_revision}/rollback", json={"confirm_rollback": True})
    assert rollback.status_code == 409
    assert _detail(client)["content"] == latest_content


def test_generation_preview_explicitly_reports_not_saved(editor_api, monkeypatch):
    from web.api.services import ai_generation, reference_search

    _, db = editor_api
    text = "她决定寻找账页，却被门房拦住。她发现铜钥匙可以打开暗格，拿到证据后失去了退路。门外是谁？" * 65
    monkeypatch.setattr(ai_generation, "LLMClient", Mock())
    monkeypatch.setattr(ai_generation, "_llm_generate", AsyncMock(return_value=text))
    monkeypatch.setattr(ai_generation.PromptAssembler, "assemble_chapter_prompt", Mock(return_value={"full_prompt": "隔离提示", "system_prompt": "隔离测试"}))
    monkeypatch.setattr(reference_search, "search_references_for_generation", AsyncMock(return_value=[]))
    request = ai_generation.ChapterGenerateRequest(
        novel_id=NOVEL_ID, chapter_title="候选标题", chapter_number=1,
        outline="她寻找账页", previous_chapter="前文", characters_info="测试人物",
        world_setting="测试世界", auto_save=False, reference_mode="off",
    )
    result = asyncio.run(ai_generation.generate_chapter(request))
    assert result["data"].get("saved") is False
    assert result["data"].get("save_status") == "preview"
    assert db.fetch_one("SELECT content FROM chapters WHERE id = ?", (CHAPTER_ID,))["content"] == ORIGINAL
    assert _snapshots(db) == []
