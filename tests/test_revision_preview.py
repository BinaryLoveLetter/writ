from web.api.services.revision_diff import preview_revisions

def test_preview_revisions_does_not_mutate_source_items():
    item={"chapter_number":1,"title":"第一章","before_content":"旧稿","after_content":"新稿"}
    result=preview_revisions([item])
    assert result["status"] == "preview_ready"
    assert result["items"][0]["diff"]["added_words"] >= 1
    assert item["before_content"] == "旧稿"