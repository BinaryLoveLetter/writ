from web.api.services.qidian_publish_audit import (
    audit_qidian_publish_risk,
    summarize_qidian_publish_risk,
)


def test_first_chapter_too_short_is_blocking_risk():
    issues = audit_qidian_publish_risk(
        "林轩推开石门。",
        {"chapter_number": 1},
        chapter_number=1,
        title="第一章 石门",
    )

    first_chapter = [i for i in issues if i["type"] == "qidian_first_chapter_too_short"]
    assert first_chapter
    assert first_chapter[0]["severity"] == "critical"


def test_sensitive_real_world_topic_requires_review_not_blocking():
    content = "这个架空故事里出现了真实官员和真实事件的影子。" * 20
    issues = audit_qidian_publish_risk(content, {"chapter_number": 2}, chapter_number=2)

    political = [i for i in issues if i["type"] == "qidian_real_political_sensitive"]
    assert political
    assert political[0]["severity"] == "warning"


def test_summary_status_uses_highest_severity():
    issues = [
        {"type": "qidian_real_political_sensitive", "severity": "warning"},
        {"type": "qidian_pornographic_content", "severity": "critical"},
    ]

    summary = summarize_qidian_publish_risk(issues)

    assert summary["platform"] == "qidian"
    assert summary["status"] == "BLOCKED"
    assert summary["critical_count"] == 1
    assert summary["warning_count"] == 1
