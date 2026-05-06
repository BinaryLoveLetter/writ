"""
写作动态Checklist — 借鉴 Writer-R1 的动态checklist机制

核心功能：
1. 为即将写作的章节生成质量检查清单
2. 检查已写内容是否满足checklist
3. 动态调整checklist（根据写作进度和反馈）
4. 集成Anti-Slop检查项
"""

import asyncio
import json
import logging
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

CHECKLIST_PRIORITY_MUST = "must"
CHECKLIST_PRIORITY_SHOULD = "should"
CHECKLIST_PRIORITY_NICE = "nice"

CHECKLIST_CATEGORIES = {
    "plot": "剧情推进",
    "foreshadow": "伏笔管理",
    "character": "角色塑造",
    "hook": "章末钩子",
    "taboo": "禁忌规避",
    "pacing": "节奏控制",
    "consistency": "一致性",
    "anti_slop": "AI痕迹",
}

GENRE_CHECKLIST_TEMPLATES = {
    "玄幻": [
        {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
        {"item": "修炼/战斗场景有细节描写", "type": "character", "priority": "should"},
        {"item": "境界体系使用正确", "type": "consistency", "priority": "must"},
        {"item": "章末设置钩子或悬念", "type": "hook", "priority": "must"},
        {"item": "避免使用'不禁''竟然'等AI痕迹词", "type": "anti_slop", "priority": "should"},
        {"item": "爽点/打脸/升级至少出现一处", "type": "plot", "priority": "should"},
    ],
    "都市": [
        {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
        {"item": "都市场景描写真实可信", "type": "character", "priority": "should"},
        {"item": "避免修仙/武侠词汇", "type": "taboo", "priority": "must"},
        {"item": "章末设置钩子或悬念", "type": "hook", "priority": "must"},
        {"item": "商业/职场细节合理", "type": "consistency", "priority": "should"},
        {"item": "避免使用'不禁''竟然'等AI痕迹词", "type": "anti_slop", "priority": "should"},
    ],
    "仙侠": [
        {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
        {"item": "仙侠术语使用正确", "type": "consistency", "priority": "must"},
        {"item": "道法/飞剑描写有画面感", "type": "character", "priority": "should"},
        {"item": "章末设置钩子或悬念", "type": "hook", "priority": "must"},
        {"item": "避免使用现代都市词汇", "type": "taboo", "priority": "should"},
        {"item": "避免使用'不禁''竟然'等AI痕迹词", "type": "anti_slop", "priority": "should"},
    ],
    "科幻": [
        {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
        {"item": "科技设定自洽", "type": "consistency", "priority": "must"},
        {"item": "科幻概念解释清晰", "type": "character", "priority": "should"},
        {"item": "章末设置钩子或悬念", "type": "hook", "priority": "must"},
        {"item": "避免奇幻/修仙词汇", "type": "taboo", "priority": "should"},
        {"item": "避免使用'不禁''竟然'等AI痕迹词", "type": "anti_slop", "priority": "should"},
    ],
}

DEFAULT_CHECKLIST = [
    {"item": "本章必须推进主线剧情", "type": "plot", "priority": "must"},
    {"item": "章末设置钩子或悬念", "type": "hook", "priority": "must"},
    {"item": "角色行为符合设定", "type": "consistency", "priority": "must"},
    {"item": "避免使用'不禁''竟然'等AI痕迹词", "type": "anti_slop", "priority": "should"},
    {"item": "章节字数达标", "type": "pacing", "priority": "should"},
    {"item": "对话/叙述比例合理", "type": "pacing", "priority": "nice"},
]


class WritingChecklist:
    """写作过程动态Checklist — 借鉴Writer-R1"""

    def __init__(self, llm_client=None):
        self.llm = llm_client

    def generate_chapter_checklist(self, chapter_number: int, outline: Dict = None,
                                    genre: str = "", truth_files: Dict = None) -> List[Dict]:
        checklist = []

        base_template = GENRE_CHECKLIST_TEMPLATES.get(genre, DEFAULT_CHECKLIST)
        for item in base_template:
            checklist.append({
                "item": item["item"],
                "type": item["type"],
                "priority": item["priority"],
                "status": "pending",
                "category_label": CHECKLIST_CATEGORIES.get(item["type"], item["type"]),
            })

        if truth_files:
            pending_hooks = truth_files.get("pending_hooks", {})
            must_hooks = [h for h in pending_hooks.get("hooks", [])
                          if h.get("urgency") == "必须回收" and h.get("status") in ("planted", "active")]
            for h in must_hooks[:3]:
                desc = h.get("description", "")[:20]
                checklist.append({
                    "item": f"回收伏笔：{desc}",
                    "type": "foreshadow",
                    "priority": CHECKLIST_PRIORITY_MUST,
                    "status": "pending",
                    "category_label": CHECKLIST_CATEGORIES["foreshadow"],
                })

            emotional_trajectory = truth_files.get("emotional_trajectory", {})
            tension = emotional_trajectory.get("tension_level", 5)
            if tension > 7:
                checklist.append({
                    "item": "当前紧张度高，本章需要释放或转折",
                    "type": "pacing",
                    "priority": CHECKLIST_PRIORITY_SHOULD,
                    "status": "pending",
                    "category_label": CHECKLIST_CATEGORIES["pacing"],
                })
            elif tension < 3:
                checklist.append({
                    "item": "当前节奏偏慢，需要增加冲突或新信息",
                    "type": "pacing",
                    "priority": CHECKLIST_PRIORITY_SHOULD,
                    "status": "pending",
                    "category_label": CHECKLIST_CATEGORIES["pacing"],
                })

            character_matrix = truth_files.get("character_matrix", {})
            characters = character_matrix.get("characters", [])
            for ch in characters[:3]:
                name = ch.get("name", "")
                if name and ch.get("recent_changes"):
                    checklist.append({
                        "item": f"展示{name}的近期变化/成长",
                        "type": "character",
                        "priority": CHECKLIST_PRIORITY_NICE,
                        "status": "pending",
                        "category_label": CHECKLIST_CATEGORIES["character"],
                    })

        if outline and outline.get("outline"):
            outline_text = outline.get("outline", "")
            if "伏笔" in outline_text or "暗示" in outline_text:
                checklist.append({
                    "item": "按大纲要求种植/推进伏笔",
                    "type": "foreshadow",
                    "priority": CHECKLIST_PRIORITY_SHOULD,
                    "status": "pending",
                    "category_label": CHECKLIST_CATEGORIES["foreshadow"],
                })

        checklist.sort(key=lambda x: (
            0 if x["priority"] == CHECKLIST_PRIORITY_MUST else (
                1 if x["priority"] == CHECKLIST_PRIORITY_SHOULD else 2),
        ))

        return checklist

    def check_completed(self, content: str, checklist: List[Dict]) -> List[Dict]:
        if not content or not checklist:
            return checklist

        result = []
        for item in checklist:
            checked_item = dict(item)
            checked = self._check_single_item(content, item)
            checked_item["status"] = "completed" if checked else "pending"
            result.append(checked_item)

        return result

    def _check_single_item(self, content: str, item: Dict) -> bool:
        item_text = item.get("item", "")
        item_type = item.get("type", "")

        if item_type == "hook":
            hook_keywords = ['？', '！', '……', '——', '却不知道', '并不知道', '殊不知', '然而', '但是', '就在']
            return any(kw in content[-500:] for kw in hook_keywords)

        if item_type == "anti_slop":
            slop_words = ['不禁', '竟然', '居然', '心中暗想', '暗自思忖', '与此同时',
                          '嘴角微微上扬', '眼中闪过一丝', '心中一震', '倒吸一口凉气']
            return not any(sw in content for sw in slop_words)

        if item_type == "pacing":
            if "字数" in item_text:
                return len(content) >= 2000
            if "比例" in item_text:
                dialogue_lines = sum(1 for line in content.split('\n')
                                     if '"' in line or '「' in line)
                total_lines = max(1, len([l for l in content.split('\n') if l.strip()]))
                ratio = dialogue_lines / total_lines
                return 0.1 <= ratio <= 0.7
            return True

        if item_type == "foreshadow":
            foreshadow_keywords = ['伏笔', '暗示', '秘密', '谜团', '悬念', '神秘', '暗藏']
            return any(kw in content for kw in foreshadow_keywords)

        if item_type == "taboo":
            if "修仙" in item_text or "武侠" in item_text:
                taboo_words = ['修炼', '灵气', '功法', '境界', '丹药', '飞剑', '道法']
                return not any(tw in content for tw in taboo_words)
            if "现代" in item_text:
                modern_words = ['公司', '总裁', '合同', '手机', '电脑']
                return not any(mw in content for mw in modern_words)
            return True

        if item_type == "consistency":
            return len(content) >= 500

        if item_type == "plot":
            change_keywords = ['突然', '然而', '但是', '不料', '谁知', '就在这时', '转折']
            return any(kw in content for kw in change_keywords)

        if item_type == "character":
            return len(content) >= 500

        return True

    def get_completion_report(self, checklist: List[Dict]) -> Dict:
        if not checklist:
            return {"total": 0, "completed": 0, "rate": 0, "must_completed": True}

        total = len(checklist)
        completed = sum(1 for item in checklist if item.get("status") == "completed")
        must_items = [item for item in checklist if item.get("priority") == CHECKLIST_PRIORITY_MUST]
        must_completed = all(item.get("status") == "completed" for item in must_items)

        by_category = {}
        for item in checklist:
            cat = item.get("type", "other")
            if cat not in by_category:
                by_category[cat] = {"total": 0, "completed": 0}
            by_category[cat]["total"] += 1
            if item.get("status") == "completed":
                by_category[cat]["completed"] += 1

        return {
            "total": total,
            "completed": completed,
            "rate": round(completed / max(total, 1) * 100, 1),
            "must_completed": must_completed,
            "must_total": len(must_items),
            "must_done": sum(1 for item in must_items if item.get("status") == "completed"),
            "by_category": by_category,
        }

    async def ai_generate_checklist(self, chapter_number: int, genre: str = "",
                                     outline_text: str = "", truth_files: Dict = None) -> List[Dict]:
        if not self.llm:
            return self.generate_chapter_checklist(chapter_number, genre=genre, truth_files=truth_files)

        context_parts = []
        if genre:
            context_parts.append(f"题材：{genre}")
        if outline_text:
            context_parts.append(f"本章大纲：{outline_text[:300]}")

        if truth_files:
            pending_hooks = truth_files.get("pending_hooks", {})
            active_hooks = [h for h in pending_hooks.get("hooks", [])
                            if h.get("status") in ("planted", "active")]
            if active_hooks:
                hook_descs = [h.get("description", "")[:15] for h in active_hooks[:5]]
                context_parts.append(f"活跃伏笔：{', '.join(hook_descs)}")

            trajectory = truth_files.get("emotional_trajectory", {})
            if trajectory.get("current_tone"):
                context_parts.append(f"当前基调：{trajectory['current_tone']}")

        context = "\n".join(context_parts) if context_parts else "无特殊上下文"

        prompt = f"""你是一位资深网文编辑。请为第{chapter_number}章生成一份写作质量检查清单。

## 上下文
{context}

## 输出要求
生成5-8条检查项，每条包含：
1. item: 检查项描述（简洁，15字以内）
2. type: 类型（plot/foreshadow/character/hook/taboo/pacing/consistency/anti_slop）
3. priority: 优先级（must/should/nice）

只返回JSON数组，不要其他内容。

检查清单："""

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None, lambda: self.llm.generate_json(prompt, max_tokens=500, temperature=0.3)
            )
            if isinstance(result, dict):
                result = result.get("checklist", result.get("items", []))
            if not isinstance(result, list):
                return self.generate_chapter_checklist(chapter_number, genre=genre, truth_files=truth_files)

            checklist = []
            for item in result:
                if not isinstance(item, dict):
                    continue
                text = item.get("item", "")
                if not text:
                    continue
                checklist.append({
                    "item": text,
                    "type": item.get("type", "plot"),
                    "priority": item.get("priority", "should"),
                    "status": "pending",
                    "category_label": CHECKLIST_CATEGORIES.get(item.get("type", "plot"), "其他"),
                })

            return checklist if checklist else self.generate_chapter_checklist(
                chapter_number, genre=genre, truth_files=truth_files
            )
        except Exception as e:
            logger.warning(f"AI生成Checklist失败: {e}")
            return self.generate_chapter_checklist(chapter_number, genre=genre, truth_files=truth_files)
