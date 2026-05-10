from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_quality_thresholds import (
    DEFAULT_QUALITY_THRESHOLDS,
    resolve_quality_thresholds,
    thresholds_from_novel,
)


def test_thresholds_from_novel_uses_known_preset():
    assert thresholds_from_novel({"quality_threshold": "严格模式"}) == (75, 75)


def test_thresholds_from_novel_keeps_fallback_for_missing_or_unknown_preset():
    assert thresholds_from_novel(None, fallback=(61, 82)) == (61, 82)
    assert thresholds_from_novel({}, fallback=(61, 82)) == (61, 82)
    assert thresholds_from_novel({"quality_threshold": "未知模式"}, fallback=(61, 82)) == (61, 82)


def test_resolve_quality_thresholds_fetches_by_novel_id():
    calls = []

    def fake_fetch_one(query, params):
        calls.append((query, params))
        return {"quality_threshold": "标准模式"}

    assert resolve_quality_thresholds("novel-1", fetch_one_fn=fake_fetch_one) == (60, 60)
    assert calls == [("SELECT quality_threshold FROM novels WHERE id = ?", ("novel-1",))]


def test_resolve_quality_thresholds_returns_fallback_on_fetch_error():
    def fake_fetch_one(_query, _params):
        raise RuntimeError("db unavailable")

    assert resolve_quality_thresholds("novel-1", fetch_one_fn=fake_fetch_one, fallback=(70, 71)) == (70, 71)


def test_resolve_quality_thresholds_default_fallback():
    def fake_fetch_one(_query, _params):
        return {"quality_threshold": ""}

    assert resolve_quality_thresholds("novel-1", fetch_one_fn=fake_fetch_one) == DEFAULT_QUALITY_THRESHOLDS


def test_legacy_engine_load_quality_threshold_delegates(monkeypatch):
    class FakeConfig:
        novel_id = "novel-legacy"

    def fake_resolve(novel_id, *, fallback):
        assert novel_id == "novel-legacy"
        assert fallback == (63, 64)
        return (75, 76)

    monkeypatch.setattr("web.api.services.chapter_engine.resolve_quality_thresholds", fake_resolve)

    engine = ChapterGenerationEngine.__new__(ChapterGenerationEngine)
    engine.config = FakeConfig()
    engine._quality_threshold = 63
    engine._quality_self_check_threshold = 64

    engine._load_quality_threshold()

    assert engine._quality_threshold == 75
    assert engine._quality_self_check_threshold == 76
