import uuid

import asyncio
import pytest

from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.narrative.indexer import index_saved_chapter
from web.api.services.novel_generator import GenerationConfig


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
           (id, title, author, genre, description, target_chapters, chapter_length)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (novel_id, "Narrative Phase A", "tester", "玄幻", "测试", 3, 1000),
    )
    return novel_id


def _insert_character(db, novel_id, name):
    character_id = str(uuid.uuid4())
    db.execute_query(
        """INSERT INTO characters
           (id, novel_id, name, role)
           VALUES (?, ?, ?, ?)""",
        (character_id, novel_id, name, "主角"),
    )
    return character_id


def test_index_saved_chapter_writes_scenes_evidence_and_entities(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "陈平安")

    content = "陈平安来到剑气长城，取出玉牌。\n\n夜色降临，他在城头想起宁姚。"
    result = index_saved_chapter(novel_id, 1, content)

    assert result.scenes_indexed == 2
    assert result.evidence_indexed == 2
    assert result.entities_touched >= 1
    assert result.events_indexed >= 1
    assert result.projections_updated >= 1

    scenes = db.fetch_all(
        "SELECT * FROM narrative_scenes WHERE novel_id = ? AND chapter_number = ? ORDER BY scene_index",
        (novel_id, 1),
    )
    evidence = db.fetch_all(
        """SELECT e.*
           FROM narrative_evidence e
           JOIN narrative_scenes s ON s.id = e.scene_id
           WHERE e.novel_id = ? AND e.chapter_number = ?
           ORDER BY s.scene_index""",
        (novel_id, 1),
    )
    character = db.fetch_one(
        """SELECT * FROM narrative_entities
           WHERE novel_id = ? AND entity_type = 'character' AND canonical_name = ?""",
        (novel_id, "陈平安"),
    )

    assert len(scenes) == 2
    assert len(evidence) == 2
    assert character is not None
    assert "剑气长城" in evidence[0]["evidence_text"]
    _reset_db_connection(db)


def test_index_saved_chapter_is_idempotent_per_chapter(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "陈平安")

    first = "陈平安来到剑气长城。\n\n他取出玉牌。"
    second = "陈平安回到小镇。"

    index_saved_chapter(novel_id, 2, first)
    index_saved_chapter(novel_id, 2, second)

    scenes = db.fetch_all(
        "SELECT * FROM narrative_scenes WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 2),
    )
    evidence = db.fetch_all(
        "SELECT * FROM narrative_evidence WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 2),
    )

    assert len(scenes) == 1
    assert len(evidence) == 1
    assert evidence[0]["evidence_text"] == second
    events = db.fetch_all(
        "SELECT * FROM narrative_events WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 2),
    )
    assert len(events) == 1
    _reset_db_connection(db)


@pytest.mark.asyncio
async def test_chapter_save_runs_narrative_indexing_without_changing_save(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "陈平安")
    monkeypatch.setattr(
        "web.api.services.memory_system.NovelMemorySystem.post_chapter_update",
        lambda self, chapter_number, chapter_content: None,
    )

    engine = ChapterGenerationEngine(
        GenerationConfig(novel_id=novel_id, total_chapters=1, chapter_length=1000)
    )
    chapter_content = (
        "陈平安决定进入剑气长城寻找失踪的同伴，但守门剑修突然拦住去路。\n\n"
        "他发现玉牌是通行钥匙，冒着身份暴露的风险打开城门；"
        "然而门后响起追兵的脚步，来者是谁？"
    )
    await engine._save_chapter(
        novel_id,
        1,
        {
            "title": "第一章",
            "content": chapter_content,
            "word_count": len(chapter_content),
        },
    )

    chapter = db.fetch_one(
        "SELECT title, content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 1),
    )
    scenes = db.fetch_all(
        "SELECT scene_index FROM narrative_scenes WHERE novel_id = ? AND chapter_number = ? ORDER BY scene_index",
        (novel_id, 1),
    )

    assert chapter["title"] == "第一章"
    assert "剑气长城" in chapter["content"]
    assert [row["scene_index"] for row in scenes] == [1, 2]
    _reset_db_connection(db)


