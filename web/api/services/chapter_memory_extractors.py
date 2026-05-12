"""Fallback memory extractors used after chapter saves."""

from __future__ import annotations

import json
import logging

from web.database import execute_query, fetch_all, fetch_one

logger = logging.getLogger(__name__)


def extract_character_states(novel_id: str, chapter_number: int, content: str) -> None:
    """从生成内容中提取角色状态变化并写入记忆。"""
    try:
        characters = fetch_all(
            "SELECT name FROM characters WHERE novel_id = ?", (novel_id,)
        )
        char_names = [ch["name"] for ch in characters if ch.get("name")]

        state_keywords = {
            "受伤": ["受伤", "吐血", "重伤", "断臂", "失明"],
            "突破": ["突破", "进阶", "觉醒", "蜕变", "领悟"],
            "获得": ["获得", "得到", "收获", "入手", "掌握"],
            "失去": ["失去", "丧失", "陨落", "牺牲", "被夺"],
            "关系变化": ["结盟", "背叛", "和解", "反目", "认亲"],
        }

        for name in char_names:
            if name not in content:
                continue
            changes = {}
            for state_type, keywords in state_keywords.items():
                for kw in keywords:
                    if kw in content:
                        idx = content.find(kw)
                        context_start = max(0, idx - 30)
                        context_end = min(len(content), idx + len(kw) + 30)
                        snippet = content[context_start:context_end]
                        if name in content[max(0, idx - 100):idx + 100]:
                            changes[state_type] = snippet
                            break

            if changes:
                memory_key = f"char_state_{name}"
                existing = fetch_one(
                    'SELECT memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = "character_states" AND memory_key = ?',
                    (novel_id, memory_key),
                )
                if existing:
                    old_data = json.loads(existing["memory_data"])
                    old_changes = old_data.get("changes", {})
                    old_changes.update(changes)
                    new_data = {
                        "character_name": name,
                        "last_updated_chapter": chapter_number,
                        "changes": old_changes,
                    }
                else:
                    new_data = {
                        "character_name": name,
                        "last_updated_chapter": chapter_number,
                        "changes": changes,
                    }

                execute_query(
                    'INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, updated_at) VALUES (?, "character_states", ?, ?, CURRENT_TIMESTAMP)',
                    (novel_id, memory_key, json.dumps(new_data, ensure_ascii=False)),
                )
    except Exception as e:
        logger.warning(f"角色状态提取失败: {e}")


def extract_foreshadowing(novel_id: str, chapter_number: int, content: str) -> None:
    """从生成内容中检测可能的伏笔并写入记忆。"""
    try:
        foreshadow_indicators = [
            "神秘",
            "未知",
            "似乎",
            "仿佛",
            "隐约",
            "暗藏",
            "不简单",
            "不寻常",
            "另有隐情",
            "背后",
            "意味深长",
            "若有所思",
            "欲言又止",
        ]

        detected = []
        for indicator in foreshadow_indicators:
            if indicator in content:
                idx = content.find(indicator)
                context_start = max(0, idx - 40)
                context_end = min(len(content), idx + len(indicator) + 40)
                snippet = content[context_start:context_end]
                detected.append(snippet)

        if detected:
            memory_key = f"fs_auto_{chapter_number}"
            fdata = {
                "description": "; ".join(detected[:3]),
                "chapter_planted": chapter_number,
                "importance": "auto_detected",
                "status": "planted",
                "source": "auto_extracted",
            }
            execute_query(
                'INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, updated_at) VALUES (?, "foreshadowing", ?, ?, CURRENT_TIMESTAMP)',
                (novel_id, memory_key, json.dumps(fdata, ensure_ascii=False)),
            )
    except Exception as e:
        logger.warning(f"伏笔自动提取失败: {e}")


