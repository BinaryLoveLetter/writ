import asyncio

import pytest

from web.api.services.artifact_store import create_artifact
from web.api.services.quality_recheck import run_quality_recheck


def _setup(db):
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre, writing_style) VALUES (?, ?, ?, ?, ?)",
        ("quality-recheck-novel", "质量复检", "测试作者", "都市", "克制"),
    )
    db.execute_query(
        "INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count) VALUES (?, ?, ?, ?, ?, ?)",
        ("quality-recheck-chapter", "quality-recheck-novel", 1, "第一章", "正文内容", 4),
    )
    return create_artifact(
        novel_id="quality-recheck-novel",
        chapter_id="quality-recheck-chapter",
        chapter_number=1,
        artifact_type="candidate",
        content="候选正文内容",
    )


def test_quality_recheck_requires_explicit_llm_confirmation(isolated_database):
    _setup(isolated_database)
    with pytest.raises(ValueError, match="显式确认"):
        asyncio.run(
            run_quality_recheck(
                novel_id="quality-recheck-novel",
                chapter_number=1,
            )
        )


def test_quality_recheck_binds_report_and_returns_metadata_only(isolated_database, monkeypatch):
    db = isolated_database
    artifact = _setup(db)
    from web.api.services import quality_recheck

    async def fake_self_check(_request):
        return {
            "success": True,
            "data": {
                "check_result": "目标明确 PASS\n连续性 FAIL：时间线跳变\n综合判定 PARTIAL",
                "overall_rating": "PARTIAL",
                "overall_score": 61,
                "fail_count": 1,
                "partial_count": 1,
                "pass_count": 1,
                "saved": True,
            },
        }

    monkeypatch.setattr(quality_recheck.ai_generation, "self_check_chapter", fake_self_check)
    result = asyncio.run(
        run_quality_recheck(
            novel_id="quality-recheck-novel",
            chapter_number=1,
            artifact_id=artifact["id"],
            confirm_llm=True,
        )
    )

    assert result["llm_called"] is True
    assert result["content_included"] is False
    assert result["raw_result_included"] is False
    assert result["artifact_id"] == artifact["id"]
    assert result["self_check"]["overall_rating"] == "PARTIAL"
    assert result["revision_target"]["dimension_keys"]
    report = db.fetch_one(
        "SELECT * FROM chapter_quality_reports WHERE artifact_id = ?",
        (artifact["id"],),
    )
    assert report is not None
    assert db.fetch_one(
        "SELECT COUNT(*) AS count FROM chapter_quality_dimensions WHERE report_id = ?",
        (report["id"],),
    )["count"] == 8
