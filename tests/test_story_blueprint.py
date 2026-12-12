import asyncio

import pytest

from web.api.services import story_blueprint


class FakeClient:
    def __init__(self, response):
        self.response = response

    async def async_generate_text(self, **kwargs):
        return self.response


class FakeRouter:
    def __init__(self, response):
        self.response = response

    def get_client(self, task_type):
        assert task_type == "generation"
        return FakeClient(self.response)


BLUEPRINT_JSON = """
{
  "worldview": {
    "summary": "围绕失踪案展开的悬疑世界",
    "core_rules": ["线索必须可验证"],
    "power_system": "无超自然力量",
    "factions": ["主角阵营", "隐瞒真相的势力"],
    "constraints": ["不能凭空获得决定性证据"],
    "proposed_additions": ["引入旧档案作为长期线索"]
  },
  "characters": [
    {"name": "林远", "role": "protagonist", "personality": "沉稳", "surface_goal": "查清真相"},
    {"name": "沈青", "role": "supporting", "personality": "机敏", "background": "盟友"},
    {"name": "赵策", "role": "antagonist", "personality": "冷酷", "deep_obsession": "控制秘密"}
  ],
  "volumes": [
    {"volume_number": 1, "title": "迷局", "outline": "主角进入迷局", "summary": "开局", "start_chapter": 1, "end_chapter": 10}
  ],
  "story_arcs": [
    {"arc_name": "真相主线", "arc_type": "main", "description": "追查真相", "start_volume": 1, "end_volume": 1, "key_events": ["发现证据"]}
  ],
  "chapter_outlines": [
    {"chapter_number": 1, "title": "旧信", "outline": "目标：找到旧信；障碍：门被锁；新信息：信中提到失踪者；状态变化：主角决定追查；代价：暴露行踪；章尾钩子：门外有人。"},
    {"chapter_number": 2, "title": "夜访", "outline": "目标：夜访档案房；障碍：巡逻；新信息：发现名册；状态变化：获得线索；代价：被发现；章尾钩子：名册缺一页。"}
  ]
}
"""


def test_story_blueprint_requires_confirmation():
    with pytest.raises(ValueError, match="显式确认"):
        asyncio.run(
            story_blueprint.generate_story_blueprint_preview(
                novel_id="missing",
                confirm_llm=False,
            )
        )


def test_story_blueprint_fills_missing_story_data(isolated_database, monkeypatch):
    db = isolated_database
    db.execute_query(
        "INSERT INTO novels (id, title, author, genre, description, target_chapters) VALUES (?, ?, ?, ?, ?, ?)",
        ("blueprint-novel", "蓝图小说", "作者", "悬疑", "追查失踪者", 2),
    )
    monkeypatch.setattr(
        "llm_client.get_router",
        lambda: FakeRouter(BLUEPRINT_JSON),
    )

    preview = asyncio.run(
        story_blueprint.generate_story_blueprint_preview(
            novel_id="blueprint-novel",
            confirm_llm=True,
            max_chapter_outlines=2,
        )
    )
    result = asyncio.run(
        story_blueprint.apply_story_blueprint(
            novel_id="blueprint-novel",
            blueprint=preview["blueprint"],
            confirm_apply=True,
        )
    )

    assert preview["preview_only"] is True
    assert "worldview" in preview["blueprint"]
    assert result["summary"] == {
        "characters_created": 3,
        "volumes_created": 1,
        "story_arcs_created": 1,
        "chapter_outlines_created": 2,
    }
    assert db.fetch_one(
        "SELECT COUNT(*) AS count FROM characters WHERE novel_id = ?",
        ("blueprint-novel",),
    )["count"] == 3
    assert db.fetch_one(
        "SELECT COUNT(*) AS count FROM chapter_outlines WHERE novel_id = ?",
        ("blueprint-novel",),
    )["count"] == 2

    repeated = asyncio.run(
        story_blueprint.apply_story_blueprint(
            novel_id="blueprint-novel",
            blueprint=preview["blueprint"],
            confirm_apply=True,
        )
    )
    assert repeated["summary"] == {
        "characters_created": 0,
        "volumes_created": 0,
        "story_arcs_created": 0,
        "chapter_outlines_created": 0,
    }
