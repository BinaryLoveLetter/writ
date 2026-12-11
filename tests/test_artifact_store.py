import pytest

from web.api.services.artifact_store import (
    build_evidence_chain,
    content_sha256,
    create_artifact,
    get_artifact,
    link_artifacts,
)


@pytest.mark.usefixtures("isolated_database")
def test_artifact_chain_links_plan_candidate_review_and_manuscript():
    from web.database import execute_query

    execute_query(
        "INSERT INTO novels (id, title, genre) VALUES (?, ?, ?)",
        ("novel-artifact", "证据链小说", "悬疑"),
    )
    execute_query(
        "INSERT INTO chapters (id, novel_id, chapter_number, title, content) VALUES (?, ?, ?, ?, ?)",
        ("chapter-artifact", "novel-artifact", 1, "第一章", "旧稿"),
    )

    plan = create_artifact(
        novel_id="novel-artifact",
        chapter_number=1,
        artifact_type="plan",
        content="计划：主角进入石门",
        source_refs={"outline_id": "outline-1"},
    )
    candidate = create_artifact(
        novel_id="novel-artifact",
        chapter_id="chapter-artifact",
        chapter_number=1,
        artifact_type="candidate",
        content="主角推开石门。",
        parent_artifact_id=plan["id"],
        parent_relation="generated_from",
    )
    reviewed = create_artifact(
        novel_id="novel-artifact",
        chapter_id="chapter-artifact",
        chapter_number=1,
        artifact_type="reviewed_candidate",
        content="主角推开石门。",
        parent_artifact_id=candidate["id"],
        parent_relation="reviewed_by",
        status="approved",
    )
    manuscript = create_artifact(
        novel_id="novel-artifact",
        chapter_id="chapter-artifact",
        chapter_number=1,
        artifact_type="manuscript",
        content="主角推开石门。",
        parent_artifact_id=reviewed["id"],
        parent_relation="saved_as",
        status="applied",
    )

    assert get_artifact(candidate["id"])["content_sha256"] == content_sha256("主角推开石门。")
    chain = build_evidence_chain("novel-artifact", 1)
    assert chain["status"] == "linked"
    assert chain["has_manuscript"] is True
    assert chain["has_reviewed_candidate"] is True
    assert {item["relation_type"] for item in chain["relations"]} >= {
        "generated_from",
        "reviewed_by",
        "saved_as",
    }
    assert manuscript["parent_artifact_id"] == reviewed["id"]


@pytest.mark.usefixtures("isolated_database")
def test_artifact_relations_are_parameterized_and_idempotent():
    from web.database import execute_query

    execute_query(
        "INSERT INTO novels (id, title, genre) VALUES (?, ?, ?)",
        ("novel-artifact", "证据链小说", "悬疑"),
    )
    first = create_artifact(
        novel_id="novel-artifact",
        chapter_number=2,
        artifact_type="plan",
        content="计划 A",
    )
    second = create_artifact(
        novel_id="novel-artifact",
        chapter_number=2,
        artifact_type="candidate",
        content="正文 B",
        parent_artifact_id=first["id"],
    )
    link_artifacts(first["id"], second["id"], "generated_from")

    chain = build_evidence_chain("novel-artifact", 2)
    assert len([item for item in chain["relations"] if item["relation_type"] == "generated_from"]) == 1

@pytest.mark.asyncio
@pytest.mark.usefixtures("isolated_database")
async def test_save_chapter_content_creates_manuscript_artifact():
    from web.database import execute_query
    from web.api.services.chapter_write_service import save_chapter_content_async

    execute_query(
        "INSERT INTO novels (id, title, genre) VALUES (?, ?, ?)",
        ("novel-artifact-save", "保存证据小说", "都市"),
    )
    result = await save_chapter_content_async(
        novel_id="novel-artifact-save",
        chapter_number=1,
        title="第一章",
        content="这是正式正文。",
        allow_contract_override=True,
        index_narrative=False,
    )

    assert result["created"] is True
    assert result["manuscript_artifact"]["artifact_type"] == "manuscript"
    assert result["manuscript_artifact"]["content_sha256"] == content_sha256("这是正式正文。")
    chain = build_evidence_chain("novel-artifact-save", 1)
    assert chain["has_manuscript"] is True