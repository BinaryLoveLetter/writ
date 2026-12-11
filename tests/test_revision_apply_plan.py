import pytest
from web.api.services.revision_diff import build_apply_plan, preview_revisions

def test_build_apply_plan_requires_confirmation():
    preview=preview_revisions([{"chapter_number":1,"before_content":"旧","after_content":"新"}])
    with pytest.raises(ValueError):
        build_apply_plan(preview)
    plan=build_apply_plan(preview,confirm_apply=True)
    assert plan["status"] == "approved"
    assert plan["chapter_numbers"] == [1]