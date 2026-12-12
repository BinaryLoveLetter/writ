import pytest

from web.api.routes import examples


def test_example_preview_and_import_use_complete_data(isolated_database, monkeypatch):
    generated = [
        {
            "id": "example-1",
            "title": "示例一",
            "author": "AI助手",
            "genre": "都市",
            "description": "示例简介",
            "created_at": "2026-12-12T00:00:00",
            "characters": [
                {
                    "name": "主角",
                    "role": "主角",
                    "description": "人物简介",
                    "personality": "沉稳",
                    "abilities": "观察",
                }
            ],
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一章",
                    "outline": "开局",
                    "word_count_target": 3000,
                }
            ],
        }
    ]
    monkeypatch.setattr(examples, "generate_example_novels", lambda: generated)

    preview = examples.preview_examples()
    assert preview["data"][0]["character_count"] == 1
    assert preview["data"][0]["chapter_count"] == 1

    result = examples.import_example_novels()
    assert result["data"]["count"] == 1
    assert isolated_database.fetch_one(
        "SELECT COUNT(*) AS count FROM characters WHERE novel_id = ?",
        ("example-1",),
    )["count"] == 1
    assert isolated_database.fetch_one(
        "SELECT COUNT(*) AS count FROM chapter_outlines WHERE novel_id = ?",
        ("example-1",),
    )["count"] == 1
