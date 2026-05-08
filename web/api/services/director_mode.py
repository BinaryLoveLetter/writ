"""
导演模式引擎 (Director Mode Engine) — 借鉴 Reverie Novel Mode

核心理念：用户给方向，AI写细节，降低创作门槛

四种输入类型：
1. 动作描述 → 场景扩展（"他走进古堡" → 完整场景描写）
2. 对话 → 交互扩展（"我知道你做了什么" → 完整对话场景）
3. 叙述 → 氛围扩展（"清晨的城市苏醒了" → 氛围描写）
4. 描写请求 → 画面扩展（"古老的图书馆" → 画面描写）
"""

import json
import logging
import re
import asyncio
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

INPUT_TYPE_ACTION = "action"
INPUT_TYPE_DIALOGUE = "dialogue"
INPUT_TYPE_NARRATION = "narration"
INPUT_TYPE_DESCRIPTION = "description"

INPUT_TYPES = {
    INPUT_TYPE_ACTION: {
        "label": "动作描述 → 场景扩展",
        "icon": "⚔️",
        "description": "输入一个动作或事件，AI扩展为完整的场景描写",
        "examples": ["他走进古堡", "她拔出了剑", "门突然被踢开"],
    },
    INPUT_TYPE_DIALOGUE: {
        "label": "对话 → 交互扩展",
        "icon": "💬",
        "description": "输入一句对话，AI扩展为完整的交互场景",
        "examples": ["我知道你做了什么", "你真的要这么做吗？", "我绝不会放过你"],
    },
    INPUT_TYPE_NARRATION: {
        "label": "叙述 → 氛围扩展",
        "icon": "🌅",
        "description": "输入一段叙述方向，AI扩展为氛围描写",
        "examples": ["清晨的城市苏醒了", "暴风雨来临前的宁静", "战后的废墟"],
    },
    INPUT_TYPE_DESCRIPTION: {
        "label": "描写请求 → 画面扩展",
        "icon": "🖼️",
        "description": "输入一个场景或对象，AI扩展为画面描写",
        "examples": ["古老的图书馆", "月光下的湖面", "繁华的集市"],
    },
}

DIALOGUE_INDICATORS = [
    '说', '道', '喊', '叫', '问', '答', '笑', '吼', '低语', '呢喃',
    '？', '！', '吧', '呢', '啊', '吗',
    '我', '你', '他', '她',
    '不要', '不能', '必须', '一定', '为什么',
]

ACTION_INDICATORS = [
    '走', '跑', '跳', '打', '踢', '抓', '推', '拉', '挥', '砍',
    '拿', '放', '开', '关', '进', '出', '上', '下', '站', '坐',
    '拔', '刺', '闪', '躲', '冲', '退', '追', '逃',
]

NARRATION_INDICATORS = [
    '清晨', '黄昏', '夜晚', '黎明', '午后', '深夜',
    '城市', '森林', '山脉', '河流', '大海', '天空',
    '苏醒', '沉睡', '来临', '消散', '蔓延', '笼罩',
    '宁静', '喧嚣', '荒凉', '繁华', '寂寥',
]

DESCRIPTION_INDICATORS = [
    '古老', '巨大', '宏伟', '破旧', '华丽', '朴素',
    '图书馆', '城堡', '宫殿', '寺庙', '集市', '酒馆',
    '月光', '阳光', '星光', '火光', '烛光',
    '湖面', '山顶', '海底', '云端',
]


def classify_input(user_input: str) -> str:
    if not user_input or not user_input.strip():
        return INPUT_TYPE_NARRATION

    text = user_input.strip()

    if '"' in text or '"' in text or '「' in text or '」' in text:
        return INPUT_TYPE_DIALOGUE

    has_dialogue_punct = text.endswith('？') or text.endswith('！') or text.endswith('?') or text.endswith('!')
    has_dialogue_words = any(ind in text for ind in ['你', '我', '他', '她', '我们', '你们'])
    has_dialogue_ending = text.endswith('吧') or text.endswith('呢') or text.endswith('啊') or text.endswith('吗')

    dialogue_score = sum(1 for ind in DIALOGUE_INDICATORS if ind in text)
    action_score = sum(1 for ind in ACTION_INDICATORS if ind in text)
    narration_score = sum(1 for ind in NARRATION_INDICATORS if ind in text)
    description_score = sum(1 for ind in DESCRIPTION_INDICATORS if ind in text)

    if has_dialogue_punct and has_dialogue_words:
        dialogue_score += 3
    if has_dialogue_ending:
        dialogue_score += 2

    scores = {
        INPUT_TYPE_ACTION: action_score,
        INPUT_TYPE_DIALOGUE: dialogue_score,
        INPUT_TYPE_NARRATION: narration_score,
        INPUT_TYPE_DESCRIPTION: description_score,
    }

    max_score = max(scores.values())
    if max_score == 0:
        if len(text) <= 8 and any(c in text for c in '走跑打拿开'):
            return INPUT_TYPE_ACTION
        if any(c in text for c in '的之'):
            return INPUT_TYPE_DESCRIPTION
        return INPUT_TYPE_NARRATION

    for input_type, score in scores.items():
        if score == max_score:
            return input_type

    return INPUT_TYPE_NARRATION


