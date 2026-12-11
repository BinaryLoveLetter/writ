import pytest

from web.api.services.creation_workflow import (
    build_creation_workflow,
    update_workflow_step,
)


@pytest.mark.usefixtures("isolated_database")
def test_build_creation_workflow_derives_first_steps():
    from web.database import execute_query

    execute_query(
        "INSERT INTO novels (id, title, genre, description) VALUES (?, ?, ?, ?)",
        ("novel-workflow", "测试小说", "玄幻", "一个测试世界"),
    )

    workflow = build_creation_workflow("novel-workflow")

    assert workflow["primary_action"]["step"] == "characters"
    assert workflow["steps"][0]["key"] == "novel_setup"
    assert workflow["steps"][0]["status"] == "complete"
    assert workflow["steps"][1]["status"] == "pending"
    assert workflow["summary"]["total"] == 10


@pytest.mark.usefixtures("isolated_database")
def test_update_workflow_step_persists_skip_override():
    from web.database import execute_query

    execute_query(
        "INSERT INTO novels (id, title, genre) VALUES (?, ?, ?)",
        ("novel-workflow", "测试小说", "玄幻"),
    )

    workflow = update_workflow_step("novel-workflow", "world_rules", "skipped")

    world_step = next(step for step in workflow["steps"] if step["key"] == "world_rules")
    assert world_step["status"] == "skipped"
    assert world_step["derived_status"] == "pending"
    assert workflow["summary"]["skipped"] == 1