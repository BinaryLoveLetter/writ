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