EXPANSION_PROMPTS = {
    INPUT_TYPE_ACTION: """你是一位资深网文写手。用户给出了一个动作/事件的简短描述，请将其扩展为一段生动的场景描写。

## 扩展要求
1. 保持动作的核心意图不变
2. 添加环境描写（光影、声音、气味）
3. 添加角色的微表情和肢体语言
4. 控制节奏：动作前有蓄势，动作中有张力，动作后有余韵
5. 字数控制在300-600字

## 题材：{genre}
## 当前上下文
{context}

## 用户的动作描述
{user_input}

## 扩展后的场景描写""",

    INPUT_TYPE_DIALOGUE: """你是一位资深网文写手。用户给出了一句对话，请将其扩展为一段完整的交互场景。

## 扩展要求
1. 保持对话的核心含义不变
2. 添加说话者的语气、表情、动作
3. 添加听者的反应（表情、心理活动）
4. 围绕对话展开2-3轮交互
5. 对话要有潜台词，不要直白
6. 字数控制在300-600字

## 题材：{genre}
## 当前上下文
{context}

## 用户的对话
{user_input}

## 扩展后的交互场景""",

    INPUT_TYPE_NARRATION: """你是一位资深网文写手。用户给出了一段叙述方向，请将其扩展为一段氛围感十足的描写。

## 扩展要求
1. 五感描写：视觉、听觉、嗅觉、触觉、味觉（至少3种）
2. 动静结合：大环境的静 + 细节的动
3. 虚实相生：实景 + 意境/情感投射
4. 节奏：由远及近，由大及小，由景入情
5. 字数控制在300-600字

## 题材：{genre}
## 当前上下文
{context}

## 用户的叙述方向
{user_input}

## 扩展后的氛围描写""",

    INPUT_TYPE_DESCRIPTION: """你是一位资深网文写手。用户给出了一个场景/对象的描写请求，请将其扩展为一段画面感十足的描写。

## 扩展要求
1. 空间层次：远景 → 中景 → 近景 → 特写
2. 光影效果：光源、明暗对比、色彩
3. 细节质感：材质、纹理、岁月痕迹
4. 生命力：场景中的动态元素（风、光、影、人）
5. 情感基调：描写要服务于当前叙事氛围
6. 字数控制在300-600字

## 题材：{genre}
## 当前上下文
{context}

## 用户的描写请求
{user_input}

## 扩展后的画面描写""",
}


class DirectorModeEngine:
    """导演模式引擎 — 借鉴 Reverie Novel Mode"""

    def __init__(self, llm_client=None):
        self.llm = llm_client

    def classify_input(self, user_input: str) -> Dict:
        input_type = classify_input(user_input)
        type_info = INPUT_TYPES.get(input_type, {})
        return {
            "input_type": input_type,
            "label": type_info.get("label", ""),
            "icon": type_info.get("icon", ""),
            "description": type_info.get("description", ""),
        }

    async def expand(self, user_input: str, input_type: str = None,
                     genre: str = "", context: str = "") -> Dict:
        if not user_input or not user_input.strip():
            return {"success": False, "error": "输入不能为空"}

        if input_type is None:
            input_type = classify_input(user_input)

        if input_type not in INPUT_TYPES:
            input_type = INPUT_TYPE_NARRATION

        prompt_template = EXPANSION_PROMPTS.get(input_type, EXPANSION_PROMPTS[INPUT_TYPE_NARRATION])
        prompt = prompt_template.format(
            genre=genre or "玄幻",
            context=context[:800] if context else "（暂无上下文）",
            user_input=user_input.strip(),
        )

        if not self.llm:
            return {
                "success": False,
                "error": "LLM客户端未配置",
                "input_type": input_type,
            }

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_text(
                    prompt=prompt,
                    max_tokens=1200,
                    temperature=0.7,
                )
            )

            if not result or not result.strip():
                return {"success": False, "error": "AI生成结果为空"}

            expanded_text = result.strip()

            return {
                "success": True,
                "input_type": input_type,
                "input_type_label": INPUT_TYPES[input_type]["label"],
                "original_input": user_input.strip(),
                "expanded_text": expanded_text,
                "word_count": len(expanded_text),
            }
        except Exception as e:
            logger.warning(f"导演模式扩展失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "input_type": input_type,
            }

    async def expand_with_context(self, user_input: str, novel_id: str,
                                   chapter_number: int = 0,
                                   input_type: str = None) -> Dict:
        context_text = ""
        genre = ""

        try:
            from web.database import fetch_one, async_fetch_one, async_fetch_all, async_execute_query
            novel = await async_fetch_one("SELECT genre FROM novels WHERE id = ?", (novel_id,))
            if novel:
                genre = novel.get("genre", "")

            if chapter_number > 0:
                prev_ch = await async_fetch_one(
                    "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                    (novel_id, chapter_number - 1)
                )
                if prev_ch and prev_ch.get("content"):
                    context_text = prev_ch["content"][-500:]

                curr_ch = await async_fetch_one(
                    "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                    (novel_id, chapter_number)
                )
                if curr_ch and curr_ch.get("content"):
                    context_text = curr_ch["content"][-300:] + "\n" + context_text
        except Exception as e:
            logger.warning(f"获取上下文失败: {e}")

        return await self.expand(
            user_input=user_input,
            input_type=input_type,
            genre=genre,
            context=context_text,
        )

    def get_input_types(self) -> Dict:
        return INPUT_TYPES

    def get_suggestions(self, genre: str = "", context: str = "") -> List[Dict]:
        suggestions = []
        for input_type, info in INPUT_TYPES.items():
            examples = info.get("examples", [])
            if examples:
                import random
                example = random.choice(examples)
                suggestions.append({
                    "type": input_type,
                    "label": info["label"],
                    "icon": info["icon"],
                    "suggestion": example,
                })
        return suggestions
