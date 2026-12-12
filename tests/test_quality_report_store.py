import pytest
from web.api.services.quality_report_store import (
    build_quality_dimensions,
    get_latest_quality_report,
    save_quality_report,
)

class Q:
    ai_score=80; coherence_score=90; consistency_score=60; overall_score=72
    detailed_issues=[{"category":"timeline","severity":"warning","description":"时间线跳变"}]
    readability={"readability_score":75}

def test_build_quality_dimensions_reports_eight_dimensions():
    dims=build_quality_dimensions(Q(), {"publish_compliance":{"status":"REVIEW"}})
    assert [d["dimension_key"] for d in dims] == ["logic","character","continuity","timeline","pacing","opening_ending","style","publish_compliance"]
    assert next(d for d in dims if d["dimension_key"]=="timeline")["status"]=="warning"

@pytest.mark.usefixtures("isolated_database")
def test_save_quality_report_returns_summary_without_content(isolated_database):
    isolated_database.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("novel-q", "质量报告测试", "测试作者", "都市"),
    )
    result=save_quality_report(novel_id="novel-q", chapter_id=None, chapter_number=1, artifact_id=None, quality=Q(), chapter_data={})
    assert result["overall_score"] == 72
    assert len(result["dimensions"]) == 8

@pytest.mark.usefixtures("isolated_database")
def test_quality_report_is_bound_to_candidate_artifact(isolated_database):
    from web.api.services.artifact_store import create_artifact

    isolated_database.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("novel-artifact-q", "质量证据测试", "测试作者", "都市"),
    )
    isolated_database.execute_query(
        "INSERT INTO chapters (id, novel_id, chapter_number, title, content) VALUES (?, ?, ?, ?, ?)",
        ("chapter-artifact-q", "novel-artifact-q", 1, "第一章", "正文"),
    )
    artifact = create_artifact(
        novel_id="novel-artifact-q",
        chapter_id="chapter-artifact-q",
        chapter_number=1,
        artifact_type="candidate",
        content="候选正文",
    )

    result = save_quality_report(
        novel_id="novel-artifact-q",
        chapter_id="chapter-artifact-q",
        chapter_number=1,
        artifact_id=artifact["id"],
        quality=Q(),
        chapter_data={"publish_compliance": {"status": "PASS"}},
    )
    report = get_latest_quality_report("novel-artifact-q", 1)

    assert result["report_id"].startswith("quality_")
    assert result["artifact_id"] == artifact["id"]
    assert report["artifact_id"] == artifact["id"]
    assert len(report["dimensions"]) == 8
    assert isolated_database.fetch_one(
        "SELECT COUNT(*) AS count FROM chapter_quality_dimensions WHERE report_id = ?",
        (result["report_id"],),
    )["count"] == 8
    assert isolated_database.fetch_one(
        "SELECT source_refs_json FROM chapter_artifacts WHERE id = ?",
        (artifact["id"],),
    )["source_refs_json"].find("quality_report") >= 0


def test_unavailable_quality_dimensions_are_unknown():
    dimensions = build_quality_dimensions({}, {})
    assert {item["status"] for item in dimensions} == {"unknown"}
    assert all(item["score"] is None for item in dimensions)


@pytest.mark.usefixtures("isolated_database")
def test_missing_artifact_keeps_quality_report_non_blocking(isolated_database):
    isolated_database.execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        ("novel-missing-artifact-q", "缺失证据测试", "测试作者", "都市"),
    )

    result = save_quality_report(
        novel_id="novel-missing-artifact-q",
        chapter_id=None,
        chapter_number=1,
        artifact_id="missing-artifact",
        quality=Q(),
        chapter_data={},
    )

    assert result["persisted"] is True
    assert result["artifact_id"] is None
    assert result["artifact_binding_status"] == "missing_artifact"
