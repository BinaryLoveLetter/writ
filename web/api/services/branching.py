"""
交互式分支叙事系统 — 借鉴Story Weaver和StoryNight

核心功能：
- 每章末尾生成2-3个分支选择
- 隐藏变量追踪（信任/恐惧/好感/势力/知识/声望）
- 三层影响模型（即时/中期/长期）
- 分支合并防止分支爆炸
"""

import asyncio
import json
import logging
import uuid
from typing import Dict, List, Optional

from web.database import fetch_one, execute_query, async_fetch_one, async_fetch_all, async_execute_query

logger = logging.getLogger(__name__)

HIDDEN_VARIABLES_SCHEMA = {
    "trust": {"type": "float", "range": [0, 100], "default": 50, "label": "信任度"},
    "fear": {"type": "float", "range": [0, 100], "default": 0, "label": "恐惧度"},
    "affection": {"type": "float", "range": [0, 100], "default": 50, "label": "好感度"},
    "faction": {"type": "float", "range": [-100, 100], "default": 0, "label": "势力倾向"},
    "knowledge": {"type": "float", "range": [0, 100], "default": 0, "label": "已知信息"},
    "reputation": {"type": "float", "range": [0, 100], "default": 50, "label": "声望"},
}

MAX_ACTIVE_BRANCHES = 5