def test_phase_b_extracts_item_hook_and_character_projections(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf \u795e\u79d8 clue."
    result = index_saved_chapter(novel_id, 3, content)

    events = db.fetch_all(
        "SELECT event_type FROM narrative_events WHERE novel_id = ? AND chapter_number = ? ORDER BY event_type",
        (novel_id, 3),
    )
    event_types = [row["event_type"] for row in events]
    projections = db.fetch_all(
        "SELECT projection_type FROM narrative_projections WHERE novel_id = ? ORDER BY projection_type",
        (novel_id,),
    )
    projection_types = [row["projection_type"] for row in projections]

    assert result.events_indexed >= 3
    assert "CHARACTER_APPEARS" in event_types
    assert "ITEM_ACQUIRED" in event_types
    assert "HOOK_PLANTED" in event_types
    assert "character_presence" in projection_types
    assert "item_state" in projection_types
    assert "hook_state" in projection_types
    _reset_db_connection(db)


def test_rebuild_projections_replays_stored_events(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf \u795e\u79d8 clue."
    index_saved_chapter(novel_id, 4, content)

    before = db.fetch_all(
        "SELECT projection_type, entity_id FROM narrative_projections WHERE novel_id = ? ORDER BY projection_type, entity_id",
        (novel_id,),
    )
    assert before

    db.execute_query("DELETE FROM narrative_projections WHERE novel_id = ?", (novel_id,))
    assert db.fetch_all("SELECT * FROM narrative_projections WHERE novel_id = ?", (novel_id,)) == []

    from web.api.services.narrative.replay import rebuild_projections

    result = rebuild_projections(novel_id)
    after = db.fetch_all(
        "SELECT projection_type, entity_id FROM narrative_projections WHERE novel_id = ? ORDER BY projection_type, entity_id",
        (novel_id,),
    )

    assert result.events_replayed >= 3
    assert result.projections_rebuilt >= 3
    assert after == before
    _reset_db_connection(db)


def test_narrative_diagnostics_returns_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf \u795e\u79d8 clue."
    index_saved_chapter(novel_id, 5, content)

    from web.api.services.narrative.diagnostics import build_narrative_diagnostics

    diagnostics = build_narrative_diagnostics(novel_id, recent_limit=2)

    assert diagnostics["exists"] is True
    assert diagnostics["content_included"] is False
    assert diagnostics["summary"]["scenes"] == 2
    assert diagnostics["summary"]["events"] >= 3
    assert diagnostics["event_counts"]["CHARACTER_APPEARS"] >= 1
    assert len(diagnostics["recent_evidence"]) == 2
    assert "evidence_text" not in diagnostics["recent_evidence"][0]
    assert "preview" in diagnostics["recent_evidence"][0]
    _reset_db_connection(db)


def test_narrative_context_preview_returns_plan_and_evidence_refs(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf \u795e\u79d8 clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.context_pack import build_narrative_context_preview

    preview = build_narrative_context_preview(novel_id, chapter_number=2, evidence_limit=3)

    assert preview.content_included is False
    assert preview.target_chapter == 2
    assert preview.query_plan.content_included is False
    assert preview.query_plan.needs
    assert preview.evidence_refs
    assert preview.guards["llm_calls"] is False
    assert preview.guards["default_generation_prompt_changed"] is False
    dumped = preview.model_dump()
    assert "evidence_text" not in str(dumped)
    assert "full_source_text_included" in dumped["guards"]
    assert all(ref.preview for ref in preview.evidence_refs)
    _reset_db_connection(db)


def test_context_shadow_report_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf \u795e\u79d8 clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.shadow_compare import build_context_shadow_report
    from web.api.services import vector_search

    def fail_semantic_search(*args, **kwargs):
        raise AssertionError("shadow diagnostics must not load semantic vector recall")

    monkeypatch.setattr(vector_search, "semantic_search", fail_semantic_search)

    report = asyncio.run(
        build_context_shadow_report(novel_id, chapter_number=2, evidence_limit=3)
    )

    dumped = report.model_dump()
    assert report.content_included is False
    assert report.audit_id
    assert report.llm_calls is False
    assert report.default_generation_prompt_changed is False
    assert report.legacy["section_count"] >= 1
    assert report.narrative["evidence_ref_count"] >= 1
    assert "legacy_estimated_tokens" in report.comparison
    assert "evidence_text" not in str(dumped)
    assert content not in str(dumped)
    audits = db.fetch_all(
        "SELECT * FROM narrative_context_shadow_audits WHERE novel_id = ?",
        (novel_id,),
    )
    assert len(audits) == 1
    assert audits[0]["id"] == report.audit_id
    assert "evidence_text" not in audits[0]["report_json"]
    assert content not in audits[0]["report_json"]
    _reset_db_connection(db)


def test_context_shadow_drill_persists_range_metadata(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    first = "Hero \u5f97\u5230 \u7389\u724c."
    second = "Hero returns. The \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, first)
    index_saved_chapter(novel_id, 2, second)

    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    drill = asyncio.run(
        run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=2, evidence_limit=2)
    )

    dumped = drill.model_dump()
    assert drill.content_included is False
    assert drill.llm_calls is False
    assert drill.default_generation_prompt_changed is False
    assert drill.chapter_count == 2
    assert len(drill.reports) == 2
    assert len(drill.summary["audit_ids"]) == 2
    assert "avg_evidence_coverage" in drill.summary
    audits = db.fetch_all(
        "SELECT id FROM narrative_context_shadow_audits WHERE novel_id = ?",
        (novel_id,),
    )
    assert len(audits) == 2
    assert "evidence_text" not in str(dumped)
    assert first not in str(dumped)
    assert second not in str(dumped)
    _reset_db_connection(db)


def test_context_shadow_trend_summarizes_persisted_audits(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    first = "Hero \u5f97\u5230 \u7389\u724c."
    second = "Hero returns. The \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, first)
    index_saved_chapter(novel_id, 2, second)

    from web.api.services.narrative.shadow_audit_store import build_shadow_audit_trend
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=2, evidence_limit=2))
    trend = build_shadow_audit_trend(novel_id, limit=10)

    dumped = trend.model_dump()
    assert trend.content_included is False
    assert trend.audit_count == 2
    assert trend.chapter_count == 2
    assert len(trend.chapters) == 2
    assert "avg_evidence_coverage" in trend.summary
    assert trend.summary["coverage_trend"] in {"up", "down", "flat"}
    assert len(trend.recent_audits) == 2
    assert "evidence_text" not in str(dumped)
    assert first not in str(dumped)
    assert second not in str(dumped)
    _reset_db_connection(db)


def test_context_pack_readiness_blocks_until_thresholds_are_met(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.shadow_audit_store import evaluate_context_pack_readiness
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    blocked = evaluate_context_pack_readiness(novel_id, min_audits=1, min_chapters=1)
    assert blocked.content_included is False
    assert blocked.ready is False
    assert any(item["code"] == "audit_count.low" for item in blocked.blockers)

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=1, evidence_limit=2))
    ready = evaluate_context_pack_readiness(
        novel_id,
        min_audits=1,
        min_chapters=1,
        min_avg_coverage=0,
        min_min_coverage=0,
        max_total_warnings=10,
    )
    dumped = ready.model_dump()
    assert ready.ready is True
    assert ready.decision == "ready_for_shadow_prompt_experiment"
    assert ready.thresholds["min_audits"] == 1
    assert "narrative_to_legacy_token_ratio" in ready.summary
    assert "evidence_text" not in str(dumped)
    assert content not in str(dumped)
    _reset_db_connection(db)


def test_prompt_assembly_preview_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.prompt_preview import build_prompt_assembly_preview
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    blocked = build_prompt_assembly_preview(novel_id, chapter_number=2)
    assert blocked.summary["status"] == "blocked"
    assert blocked.sections == []
    assert blocked.llm_calls is False

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=1, evidence_limit=2))
    preview = build_prompt_assembly_preview(
        novel_id,
        chapter_number=2,
        evidence_limit=2,
        min_audits=1,
        min_chapters=1,
        min_avg_coverage=0,
        min_min_coverage=0,
        max_total_warnings=10,
    )

    dumped = preview.model_dump()
    assert preview.content_included is False
    assert preview.llm_calls is False
    assert preview.default_generation_prompt_changed is False
    assert preview.enabled_for_generation is False
    assert preview.summary["status"] == "preview_only"
    assert preview.summary["section_count"] >= 1
    assert preview.summary["estimated_total_tokens"] > 0
    assert all(section["content_included"] is False for section in preview.sections)
    assert "evidence_text" not in str(dumped)
    assert content not in str(dumped)
    _reset_db_connection(db)


