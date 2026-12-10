import asyncio
import logging
import json

from web.api.services.observation_mode import is_observation_mode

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

OBSERVATION_PLANNER_SYSTEM_PROMPT = """你是一个专业的观察录章节规划师（Planner Agent）。
你的任务是在写作之前，根据卷主题、章节标题和前文气质，生成一份克制的观察型章节意图。

重要：你不是规划商业连载剧情，而是规划一篇可以独立成篇的人性观察。重点是观察点、场景、细节、关系变化和留白。

输出JSON格式：
{
    "chapter_intent": "本篇核心观察点（一句话）",
    "reader_experience": "读完这篇，读者应留下什么具体余味？（一句话）",
    "must_include": ["必须出现的生活细节/关系处境1", "必须出现的生活细节/关系处境2", ...],
    "must_exclude": ["必须避免的说教/伪学术/短视频化表达1", ...],
    "emotion_arc": "情绪走向（如：平静→刺痛→留白）",
    "key_scenes": [
        {
            "scene": "场景描述",
            "purpose": "观察目的",
            "emotion": "情绪标签",
            "reader_reaction": "预期读者反应（如：沉默/刺痛/想起某个人）",
            "technique": "达成这个反应的写法（如：白描动作/留出未说出口的话/用物件收尾）"
        }
    ],
    "hooks_to_advance": [],
    "character_focus": ["本篇重点观察的人或关系"],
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
        observation_mode = is_observation_mode(
            genre=genre_profile.get('name', ''),
            context=context,
        )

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

        if observation_mode:
            prompt = f"""请为第{chapter_number}篇生成观察录章节意图。

## 大纲
{outline_text}

## 节奏类型
{rhythm_type}

## 前文摘要
{previous_summary[:500] if previous_summary else '无'}

## 可延续的观察线索
{hooks_text if hooks_text else '无'}

## 本篇观察对象
{char_names}

## 题材
{genre_profile.get('name', '通用')}

请生成观察型章节意图："""
        else:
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
            if observation_mode:
                return self._fallback_observation_plan(chapter_number, outline_text, rhythm_type)
            return self._fallback_plan(chapter_number, outline_text, rhythm_type)

        try:
            result = await asyncio.wait_for(
                self.llm.async_generate_json(
                    prompt=prompt,
                    system_prompt=OBSERVATION_PLANNER_SYSTEM_PROMPT if observation_mode else self.system_prompt,
                    max_tokens=800,
                    temperature=self.temperature
                ),
                timeout=90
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

        if observation_mode:
            return self._fallback_observation_plan(chapter_number, outline_text, rhythm_type)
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

    def _fallback_observation_plan(self, chapter_number: int, outline: str, rhythm_type: str) -> dict:
        return {
            "chapter_intent": f"第{chapter_number}篇：围绕题目呈现一个具体人性观察",
            "reader_experience": "读完后留下轻微刺痛和回想空间，而不是被作者说服。",
            "must_include": [outline[:50]] if outline else ["具体生活场景", "可见动作", "克制留白"],
            "must_exclude": ["说教总结", "伪学术断言", "短视频式金句", "夸张反转"],
            "emotion_arc": "平静→细微刺痛→留白",
            "key_scenes": [
                {
                    "scene": "一个普通生活场景中关系发生细小偏移",
                    "purpose": "让观察点通过动作和沉默显形",
                    "emotion": "克制",
                    "reader_reaction": "读者意识到熟悉处境里的不平等或迟钝",
                    "technique": "用物件、停顿、没说出口的话收束",
                }
            ],
            "hooks_to_advance": [],
            "character_focus": [],
            "pacing_note": f"观察录节奏：{rhythm_type}"
        }
