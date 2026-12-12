import asyncio
import json

from llm_client import LLMRouter
from web.api.routes import generator


class FakeClient:
    async def async_generate_text(self, **kwargs):
        return json.dumps(
            [
                {
                    "variant_name": "逆袭流",
                    "core_concept": "低谷主角逆袭",
                    "main_conflict": "主角对抗压制势力",
                    "tone": "热血爽文",
                    "protagonist_type": "废柴逆袭",
                    "story_arc": "受辱、觉醒、反击、登顶",
                    "hook": "主角在绝境中获得转机",
                    "unique_element": "双重身份反转",
                },
                {
                    "variant_name": "重生复仇",
                    "core_concept": "重生后追查真相",
                    "main_conflict": "主角揭开旧案",
                    "tone": "悬疑复仇",
                    "protagonist_type": "重生者",
                    "story_arc": "重生、布局、反击、真相",
                    "hook": "主角回到错误发生之前",
                    "unique_element": "时间闭环",
                },
                {
                    "variant_name": "群像成长",
                    "core_concept": "伙伴共同成长",
                    "main_conflict": "团队对抗危机",
                    "tone": "群像冒险",
                    "protagonist_type": "成长型领袖",
                    "story_arc": "相遇、分歧、磨合、并肩",
                    "hook": "陌生同伴同时收到神秘邀请",
                    "unique_element": "多主角视角",
                },
            ],
            ensure_ascii=False,
        )


def test_generate_story_variants_uses_existing_genre_rules(monkeypatch):
    captured = {}

    class FakeRouter(LLMRouter):
        def get_client(self, task_type):
            captured["task_type"] = task_type
            return FakeClient()

    monkeypatch.setattr("llm_client.get_router", lambda: FakeRouter())

    result = asyncio.run(
        generator.generate_story_variants(
            generator.VariantRequest(
                title="测试小说",
                genre="无限流",
                description="多层规则空间",
            )
        )
    )

    assert result["success"] is True
    assert len(result["data"]["variants"]) == 3
    assert result["data"]["variants"][0]["variant_id"] == 1
    assert captured["task_type"] == "generation"