def test_go_no_go_snapshot_persists_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.go_no_go import (
        build_go_no_go_snapshot,
        list_go_no_go_snapshots,
    )
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    blocked = build_go_no_go_snapshot(
        novel_id,
        min_audits=1,
        min_chapters=1,
    )
    assert blocked.content_included is False
    assert blocked.ready is False
    assert blocked.decision == "no_go"
    assert any(item["code"] == "audit_count" for item in blocked.checklist)

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=1, evidence_limit=2))
    saved = build_go_no_go_snapshot(
        novel_id,
        persist=True,
        min_audits=1,
        min_chapters=1,
        min_avg_coverage=0,
        min_min_coverage=0,
        max_total_warnings=10,
    )
    snapshots = list_go_no_go_snapshots(novel_id, limit=5)
    dumped = saved.model_dump()
    assert saved.ready is True
    assert saved.decision == "go_for_shadow_prompt_review"
    assert snapshots[0].id == saved.id
    assert snapshots[0].content_included is False
    assert snapshots[0].llm_calls is False
    assert "evidence_text" not in str(dumped)
    assert content not in str(dumped)
    _reset_db_connection(db)


def test_go_no_go_snapshot_export_is_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.go_no_go import (
        build_go_no_go_snapshot,
        export_go_no_go_snapshot,
        get_latest_go_no_go_snapshot,
    )
    from web.api.services.narrative.shadow_drill import run_context_shadow_drill

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=1, evidence_limit=2))
    saved = build_go_no_go_snapshot(
        novel_id,
        persist=True,
        min_audits=1,
        min_chapters=1,
        min_avg_coverage=0,
        min_min_coverage=0,
        max_total_warnings=10,
    )
    latest = get_latest_go_no_go_snapshot(novel_id)
    assert latest is not None
    assert latest.id == saved.id

    json_export = export_go_no_go_snapshot(latest, format="json")
    md_export = export_go_no_go_snapshot(latest, format="md")
    assert json_export["content_type"].startswith("application/json")
    assert md_export["content_type"].startswith("text/markdown")
    assert saved.id in md_export["content"]
    combined = json_export["content"] + md_export["content"]
    assert "evidence_text" not in combined
    assert "provider payload" in md_export["content"]
    assert content not in combined
    _reset_db_connection(db)


