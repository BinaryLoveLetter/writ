import json


def test_long_chain_regression_suite_catches_after_40_failures_without_content():
    from web.api.services.long_chain_regression import run_long_chain_regression_suite

    result = run_long_chain_regression_suite()
    payload = json.dumps(result, ensure_ascii=False)
    by_case = {case["case_id"]: case for case in result["cases"]}

    assert result["passed"] is True
    assert result["llm_calls"] is False
    assert result["content_included"] is False
    assert result["summary"]["failed_expectation_count"] == 0

    assert by_case["healthy_control_30"]["audit_passed"] is True
    assert by_case["healthy_control_30"]["expectation_met"] is True

    title_loop = by_case["title_loop_after_40_100"]
    assert title_loop["audit_passed"] is False
    assert title_loop["expectation_met"] is True
    assert "manuscript.repeated_title_core" in title_loop["observed_codes"]
    assert min(title_loop["issue_chapters"]) >= 41

    body_loop = by_case["body_loop_after_40_100"]
    assert body_loop["audit_passed"] is False
    assert body_loop["expectation_met"] is True
    assert {
        "manuscript.duplicate_content",
        "manuscript.repeated_paragraph",
    } & set(body_loop["observed_codes"])

    low_progress = by_case["low_progress_after_40_100"]
    assert low_progress["audit_passed"] is False
    assert low_progress["expectation_met"] is True
    assert "manuscript.low_progress_signal" in low_progress["observed_codes"]

    assert "林测试走进山门" not in payload
    assert "重复正文样本" not in payload


def test_long_chain_regression_sample_builder_is_deterministic_and_metadata_safe():
    from web.api.services.long_chain_regression import (
        build_long_chain_regression_sample,
        run_long_chain_regression_case,
    )

    left = build_long_chain_regression_sample("title_loop_after_40", chapter_count=45)
    right = build_long_chain_regression_sample("title_loop_after_40", chapter_count=45)

    assert left == right
    assert len(left) == 45
    assert left[40]["chapter_number"] == 41
    assert left[40]["title"].endswith("旧案回声")

    case = run_long_chain_regression_case("title_loop_after_40", chapter_count=45)
    payload = json.dumps(case, ensure_ascii=False)

    assert case["content_included"] is False
    assert case["sample"]["chapter_count"] == 45
    assert "林测试走进山门" not in payload
    assert "第41章 旧案回声" not in payload
