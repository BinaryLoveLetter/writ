import logging
import json

logger = logging.getLogger(__name__)

PLANNER_SYSTEM_PROMPT = """你是一个专业的网文章节规划师（Planner Agent）。
你的任务是在章节生成之前，根据大纲、世界状态和前文上下文，生成详细的章节意图。

重要：你不仅要规划"写什么"，还要规划"每个段落要让读者感受到什么"。
真人作者写作时有明确的创作意图——不是为了遵守规则，而是为了达成效果。

输出JSON格式：
{
    "chapter_intent": "本章核心意图（一句话）",
    "reader_experience": "读完这章，读者应该有什么感受？（一句话）",
    "must_include": ["必须包含的元素1", "必须包含的元素2", ...],
    "must_exclude": ["必须避免的元素1", "必须避免的元素2", ...],
    "emotion_arc": "情绪走向（如：压抑→爆发→悬念）",
    "key_scenes": [
        {
            "scene": "场景描述",
            "purpose": "场景目的",
            "emotion": "情绪标签",
            "reader_reaction": "预期读者反应（如：心跳加速/松一口气/恍然大悟）",
            "technique": "达成这个反应的创作手法（如：用短句加速/用五感营造氛围/用不协调细节暗示）"
        }
    ],
    "hooks_to_advance": ["需要推进的伏笔1", "需要推进的伏笔2"],
    "character_focus": ["本章重点描写的角色"],
    "pacing_note": "节奏说明"
}"""


class PlannerAgent:

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = PLANNER_SYSTEM_PROMPT
        self.temperature = 0.4

    async def plan_chapter(self, chapter_number: int, context: dict) -> dict:
        outline = context.get('chapter_outline', {})
        truth_files = context.get('truth_files', {})
        genre_profile = context.get('genre_profile', {})
        rhythm_type = context.get('rhythm_type', 'transition')
        previous_summary = context.get('previous_summary', '')
        pending_hooks = truth_files.get('pending_hooks', {})

        outline_text = ''
        if isinstance(outline, dict):
            outline_text = outline.get('outline', outline.get('title', ''))
        elif isinstance(outline, str):
            outline_text = outline

        hooks_text = ''
        if isinstance(pending_hooks, dict):
            hooks_list = pending_hooks.get('hooks', [])
            if hooks_list:
                hooks_text = '\n'.join([
                    f"- {h.get('description', h)} (状态: {h.get('status', 'pending')})"
                    for h in hooks_list[:5]
                ])

        characters = context.get('characters', [])
        char_names = ', '.join([c.get('name', '') for c in characters[:5]]) if characters else '未指定'

        prompt = f"""请为第{chapter_number}章生成详细的章节意图。

## 大纲
{outline_text}

## 节奏类型
{rhythm_type}

## 前文摘要
{previous_summary[:500] if previous_summary else '无'}

## 待推进的伏笔
{hooks_text if hooks_text else '无'}

## 本章角色
{char_names}

## 题材
{genre_profile.get('name', '通用')}

请生成章节意图："""

        if not self.llm:
            return self._fallback_plan(chapter_number, outline_text, rhythm_type)

        try:
            import asyncio
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=800,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict) and 'chapter_intent' in result:
                return result
            if isinstance(result, str):
                try:
                    parsed = json.loads(result)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    pass
        except Exception as e:
            logger.warning(f"PlannerAgent LLM调用失败: {e}")

        return self._fallback_plan(chapter_number, outline_text, rhythm_type)

    def _fallback_plan(self, chapter_number: int, outline: str, rhythm_type: str) -> dict:
        rhythm_fallbacks = {
            "opening": {
                "reader_experience": "被主角的困境抓住，忍不住想知道他怎么翻盘",
                "key_scenes": [{"scene": "主角陷入困境", "purpose": "建立核心冲突", "emotion": "紧张", "reader_reaction": "心跳加速", "technique": "用短句切入制造冲击"}],
            },
            "climax": {
                "reader_experience": "从绝望到燃，翻盘后还觉得意犹未尽",
                "key_scenes": [{"scene": "绝境翻盘", "purpose": "高潮爆发", "emotion": "爆发", "reader_reaction": "从'完了'到'他可以'", "technique": "先写一次失败，再写翻盘"}],
            },
            "revelation": {
                "reader_experience": "恍然大悟后立刻产生新的疑问",
                "key_scenes": [{"scene": "真相揭露", "purpose": "重构读者理解", "emotion": "震惊", "reader_reaction": "恍然大悟", "technique": "用细节不协调感制造悬疑"}],
            },
            "cooldown": {
                "reader_experience": "松一口气但隐隐不安",
                "key_scenes": [{"scene": "角色互动", "purpose": "推进关系", "emotion": "温暖", "reader_reaction": "松一口气", "technique": "用生活化细节营造温度"}],
            },
            "transition": {
                "reader_experience": "感觉剧情在推进，新悬念让人想继续看",
                "key_scenes": [{"scene": "新信息引入", "purpose": "承上启下", "emotion": "好奇", "reader_reaction": "好奇心被勾起", "technique": "用角色发现引出新信息"}],
            },
        }
        fallback = rhythm_fallbacks.get(rhythm_type, rhythm_fallbacks["transition"])
        return {
            "chapter_intent": f"第{chapter_number}章：推进主线剧情",
            "reader_experience": fallback["reader_experience"],
            "must_include": [outline[:50]] if outline else ["推进剧情"],
            "must_exclude": [],
            "emotion_arc": "平稳→紧张→悬念",
            "key_scenes": fallback["key_scenes"],
            "hooks_to_advance": [],
            "character_focus": [],
            "pacing_note": f"节奏类型：{rhythm_type}"
        }
