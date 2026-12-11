from web.api.services.revision_diff import build_revision_diff

def test_build_revision_diff_reports_changes():
    result=build_revision_diff(before="第一段\n旧内容",after="第一段\n新内容\n新增内容",quality_before=60,quality_after=80,dimensions=["character"])
    assert result["added_words"] >= 2
    assert result["removed_words"] >= 1
    assert result["quality_after"] == 80
    assert result["dimensions"] == ["character"]
    assert any(line.startswith("+") for line in result["diff_lines"])