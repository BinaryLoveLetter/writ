import asyncio

from fastapi.testclient import TestClient

from web.api.services.artifact_store import create_artifact
from web.api.services.chapter_edit_store import chapter_content_version
from web.api.services.chapter_write_service import save_chapter_content_async


def _reset_db_connection(db):
    conn = getattr(db._local, "db_connection", None)
    if conn is not None:
        conn.close()
        db._local.db_connection = None


def _content(seed: str, variant: str) -> str:
    if seed == "顾测试":
        return (
            "顾测试决定调查账册缺页，为了取得内院令牌，他把银哨交给沈管事。\n"
            "沈管事突然封锁档案房，巡逻灯扫过窗纸，他因此暴露了袖口的黑砂。\n"
            "他发现黑砂标记指向废弃水渠，打开铁栅后拿到密信，却也被困在水道里。\n"
            "渠底有人敲击铁管问：你是否见过那枚旧印？"
        )
    return (
        f"{seed}决定追查{variant}缺页，为了拿到外门通行牌，他把铜钥匙交给顾管事。\n"
        f"可顾管事突然锁上药堂，追兵脚步停在门外，他因此暴露了朱砂指印。\n"
        f"他发现第二枚指印来自失踪师兄，撕开账页后拿到新证据，却被锁链扣在屋内。\n"
        f"门后有人低声问：你终于知道那个姓氏了？"
    )


def test_creation_workbench_full_chain_api_e2e(tmp_path, monkeypatch):
    import web.database as db
    from web.api.services import auto_backup
    from web.api.services import quality_recheck
    from web.main import app

    db_dir = tmp_path / "data"
    monkeypatch.setattr(db, "DB_DIR", db_dir)
    monkeypatch.setattr(db, "DB_PATH", db_dir / "novel_writer.db")
    monkeypatch.setattr(db, "BACKUP_DIR", db_dir / "backups")
    monkeypatch.setattr(db, "REF_TEXT_DIR", db_dir / "reference_texts")
    monkeypatch.setattr(auto_backup.scheduler, "start", lambda: None)
    monkeypatch.setattr(auto_backup.scheduler, "stop", lambda: None)
    _reset_db_connection(db)

    async def fake_self_check(_request):
        return {
            "success": True,
            "data": {
                "check_result": "目标明确 PASS\n综合判定 PASS",
                "overall_rating": "PASS",
                "overall_score": 92,
                "fail_count": 0,
                "partial_count": 0,
                "pass_count": 2,
                "saved": True,
            },
        }

    monkeypatch.setattr(quality_recheck.ai_generation, "self_check_chapter", fake_self_check)

    with TestClient(app) as client:
        novel_resp = client.post(
            "/api/novels/",
            json={
                "title": "全链路 E2E 小说",
                "author": "测试作者",
                "genre": "玄幻",
                "description": "创建到撤销的完整链路验证",
                "target_chapters": 2,
                "chapter_length": 1200,
            },
        )
        assert novel_resp.status_code == 200
        novel_id = novel_resp.json()["data"]["novel_id"]

        chapter_ids = {}
        before_contents = {}
        for number, seed, variant in ((1, "林测试", "名册"), (2, "顾测试", "账册")):
            content = _content(seed, variant)
            chapter_resp = client.post(
                "/api/chapters/",
                json={
                    "novel_id": novel_id,
                    "chapter_number": number,
                    "title": f"第{number}章",
                    "content": content,
                },
            )
            assert chapter_resp.status_code == 200, chapter_resp.text
            chapter_ids[number] = chapter_resp.json()["data"]["chapter_id"]
            before_contents[number] = content

        workflow_resp = client.get(f"/api/novels/{novel_id}/workflow")
        assert workflow_resp.status_code == 200
        assert workflow_resp.json()["data"]["steps"]

        for number in (1, 2):
            chapter_id = chapter_ids[number]
            content = before_contents[number]
            plan = create_artifact(
                novel_id=novel_id,
                chapter_number=number,
                artifact_type="plan",
                content=f"第{number}章生成计划",
                status="approved",
            )
            candidate = create_artifact(
                novel_id=novel_id,
                chapter_id=chapter_id,
                chapter_number=number,
                artifact_type="candidate",
                content=content,
                parent_artifact_id=plan["id"],
                parent_relation="generated_from",
            )
            reviewed = create_artifact(
                novel_id=novel_id,
                chapter_id=chapter_id,
                chapter_number=number,
                artifact_type="reviewed_candidate",
                content=content,
                parent_artifact_id=candidate["id"],
                parent_relation="reviewed_by",
                status="approved",
            )
            saved = asyncio.run(
                save_chapter_content_async(
                    novel_id=novel_id,
                    chapter_number=number,
                    title=f"第{number}章",
                    content=content,
                    artifact_parent_id=reviewed["id"],
                    index_narrative=False,
                )
            )
            assert saved["manuscript_artifact"]["artifact_type"] == "manuscript"

            quality_resp = client.post(
                f"/api/chapters/detail/{chapter_id}/quality-recheck",
                json={"artifact_id": reviewed["id"], "confirm_llm": True},
            )
            assert quality_resp.status_code == 200
            assert quality_resp.json()["data"]["llm_called"] is True

            evidence_resp = client.get(f"/api/chapters/detail/{chapter_id}/evidence-chain")
            assert evidence_resp.status_code == 200
            evidence = evidence_resp.json()["data"]
            assert evidence["has_manuscript"] is True
            assert evidence["has_reviewed_candidate"] is True
            assert evidence["quality_report"]["artifact_id"] == reviewed["id"]

        revision_items = []
        for number in (1, 2):
            chapter = db.fetch_one(
                "SELECT * FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, number),
            )
            after_content = chapter["content"].replace("朱砂指印", "青玉指印").replace("锁链", "铜锁")
            if after_content == chapter["content"]:
                after_content += "\n修订补充：他在水道尽头发现了新的线索。"
            revision_items.append(
                {
                    "chapter_number": number,
                    "chapter_id": chapter["id"],
                    "before_content": chapter["content"],
                    "after_content": after_content,
                    "expected_content_version": chapter_content_version(chapter),
                }
            )

        preview_resp = client.post(
            "/api/chapters/revision-batches/preview",
            json={"items": revision_items},
        )
        assert preview_resp.status_code == 200
        assert preview_resp.json()["data"]["status"] == "preview_ready"

        apply_resp = client.post(
            "/api/chapters/revision-batches/apply",
            json={
                "novel_id": novel_id,
                "items": revision_items,
                "confirm_apply": True,
                "start_chapter": 1,
                "end_chapter": 2,
                "chapter_numbers": [1, 2],
            },
        )
        assert apply_resp.status_code == 200, apply_resp.text
        batch = apply_resp.json()["data"]
        assert batch["status"] == "completed"

        item_undo_resp = client.post(
            f"/api/chapters/revision-batches/{batch['batch_id']}/items/1/undo",
            json={"confirm_undo": True},
        )
        assert item_undo_resp.status_code == 200
        assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == before_contents[1]

        batch_undo_resp = client.post(
            f"/api/chapters/revision-batches/{batch['batch_id']}/undo",
            json={"confirm_undo": True},
        )
        assert batch_undo_resp.status_code == 200
        assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 2")["content"] == before_contents[2]
        assert db.fetch_one("SELECT content FROM chapters WHERE chapter_number = 1")["content"] == before_contents[1]