def extract_dynamic_character_states(novel_id: str, chapter_number: int, content: str) -> None:
    """M117：从章节内容中提取人物动态状态（目标/位置/情绪/能力/关系变化）"""
    try:
        characters = fetch_all(
            "SELECT id, name FROM characters WHERE novel_id = ?", (novel_id,)
        )
        if not characters:
            return

        location_markers = {
            "到达", "来到", "进入", "返回", "抵达", "离开", "前往",
            "在...", "来到...", "走进...",
        }
        emotion_map = {
            "愤怒": ["愤怒", "怒火", "暴怒", "怒气"],
            "悲伤": ["悲伤", "悲痛", "哭泣", "流泪", "伤心"],
            "恐惧": ["恐惧", "害怕", "惊恐", "畏惧"],
            "平静": ["平静", "冷静", "淡定", "从容"],
            "激动": ["激动", "兴奋", "狂喜", "欣喜"],
            "紧张": ["紧张", "焦虑", "不安", "忐忑"],
            "坚定": ["坚定", "决然", "毅然", "果断"],
            "消沉": ["消沉", "失落", "沮丧", "颓废"],
        }
        ability_keywords = {
            "受伤": ["受伤", "重伤", "负伤", "流血"],
            "突破": ["突破", "进阶", "觉醒", "领悟"],
            "虚弱": ["虚弱", "力竭", "透支", "耗尽"],
            "增强": ["增强", "提升", "进化", "强化"],
        }
        goal_patterns = ["目标是", "想要", "决心", "决定", "计划", "打算"]
        relationship_changes = ["结盟", "背叛", "和解", "反目", "结识", "决裂", "联手", "敌对"]

        for ch in characters:
            name = ch["name"]
            if not name or name not in content:
                continue

            ctx_start = content.find(name)
            ctx_before = content[max(0, ctx_start - 200):ctx_start]
            ctx_after = content[ctx_start:min(len(content), ctx_start + 500)]
            near_context = ctx_before + ctx_after

            location = ""
            for marker in location_markers:
                idx = near_context.find(marker)
                if idx >= 0:
                    end = min(len(near_context), idx + 40)
                    location = near_context[idx:end].replace("\n", " ").strip()[:40]
                    if location:
                        break

            emotional_state = ""
            for emotion, keywords in emotion_map.items():
                for kw in keywords:
                    if kw in near_context:
                        emotional_state = emotion
                        break
                if emotional_state:
                    break

            ability_status = ""
            for status_type, keywords in ability_keywords.items():
                for kw in keywords:
                    if kw in near_context:
                        ability_status = status_type
                        break
                if ability_status:
                    break

            goal = ""
            for pattern in goal_patterns:
                idx = near_context.find(pattern)
                if idx >= 0:
                    end = min(len(near_context), idx + 50)
                    goal = near_context[idx:end].replace("\n", " ").strip()[:50]
                    if goal:
                        break

            rel_changes = ""
            for rel in relationship_changes:
                if rel in near_context:
                    idx = near_context.find(rel)
                    end = min(len(near_context), idx + 30)
                    rel_changes = near_context[idx:end].replace("\n", " ").strip()[:30]
                    break

            if any([location, emotional_state, ability_status, goal, rel_changes]):
                changed = False
                if location:
                    old = fetch_one(
                        'SELECT location FROM character_dynamic_state WHERE character_id = ? ORDER BY id DESC LIMIT 1',
                        (ch["id"],)
                    )
                    if not old or old.get("location") != location:
                        changed = True
                if emotional_state and not changed:
                    old = fetch_one(
                        'SELECT emotional_state FROM character_dynamic_state WHERE character_id = ? ORDER BY id DESC LIMIT 1',
                        (ch["id"],)
                    )
                    if not old or old.get("emotional_state") != emotional_state:
                        changed = True

                if changed or (not fetch_one(
                    'SELECT id FROM character_dynamic_state WHERE character_id = ?',
                    (ch["id"],)
                )):
                    execute_query(
                        """INSERT INTO character_dynamic_state
                           (novel_id, character_id, character_name, chapter_number,
                            current_goal, location, emotional_state, ability_status,
                            relationship_changes, source)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'auto_extracted')""",
                        (novel_id, ch["id"], name, chapter_number,
                         goal, location, emotional_state, ability_status, rel_changes)
                    )
    except Exception as e:
        logger.warning(f"人物动态状态提取失败: {e}")
