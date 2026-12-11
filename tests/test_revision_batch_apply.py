import asyncio

import pytest

from web.api.services.chapter_edit_store import chapter_content_version
from web.api.services.revision_batch_apply import apply_revision_batch


def _setup(db):
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("revision-batch-novel", "批量修订测试", "测试作者", "都市"),
    )
    before = "林测试决定追查名册缺页，为了拿到外门通行牌，他把铜钥匙交给顾管事。\n可顾管事突然锁上药堂，追兵脚步停在门外，他因此暴露了朱砂指印。\n他发现第二枚指印来自失踪师兄，撕开账页后拿到新证据，却被锁链扣在屋内。\n门后有人低声问：你终于知道那个姓氏了？"
    after = before.replace("他因此暴露了朱砂指印", "他当众亮出了朱砂指印").replace("却被锁链扣在屋内", "却被铜锁困在屋内")
    before_two = before.replace("林测试", "顾测试").replace("名册缺页", "账页缺页").replace("外门通行牌", "内院通行牌").replace("第二枚指印", "第三枚指印").replace("门后有人低声问", "门外有人敲门问")
    for number, content in ((1, before), (2, before_two)):
        db.execute_query(
            """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (f"chapter-{number}", "revision-batch-novel", number, f"第{number}章", content, len(content)),
        )
    return before, after


def test_apply_revision_batch_requires_explicit_confirmation(isolated_database):
    db = isolated_database
    before, after = _setup(db)
    item = {
        "chapter_number": 1,
        "before_content": before,
        "after_content": after,
        "expected_content_version": chapter_content_version(db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")),
    }

    with pytest.raises(ValueError, match="显式确认"):
        asyncio.run(apply_revision_batch(novel_id="revision-batch-novel", items=[item]))
import asyncio
import json

from web.api.services.chapter_edit_store import chapter_content_version
from web.api.services.revision_batch_apply import apply_revision_batch


def test_apply_revision_batch_saves_snapshots_and_partial_failures(isolated_database):
    db = isolated_database
    before, after = _setup(db)
    chapter_one = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    chapter_two = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 2")
    items = [
        {
            "chapter_number": 1,
            "before_content": before,
            "after_content": after,
            "expected_content_version": chapter_content_version(chapter_one),
        },
        {
            "chapter_number": 2,
            "before_content": chapter_two["content"],
            "after_content": chapter_two["content"].replace("内院通行牌", "禁地通行牌"),
            "expected_content_version": "stale-version",
        },
    ]

    result = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=items,
            confirm_apply=True,
        )
    )

    assert result["status"] == "partially_applied"
    assert result["total_items"] == 2
    assert result["completed_count"] == 1
    assert result["failed_count"] == 1
    assert result["items"][0]["status"] == "applied"
    assert result["items"][1]["status"] == "failed"
    assert result["items"][1]["error_code"] == "chapter_version_conflict"

    batch = db.fetch_one("SELECT * FROM chapter_revision_batches WHERE id = ?", (result["batch_id"],))
    stored_items = db.fetch_all(
        "SELECT * FROM chapter_revision_batch_items WHERE batch_id = ? ORDER BY chapter_number",
        (result["batch_id"],),
    )
    snapshots = db.fetch_all(
        "SELECT * FROM chapter_revision_snapshots WHERE batch_id = ? ORDER BY chapter_number",
        (result["batch_id"],),
    )

    assert batch["status"] == "partially_applied"
    assert batch["preview_only"] == 0
    assert [item["execution_status"] for item in stored_items] == ["applied", "failed"]
    assert stored_items[0]["revision_id"] == snapshots[0]["id"]
    assert snapshots[0]["undo_group_id"]
    assert json.loads(snapshots[0]["after_self_check"])["editor_content_version"]
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == after
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 2")["content"] == chapter_two["content"]
    candidates = db.fetch_all(
        "SELECT chapter_number FROM chapter_artifacts WHERE artifact_type = 'revision_candidate' ORDER BY chapter_number"
    )
    assert [row["chapter_number"] for row in candidates] == [1, 2]
import asyncio

import pytest

from web.api.services.chapter_edit_store import chapter_content_version
from web.api.services.revision_batch_apply import (
    apply_revision_batch,
    undo_revision_batch,
    undo_revision_batch_item,
)


def _apply_first_chapter(db):
    before, after = _setup(db)
    chapter = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    result = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[{
                "chapter_number": 1,
                "before_content": before,
                "after_content": after,
                "expected_content_version": chapter_content_version(chapter),
            }],
            confirm_apply=True,
        )
    )
    return result, before, after


def test_undo_revision_batch_item_restores_only_selected_chapter(isolated_database):
    db = isolated_database
    _setup(db)
    chapter_one = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    chapter_two = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 2")
    before_one = chapter_one["content"]
    before_two = chapter_two["content"]
    result = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[
                {
                    "chapter_number": 1,
                    "before_content": before_one,
                    "after_content": before_one.replace("朱砂指印", "青玉指印"),
                    "expected_content_version": chapter_content_version(chapter_one),
                },
                {
                    "chapter_number": 2,
                    "before_content": before_two,
                    "after_content": before_two.replace("账页缺页", "地契缺页"),
                    "expected_content_version": chapter_content_version(chapter_two),
                },
            ],
            confirm_apply=True,
        )
    )

    undone = undo_revision_batch_item(
        batch_id=result["batch_id"],
        chapter_number=1,
        confirm_undo=True,
    )

    assert undone["items"][0]["status"] == "rolled_back"
    assert undone["items"][1]["status"] == "applied"
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == before_one
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 2")["content"] != before_two

    with pytest.raises(ValueError, match="没有可撤销"):
        undo_revision_batch_item(
            batch_id=result["batch_id"],
            chapter_number=1,
            confirm_undo=True,
        )


def test_undo_revision_batch_restores_all_applied_chapters_once(isolated_database):
    db = isolated_database
    _setup(db)
    chapter_one = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    chapter_two = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 2")
    before_one = chapter_one["content"]
    before_two = chapter_two["content"]
    result = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[
                {
                    "chapter_number": 1,
                    "before_content": before_one,
                    "after_content": before_one.replace("朱砂指印", "青玉指印"),
                    "expected_content_version": chapter_content_version(chapter_one),
                },
                {
                    "chapter_number": 2,
                    "before_content": before_two,
                    "after_content": before_two.replace("账页缺页", "地契缺页"),
                    "expected_content_version": chapter_content_version(chapter_two),
                },
            ],
            confirm_apply=True,
        )
    )

    undone = undo_revision_batch(batch_id=result["batch_id"], confirm_undo=True)

    assert undone["status"] == "rolled_back"
    assert [item["status"] for item in undone["items"]] == ["rolled_back", "rolled_back"]
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == before_one
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 2")["content"] == before_two

    with pytest.raises(ValueError, match="没有可撤销"):
        undo_revision_batch(batch_id=result["batch_id"], confirm_undo=True)


def test_undo_revision_batch_rejects_when_current_chapter_changed(isolated_database):
    db = isolated_database
    result, before, after = _apply_first_chapter(db)
    current = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    db.execute_query(
        "UPDATE chapters SET content = ? WHERE chapter_number = 1",
        (current["content"] + "\n后来的人工编辑。",),
    )

    with pytest.raises(Exception) as error:
        undo_revision_batch(batch_id=result["batch_id"], confirm_undo=True)

    assert error.value.__class__.__name__ == "ChapterVersionConflictError"
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"].endswith("后来的人工编辑。")
import asyncio

import pytest

from web.api.services.chapter_edit_store import chapter_content_version
from web.api.services.revision_batch_apply import apply_revision_batch


def test_revision_batch_selection_validates_range_and_explicit_set(isolated_database):
    db = isolated_database
    before, after = _setup(db)
    chapter = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    item = {
        "chapter_number": 1,
        "before_content": before,
        "after_content": after,
        "expected_content_version": chapter_content_version(chapter),
    }

    with pytest.raises(ValueError, match="起始章节范围"):
        asyncio.run(
            apply_revision_batch(
                novel_id="revision-batch-novel",
                items=[item],
                start_chapter=2,
                preview_only=True,
            )
        )
    with pytest.raises(ValueError, match="必须与修订条目一致"):
        asyncio.run(
            apply_revision_batch(
                novel_id="revision-batch-novel",
                items=[item],
                chapter_numbers=[2],
                preview_only=True,
            )
        )


def test_revision_batch_preview_only_does_not_write(isolated_database):
    db = isolated_database
    before, after = _setup(db)
    chapter = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    result = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[{
                "chapter_number": 1,
                "before_content": before,
                "after_content": after,
                "expected_content_version": chapter_content_version(chapter),
            }],
            start_chapter=1,
            end_chapter=1,
            chapter_numbers=[1],
            preview_only=True,
        )
    )

    assert result["status"] == "preview_ready"
    assert result["preview_only"] is True
    assert result["selection"] == {
        "start_chapter": 1,
        "end_chapter": 1,
        "chapter_numbers": [1],
    }
    assert db.fetch_all("SELECT id FROM chapter_revision_batches") == []
    assert db.fetch_all("SELECT id FROM chapter_revision_snapshots") == []
    candidates = db.fetch_all(
        "SELECT artifact_type, status FROM chapter_artifacts WHERE artifact_type = 'revision_candidate'"
    )
    assert len(candidates) == 1
    assert candidates[0]["status"] == "draft"


def test_repeated_apply_conflicts_without_overwriting_first_result(isolated_database):
    db = isolated_database
    before, after = _setup(db)
    chapter = db.fetch_one("SELECT * FROM chapters WHERE chapter_number = 1")
    item = {
        "chapter_number": 1,
        "before_content": before,
        "after_content": after,
        "expected_content_version": chapter_content_version(chapter),
    }

    first = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[item],
            confirm_apply=True,
        )
    )
    repeated = asyncio.run(
        apply_revision_batch(
            novel_id="revision-batch-novel",
            items=[item],
            confirm_apply=True,
        )
    )

    assert first["status"] == "completed"
    assert repeated["status"] == "failed"
    assert repeated["failed_count"] == 1
    assert repeated["items"][0]["error_code"] == "chapter_version_conflict"
    assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == after
