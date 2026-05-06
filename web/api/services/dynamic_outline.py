"""
动态层次大纲管理器 — 借鉴DOME的DHO(Dynamic Hierarchical Outline)机制

三层大纲结构：
- L1 粗略大纲（全书骨架）：卷/幕/转折点
- L2 阶段大纲（当前卷详细）：章节概要 + 伏笔安排
- L3 章节大纲（即将写作的章节）：详细节拍 + 对话要点

动态调整规则：
- 每写完一章，检查L2大纲是否需要调整
- 每写完一卷，检查L1大纲是否需要调整
- 重大剧情转折时，触发L1重规划
"""

import json
import logging
import asyncio
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

STORY_STRUCTURES = {
    "three_act": {
        "name": "三幕结构",
        "description": "经典三幕：建置→对抗→结局",
        "acts": [
            {"name": "第一幕：建置", "range": "1-25%", "purpose": "介绍世界、角色、核心冲突"},
            {"name": "第二幕：对抗", "range": "25-75%", "purpose": "冲突升级、挫折、转折"},
            {"name": "第三幕：结局", "range": "75-100%", "purpose": "高潮、决战、收束"}
        ]
    },
    "hero_journey": {
        "name": "英雄之旅",
        "description": "坎贝尔英雄之旅12阶段",
        "acts": [
            {"name": "启程", "range": "1-20%", "purpose": "平凡世界→冒险召唤→跨越门槛"},
            {"name": "启蒙", "range": "20-70%", "purpose": "试炼→盟友→敌人→接近深渊→磨难→报酬"},
            {"name": "归来", "range": "70-100%", "purpose": "回归之路→复活→携万灵丹归"}
        ]
    },
    "rising_action": {
        "name": "网文爽文结构",
        "description": "不断升级的爽点+钩子循环",
        "acts": [
            {"name": "起步期", "range": "1-15%", "purpose": "金手指觉醒、初露锋芒"},
            {"name": "上升期", "range": "15-50%", "purpose": "打脸循环、实力攀升、势力扩张"},
            {"name": "争霸期", "range": "50-85%", "purpose": "大势力对抗、格局升级、终极挑战"},
            {"name": "收官期", "range": "85-100%", "purpose": "终极对决、伏笔回收、大结局"}
        ]
    },
    "mystery": {
        "name": "悬疑推理结构",
        "description": "线索铺设→推理→揭秘",
        "acts": [
            {"name": "设谜", "range": "1-25%", "purpose": "案件发生、初步调查、核心谜题"},
            {"name": "追查", "range": "25-60%", "purpose": "线索收集、误导、反转"},
            {"name": "揭秘", "range": "60-85%", "purpose": "真相浮出、对峙、动机揭示"},
            {"name": "余韵", "range": "85-100%", "purpose": "收束、伏笔回收、后续影响"}
        ]
    }
}

GENRE_STRUCTURE_MAP = {
    "玄幻": "rising_action",
    "仙侠": "rising_action",
    "都市": "rising_action",
    "穿越": "hero_journey",
    "游戏": "rising_action",
    "科幻": "three_act",
    "悬疑": "mystery",
    "历史": "three_act",
    "末世": "hero_journey",
    "系统流": "rising_action",
}