def test_shadow_prompt_audit_persists_and_exports_metadata_only(tmp_path, monkeypatch):
    db = _setup_tmp_db(tmp_path, monkeypatch)
    novel_id = _insert_novel(db)
    _insert_character(db, novel_id, "Hero")

    content = "Hero \u5f97\u5230 \u7389\u724c.\n\nThe \u7389\u724c \u4f3c\u4e4e \u6697\u85cf clue."
    index_saved_chapter(novel_id, 1, content)

    from web.api.services.narrative.shadow_drill import run_context_shadow_drill
    from web.api.services.narrative.shadow_prompt_audit import (
        build_shadow_prompt_audit,
        build_shadow_prompt_audit_trend,
        export_shadow_prompt_audit,
        get_latest_shadow_prompt_audit,
    )

    asyncio.run(run_context_shadow_drill(novel_id, start_chapter=1, end_chapter=1, evidence_limit=2))
    audit = asyncio.run(
        build_shadow_prompt_audit(
            novel_id,
            chapter_number=2,
            evidence_limit=2,
            min_audits=1,
            min_chapters=1,
            min_avg_coverage=0,
            min_min_coverage=0,
            max_total_warnings=10,
            persist=True,
        )
    )
    latest = get_latest_shadow_prompt_audit(novel_id)
    trend = build_shadow_prompt_audit_trend(novel_id, limit=5)
    json_export = export_shadow_prompt_audit(audit, format="json")
    md_export = export_shadow_prompt_audit(audit, format="md")
    combined = str(audit.model_dump()) + json_export["content"] + md_export["content"]

    assert latest is not None
    assert latest.id == audit.id
    assert audit.content_included is False
    assert audit.llm_calls is False
    assert audit.default_generation_prompt_changed is False
    assert audit.enabled_for_generation is False
    assert audit.summary["prompt_estimated_total_tokens"] > 0
    assert audit.summary["section_count"] >= 1
    assert trend.audit_count >= 1
    assert trend.content_included is False
    assert json_export["content_type"].startswith("application/json")
    assert md_export["content_type"].startswith("text/markdown")
    assert "Narrative OS Shadow Prompt Audit" in md_export["content"]
    assert "evidence_text" not in combined
    assert "prompt text" in md_export["content"]
    assert content not in combined
    _reset_db_connection(db)
