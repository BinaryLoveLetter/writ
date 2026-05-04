import logging
import json

logger = logging.getLogger(__name__)

OBSERVER_SYSTEM_PROMPT = """你是一个细心的小说观察者（Observer Agent）。
你的任务是从已生成的章节内容中提取事实信息，更新世界状态。

你需要提取：
1. 新出现的角色信息（名字、身份、能力变化）
2. 地点变化（角色移动、新地点）
3. 物品变化（获得/失去/使用）
4. 关系变化（结盟/敌对/亲密）
5. 实力变化（突破/受伤/恢复）
6. 时间线事件（发生了什么、顺序如何）
7. 伏笔状态（埋下/推进/回收）

输出JSON格式：
{
    "new_characters": [{"name": "", "identity": "", "first_appearance": 章节号}],
    "location_changes": [{"character": "", "from": "", "to": ""}],
    "item_changes": [{"item": "", "action": "获得/失去/使用", "by": "角色"}],
    "relationship_changes": [{"between": ["角色A", "角色B"], "type": "结盟/敌对/亲密", "reason": ""}],
    "power_changes": [{"character": "", "change": "", "reason": ""}],
    "timeline_events": [{"event": "", "order": 顺序}],
    "foreshadowing": [{"description": "", "action": "埋下/推进/回收"}]
}"""


class ObserverAgent:

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = OBSERVER_SYSTEM_PROMPT
        self.temperature = 0.2

    async def observe(self, content: str, chapter_number: int, context: dict) -> dict:
        if not self.llm:
            return self._fallback_observe(content, chapter_number)

        truth_files = context.get('truth_files', {})
        character_matrix = truth_files.get('character_matrix', {})
        known_chars = []
        if isinstance(character_matrix, dict):
            for char_name in list(character_matrix.get('characters', {}).keys())[:10]:
                known_chars.append(char_name)

        prompt = f"""请从以下第{chapter_number}章内容中提取事实信息。

## 已知角色
{', '.join(known_chars) if known_chars else '未知'}

## 章节内容
{content[:3000]}

请提取事实信息："""

        try:
            import asyncio
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=600,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict):
                return result
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    pass
        except Exception as e:
            logger.warning(f"ObserverAgent LLM调用失败: {e}")

        return self._fallback_observe(content, chapter_number)

    def _fallback_observe(self, content: str, chapter_number: int) -> dict:
        import re
        new_chars = []
        char_pattern = re.findall(r'([^\s，。！？]{2,4})(?:说道|道|冷声道|笑道|怒道)', content)
        for name in set(char_pattern[:5]):
            new_chars.append({"name": name, "identity": "待确认", "first_appearance": chapter_number})

        return {
            "new_characters": new_chars,
            "location_changes": [],
            "item_changes": [],
            "relationship_changes": [],
            "power_changes": [],
            "timeline_events": [],
            "foreshadowing": []
        }