class DynamicOutlineManager:

    def __init__(self, llm_client=None, novel_id: str = ""):
        self.llm = llm_client
        self.novel_id = novel_id

    async def generate_rough_outline(self, seed_concept: str, genre: str,
                                      total_chapters: int = 50,
                                      protagonist: str = "",
                                      world_setting: str = "") -> Dict:
        structure_key = GENRE_STRUCTURE_MAP.get(genre, "three_act")
        structure = STORY_STRUCTURES[structure_key]

        prompt = f"""你是一位资深{genre}网文编辑。请根据以下信息生成小说的粗略大纲（L1级别）。

## 种子概念
{seed_concept}

## 基本信息
- 题材：{genre}
- 总章数：{total_chapters}
- 主角：{protagonist}
- 世界设定：{world_setting}
- 叙事结构：{structure['name']}（{structure['description']}）

## 输出格式（JSON）
{{
  "title": "小说标题",
  "structure_type": "{structure_key}",
  "core_conflict": "核心冲突描述",
  "theme": "主题",
  "volumes": [
    {{
      "volume_number": 1,
      "name": "卷名",
      "act": "对应{structure['name']}的哪个阶段",
      "chapter_range": [1, 15],
      "purpose": "本卷目的",
      "key_events": ["关键事件1", "关键事件2", "关键事件3"],
      "foreshadowing_plan": ["需种植的伏笔1", "需种植的伏笔2"],
      "character_arcs": ["角色弧线变化1"],
      "climax": "本卷高潮"
    }}
  ],
  "major_turning_points": [
    {{"chapter": 15, "description": "重大转折描述"}}
  ],
  "ending_type": "开放式/封闭式/悬念式"
}}"""

        try:
            if self.llm:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, lambda: self.llm.generate_json(prompt=prompt, max_tokens=2000, temperature=0.7)
                )
                if isinstance(result, list):
                    result = result[0] if result else {}
            else:
                result = self._fallback_rough_outline(seed_concept, genre, total_chapters, structure)
            return result
        except Exception as e:
            logger.warning(f"L1大纲生成失败，使用fallback: {e}")
            return self._fallback_rough_outline(seed_concept, genre, total_chapters, structure)

    def _fallback_rough_outline(self, seed_concept: str, genre: str,
                                 total_chapters: int, structure: Dict) -> Dict:
        volumes = []
        for i, act in enumerate(structure["acts"]):
            start_ch = int(total_chapters * self._parse_percent(act["range"], start=True))
            end_ch = int(total_chapters * self._parse_percent(act["range"], start=False))
            volumes.append({
                "volume_number": i + 1,
                "name": act["name"],
                "act": act["name"],
                "chapter_range": [max(1, start_ch), min(total_chapters, end_ch)],
                "purpose": act["purpose"],
                "key_events": [],
                "foreshadowing_plan": [],
                "character_arcs": [],
                "climax": ""
            })
        return {
            "title": seed_concept[:20],
            "structure_type": structure.get("name", "三幕结构"),
            "core_conflict": seed_concept[:50],
            "theme": "",
            "volumes": volumes,
            "major_turning_points": [],
            "ending_type": "开放式"
        }

    @staticmethod
    def _parse_percent(range_str: str, start: bool = True) -> float:
        parts = range_str.replace("%", "").split("-")
        if len(parts) == 2:
            return int(parts[0]) / 100 if start else int(parts[1]) / 100
        return int(parts[0]) / 100

    async def expand_stage_outline(self, volume_number: int, rough_outline: Dict,
                                    written_chapters: List[Dict], genre: str = "") -> Dict:
        volume = None
        for v in rough_outline.get("volumes", []):
            if v.get("volume_number") == volume_number:
                volume = v
                break
        if not volume:
            return {"chapters": []}

        ch_start, ch_end = volume.get("chapter_range", [1, 10])
        written_summary = ""
        if written_chapters:
            written_summary = "\n".join([
                f"第{ch.get('chapter_number', i+1)}章：{ch.get('title', '')} — {ch.get('summary', ch.get('content', '')[:80])}"
                for i, ch in enumerate(written_chapters[-10:])
            ])

        prompt = f"""你是一位资深{genre}网文编辑。请为以下卷生成详细的阶段大纲（L2级别）。

## 卷信息
- 卷号：第{volume_number}卷「{volume.get('name', '')}」
- 章节范围：第{ch_start}-{ch_end}章
- 本卷目的：{volume.get('purpose', '')}
- 关键事件：{', '.join(volume.get('key_events', []))}
- 伏笔安排：{', '.join(volume.get('foreshadowing_plan', []))}
- 本卷高潮：{volume.get('climax', '')}

## 已写章节摘要
{written_summary if written_summary else "（尚未开始写作）"}

## 输出格式（JSON）
{{
  "volume_number": {volume_number},
  "chapters": [
    {{
      "chapter_number": {ch_start},
      "title": "章节标题",
      "summary": "本章概要（50-100字）",
      "key_scenes": ["场景1", "场景2"],
      "foreshadowing": ["种植/回收的伏笔"],
      "emotional_beat": "紧张/温馨/悲伤/兴奋",
      "hook_type": "悬念/反转/揭秘/危机",
      "character_focus": ["聚焦角色1", "聚焦角色2"]
    }}
  ],
  "pacing_notes": "节奏说明"
}}"""

        try:
            if self.llm:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, lambda: self.llm.generate_json(prompt=prompt, max_tokens=3000, temperature=0.6)
                )
                if isinstance(result, list):
                    result = result[0] if result else {}
                return result
        except Exception as e:
            logger.warning(f"L2大纲生成失败: {e}")

        chapters = []
        for ch_num in range(ch_start, ch_end + 1):
            chapters.append({
                "chapter_number": ch_num,
                "title": f"第{ch_num}章",
                "summary": "",
                "key_scenes": [],
                "foreshadowing": [],
                "emotional_beat": "neutral",
                "hook_type": "suspense",
                "character_focus": []
            })
        return {"volume_number": volume_number, "chapters": chapters}

    async def generate_chapter_beats(self, chapter_number: int, stage_outline: Dict,
                                      prev_chapter_summary: str = "", genre: str = "") -> Dict:
        chapter_info = None
        for ch in stage_outline.get("chapters", []):
            if ch.get("chapter_number") == chapter_number:
                chapter_info = ch
                break
        if not chapter_info:
            chapter_info = {"chapter_number": chapter_number, "title": f"第{chapter_number}章", "summary": ""}

        prompt = f"""你是一位资深{genre}网文编辑。请为以下章节生成详细的写作节拍（L3级别）。

## 章节信息
- 章号：第{chapter_number}章「{chapter_info.get('title', '')}」
- 概要：{chapter_info.get('summary', '')}
- 关键场景：{', '.join(chapter_info.get('key_scenes', []))}
- 伏笔安排：{', '.join(chapter_info.get('foreshadowing', []))}
- 情感节拍：{chapter_info.get('emotional_beat', 'neutral')}
- 钩子类型：{chapter_info.get('hook_type', 'suspense')}
- 聚焦角色：{', '.join(chapter_info.get('character_focus', []))}

## 上一章摘要
{prev_chapter_summary if prev_chapter_summary else "（这是第一章）"}

## 输出格式（JSON）
{{
  "chapter_number": {chapter_number},
  "title": "章节标题",
  "opening": "开篇描写方向（如何切入）",
  "beats": [
    {{
      "beat_number": 1,
      "type": "scene/dialogue/action/reflection",
      "description": "节拍描述",
      "characters_involved": ["角色"],
      "emotional_tone": "情感基调",
      "key_dialogue_hint": "关键对话提示（可选）"
    }}
  ],
  "climax_beat": 3,
  "ending_hook": "章末钩子设计",
  "word_count_target": 3000,
  "checklist": ["必须完成的事项1", "必须完成的事项2"]
}}"""

        try:
            if self.llm:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, lambda: self.llm.generate_json(prompt=prompt, max_tokens=1500, temperature=0.6)
                )
                if isinstance(result, list):
                    result = result[0] if result else {}
                return result
        except Exception as e:
            logger.warning(f"L3节拍生成失败: {e}")

        return {
            "chapter_number": chapter_number,
            "title": chapter_info.get("title", f"第{chapter_number}章"),
            "opening": "",
            "beats": [],
            "climax_beat": 0,
            "ending_hook": "",
            "word_count_target": 3000,
            "checklist": []
        }

    async def check_outline_adaptation(self, chapter_number: int, written_content: str,
                                        stage_outline: Dict, rough_outline: Dict) -> Dict:
        chapter_info = None
        for ch in stage_outline.get("chapters", []):
            if ch.get("chapter_number") == chapter_number:
                chapter_info = ch
                break

        planned_summary = chapter_info.get("summary", "") if chapter_info else ""

        prompt = f"""请评估已写章节内容与大纲的偏差程度。

## 大纲规划
{planned_summary}

## 实际内容（前500字）
{written_content[:500]}

## 评估维度
1. 剧情方向偏差（0-10分，0=完全一致，10=完全偏离）
2. 角色行为偏差
3. 情感基调偏差
4. 是否引入大纲外的新元素

## 输出格式（JSON）
{{
  "deviation_score": 0,
  "direction_deviation": 0,
  "character_deviation": 0,
  "tone_deviation": 0,
  "new_elements": ["新元素1"],
  "needs_l2_adjustment": false,
  "needs_l1_adjustment": false,
  "adjustment_suggestions": ["建议1"],
  "reasoning": "分析说明"
}}"""

        try:
            if self.llm:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, lambda: self.llm.generate_json(prompt=prompt, max_tokens=500, temperature=0.3)
                )
                if isinstance(result, list):
                    result = result[0] if result else {}
                return result
        except Exception as e:
            logger.warning(f"大纲适配度检查失败: {e}")

        return {
            "deviation_score": 0,
            "direction_deviation": 0,
            "needs_l2_adjustment": False,
            "needs_l1_adjustment": False,
            "adjustment_suggestions": [],
            "reasoning": "检查失败，跳过适配度评估"
        }