class BranchingNarrativeSystem:

    def __init__(self, llm_client=None, novel_id: str = ""):
        self.llm = llm_client
        self.novel_id = novel_id

    async def generate_choices(self, chapter_content: str, context: Dict) -> List[Dict]:
        chapter_number = context.get('chapter_number', 1)
        genre = context.get('genre_profile', {}).get('name', '') or context.get('novel', {}).get('genre', '')
        truth_files = context.get('truth_files', {})
        character_matrix = truth_files.get('character_matrix', {})
        characters = character_matrix.get('characters', [])
        char_names = [c.get('name', '') for c in characters[:5] if c.get('name')]

        current_vars = self._get_hidden_variables()
        vars_summary = json.dumps(current_vars, ensure_ascii=False) if current_vars else "初始状态"

        prompt = f"""你是一位互动小说设计师。请为以下章节末尾设计2-3个分支选择。

## 章节内容（第{chapter_number}章，{genre}题材）
{chapter_content[-1500:]}

## 主要角色
{', '.join(char_names)}

## 当前隐藏变量
{vars_summary}

## 设计要求
每个选择应：
1. 有明确的即时效果（场景/对话变化）
2. 影响隐藏变量（信任/恐惧/好感等）
3. 有不同的中期后果（下一章走向不同）
4. 选项之间有真实差异（不是伪选择）

## 输出格式（JSON数组）
[
  {{
    "choice_id": "choice_1",
    "choice_text": "选项描述（第二人称，如'你决定...'）",
    "immediate_effect": "即时效果描述",
    "hidden_variable_changes": {{"trust": 10, "fear": -5}},
    "affected_characters": ["角色名"],
    "medium_term_hint": "中期后果暗示",
    "tone": "勇敢/谨慎/狡猾/仁慈"
  }}
]"""

        try:
            if self.llm:
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, lambda: self.llm.generate_json(prompt=prompt, max_tokens=800, temperature=0.7)
                )
                if isinstance(result, list):
                    for i, choice in enumerate(result):
                        if not choice.get('choice_id'):
                            choice['choice_id'] = f"choice_{i+1}"
                    return result[:3]
        except Exception as e:
            logger.warning(f"分支选择生成失败: {e}")

        return self._fallback_choices(chapter_content, chapter_number)

    def _fallback_choices(self, content: str, chapter_number: int) -> List[Dict]:
        return [
            {
                "choice_id": "choice_brave",
                "choice_text": "你选择正面迎击，不退缩",
                "immediate_effect": "直接面对当前挑战",
                "hidden_variable_changes": {"fear": -10, "reputation": 5},
                "affected_characters": [],
                "medium_term_hint": "可能获得更强力的盟友",
                "tone": "勇敢"
            },
            {
                "choice_id": "choice_cautious",
                "choice_text": "你选择暂时退避，寻找更好的时机",
                "immediate_effect": "避免正面冲突，积蓄力量",
                "hidden_variable_changes": {"trust": -5, "knowledge": 10},
                "affected_characters": [],
                "medium_term_hint": "可能发现隐藏的线索",
                "tone": "谨慎"
            },
            {
                "choice_id": "choice_cunning",
                "choice_text": "你选择暗中布局，从侧面突破",
                "immediate_effect": "迂回策略，出人意料",
                "hidden_variable_changes": {"faction": 5, "affection": -5},
                "affected_characters": [],
                "medium_term_hint": "可能引发意想不到的连锁反应",
                "tone": "狡猾"
            }
        ]

    async def apply_choice(self, chapter_number: int, choice_id: str) -> Dict:
        choices = self._get_stored_choices(chapter_number)
        selected = None
        for c in choices:
            if c.get('choice_id') == choice_id:
                selected = c
                break

        if not selected:
            return {"success": False, "error": f"选择{choice_id}不存在"}

        current_vars = self._get_hidden_variables()
        changes = selected.get('hidden_variable_changes', {})
        for var_name, delta in changes.items():
            if var_name in HIDDEN_VARIABLES_SCHEMA:
                schema = HIDDEN_VARIABLES_SCHEMA[var_name]
                old_val = current_vars.get(var_name, schema['default'])
                new_val = max(schema['range'][0], min(schema['range'][1], old_val + delta))
                current_vars[var_name] = new_val

        self._save_hidden_variables(current_vars)

        self._save_branch_record(chapter_number, choice_id, selected, current_vars)

        return {
            "success": True,
            "applied_choice": selected,
            "updated_variables": current_vars,
            "branch_id": f"ch{chapter_number}_{choice_id}"
        }

    def _get_hidden_variables(self) -> Dict:
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'hidden_variables')
        )
        if row and row.get('content'):
            try:
                return json.loads(row['content'])
            except (json.JSONDecodeError, TypeError):
                pass

        default_vars = {}
        for name, schema in HIDDEN_VARIABLES_SCHEMA.items():
            default_vars[name] = schema['default']
        return default_vars

    def _save_hidden_variables(self, variables: Dict):
        from web.database import execute_query
        content_json = json.dumps(variables, ensure_ascii=False)
        existing = fetch_one(
            "SELECT id FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'hidden_variables')
        )
        if existing:
            execute_query(
                "UPDATE truth_files SET content = ? WHERE novel_id = ? AND file_type = ?",
                (content_json, self.novel_id, 'hidden_variables')
            )
        else:
            execute_query(
                "INSERT INTO truth_files (novel_id, file_type, content) VALUES (?, ?, ?)",
                (self.novel_id, 'hidden_variables', content_json)
            )

    def _get_stored_choices(self, chapter_number: int) -> List[Dict]:
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'branch_choices')
        )
        if row and row.get('content'):
            try:
                all_choices = json.loads(row['content'])
                return all_choices.get(str(chapter_number), [])
            except (json.JSONDecodeError, TypeError):
                pass
        return []

    def _save_branch_record(self, chapter_number: int, choice_id: str,
                             choice_data: Dict, variables: Dict):
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'branch_history')
        )
        if row and row.get('content'):
            try:
                history = json.loads(row['content'])
            except (json.JSONDecodeError, TypeError):
                history = {"records": []}
        else:
            history = {"records": []}

        history["records"].append({
            "chapter": chapter_number,
            "choice_id": choice_id,
            "choice_text": choice_data.get('choice_text', ''),
            "variable_snapshot": dict(variables),
            "immediate_effect": choice_data.get('immediate_effect', '')
        })

        if len(history["records"]) > 100:
            history["records"] = history["records"][-100:]

        content_json = json.dumps(history, ensure_ascii=False)
        existing = fetch_one(
            "SELECT id FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'branch_history')
        )
        if existing:
            execute_query(
                "UPDATE truth_files SET content = ? WHERE novel_id = ? AND file_type = ?",
                (content_json, self.novel_id, 'branch_history')
            )
        else:
            execute_query(
                "INSERT INTO truth_files (novel_id, file_type, content) VALUES (?, ?, ?)",
                (self.novel_id, 'branch_history', content_json)
            )

    async def merge_similar_branches(self) -> Dict:
        vars = self._get_hidden_variables()
        row = await async_fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'branch_history')
        )
        if not row or not row.get('content'):
            return {"merged": 0, "message": "无分支历史"}

        try:
            history = json.loads(row['content'])
        except (json.JSONDecodeError, TypeError):
            return {"merged": 0, "message": "分支历史解析失败"}

        records = history.get('records', [])
        if len(records) <= MAX_ACTIVE_BRANCHES:
            return {"merged": 0, "message": f"分支数({len(records)})未超过上限({MAX_ACTIVE_BRANCHES})"}

        return {"merged": 0, "message": "分支合并功能待完善", "active_branches": len(records)}

    def get_branch_status(self) -> Dict:
        variables = self._get_hidden_variables()
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, 'branch_history')
        )
        records = []
        if row and row.get('content'):
            try:
                history = json.loads(row['content'])
                records = history.get('records', [])
            except (json.JSONDecodeError, TypeError):
                pass

        return {
            "hidden_variables": variables,
            "variable_schemas": {k: {"label": v["label"], "range": v["range"]}
                                 for k, v in HIDDEN_VARIABLES_SCHEMA.items()},
            "total_choices_made": len(records),
            "recent_choices": records[-5:] if records else []
        }
