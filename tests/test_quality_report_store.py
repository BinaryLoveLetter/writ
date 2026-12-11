import pytest
from web.api.services.quality_report_store import build_quality_dimensions, save_quality_report

class Q:
    ai_score=80; coherence_score=90; consistency_score=60; overall_score=72
    detailed_issues=[{"category":"timeline","severity":"warning","description":"时间线跳变"}]
    readability={"readability_score":75}

def test_build_quality_dimensions_reports_eight_dimensions():
    dims=build_quality_dimensions(Q(), {"publish_compliance":{"status":"REVIEW"}})
    assert [d["dimension_key"] for d in dims] == ["logic","character","continuity","timeline","pacing","opening_ending","style","publish_compliance"]
    assert next(d for d in dims if d["dimension_key"]=="timeline")["status"]=="warning"

@pytest.mark.usefixtures("isolated_database")
def test_save_quality_report_returns_summary_without_content():
    result=save_quality_report(novel_id="novel-q", chapter_id=None, chapter_number=1, artifact_id=None, quality=Q(), chapter_data={})
    assert result["overall_score"] == 72
    assert len(result["dimensions"]) == 8