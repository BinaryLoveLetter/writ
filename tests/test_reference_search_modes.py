"""参考模式必须约束检索本身，而不只是隐藏界面。"""

from unittest.mock import AsyncMock, Mock

import pytest

from web.api.services import reference_search


@pytest.fixture
def reference_dependencies(monkeypatch):
    dependencies = {
        "database": AsyncMock(return_value=[]),
        "semantic": Mock(return_value=[]),
        "fallback": Mock(return_value=[]),
        "analysis": AsyncMock(side_effect=lambda refs: refs),
    }
    monkeypatch.setattr(reference_search, "async_fetch_all", dependencies["database"])
    monkeypatch.setattr(reference_search, "_semantic_search_candidates", dependencies["semantic"])
    monkeypatch.setattr(reference_search, "smart_search_references", dependencies["fallback"])
    monkeypatch.setattr(reference_search, "_ensure_analyzed", dependencies["analysis"])
    return dependencies


@pytest.mark.asyncio
async def test_off_skips_database_search_and_analysis_even_with_saved_ids(reference_dependencies):
    refs = await reference_search.search_references_for_generation(
        genre="玄幻", reference_ids=["saved"], reference_mode="off"
    )
    assert refs == []
    for dependency in reference_dependencies.values():
        dependency.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("ids", [None, [], ["", "  "]])
async def test_manual_without_selection_never_auto_picks(ids, reference_dependencies):
    refs = await reference_search.search_references_for_generation(
        genre="玄幻", reference_ids=ids, reference_mode="manual"
    )
    assert refs == []
    for dependency in reference_dependencies.values():
        dependency.assert_not_called()


@pytest.mark.asyncio
async def test_manual_deleted_selection_never_falls_back(reference_dependencies):
    refs = await reference_search.search_references_for_generation(
        reference_ids=["deleted"], reference_mode="manual"
    )
    assert refs == []
    reference_dependencies["database"].assert_awaited_once()
    reference_dependencies["semantic"].assert_not_called()
    reference_dependencies["fallback"].assert_not_called()
    reference_dependencies["analysis"].assert_not_called()


@pytest.mark.asyncio
async def test_manual_keeps_selection_order_and_limit(reference_dependencies):
    reference_dependencies["database"].return_value = [
        {"id": "second", "style_notes": "清晰"},
        {"id": "first", "style_notes": "克制"},
    ]
    refs = await reference_search.search_references_for_generation(
        reference_ids=["first", "second", "third", "fourth"],
        reference_mode="manual",
        limit=2,
    )
    assert [ref["id"] for ref in refs] == ["first", "second"]
    assert reference_dependencies["database"].call_args.args[1] == ("first", "second")
    reference_dependencies["semantic"].assert_not_called()
    reference_dependencies["fallback"].assert_not_called()


@pytest.mark.asyncio
async def test_auto_ignores_saved_manual_selection(reference_dependencies):
    reference_dependencies["semantic"].return_value = [
        {"id": "automatic", "word_count": 60000, "similarity": 0.9}
    ]
    reference_dependencies["database"].return_value = [
        {"id": "automatic", "style_notes": "叙述简洁"}
    ]
    refs = await reference_search.search_references_for_generation(
        genre="玄幻", reference_ids=["saved-manual"], reference_mode="auto"
    )
    assert [ref["id"] for ref in refs] == ["automatic"]
    reference_dependencies["semantic"].assert_called_once_with("玄幻", n=50)
    assert reference_dependencies["database"].call_args.args[1] == ("automatic",)


@pytest.mark.asyncio
async def test_auto_retains_analyzed_fallback_when_semantic_search_is_unavailable(reference_dependencies):
    reference_dependencies["fallback"].return_value = [{"id": "fallback", "style_notes": "质朴"}]
    refs = await reference_search.search_references_for_generation(reference_mode="auto")
    assert [ref["id"] for ref in refs] == ["fallback"]
    reference_dependencies["fallback"].assert_called_once_with(limit=3, only_analyzed=True)


@pytest.mark.asyncio
async def test_legacy_explicit_ids_still_select_the_requested_work(reference_dependencies):
    reference_dependencies["database"].return_value = [{"id": "legacy", "style_notes": "质朴"}]
    refs = await reference_search.search_references_for_generation(reference_ids=["legacy"])
    assert [ref["id"] for ref in refs] == ["legacy"]
    reference_dependencies["semantic"].assert_not_called()


@pytest.mark.asyncio
async def test_zero_limit_performs_no_reference_work(reference_dependencies):
    assert await reference_search.search_references_for_generation(reference_mode="auto", limit=0) == []
    for dependency in reference_dependencies.values():
        dependency.assert_not_called()
