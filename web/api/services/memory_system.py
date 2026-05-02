"""
小说记忆系统 - HEMA+ Truth 架构
融合 InkoS Truth Files + LightMem 三阶段认知 + CMA 持续演化

三层记忆：
1. Compact Memory - 全局叙事线（一句话摘要）
2. Truth Files - 7个结构化事实文件（唯一事实来源）
3. Episodic Memory - 分层情节记忆（近期+中期+远期+向量检索）
"""
import json
import logging
from typing import Optional, Dict, Any

from web.database import fetch_one, fetch_all, execute_query

logger = logging.getLogger(__name__)

TRUTH_FILE_TYPES = [
    'world_state',
    'character_matrix',
    'pending_hooks',
    'resource_ledger',
    'subplot_board',
    'emotional_arcs',
    'main_promise',
]

HOOK_STATUS_PLANTED = 'planted'
HOOK_STATUS_ACTIVE = 'active'
HOOK_STATUS_RESOLVED = 'resolved'
HOOK_STATUS_ABANDONED = 'abandoned'

HOOK_URGENCY_NOTE = '注意'
HOOK_URGENCY_URGENT = '紧急'
HOOK_URGENCY_MUST = '必须回收'


class NovelMemorySystem:
    """小说记忆系统"""

    def __init__(self, novel_id: str):
        self.novel_id = novel_id
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            from llm_client import LLMClient
            self._llm = LLMClient()
        return self._llm

    # ================================================================
    # Compact Memory
    # ================================================================

    def get_compact_memory(self) -> str:
        row = fetch_one(
            "SELECT content FROM compact_memory WHERE novel_id = ? ORDER BY chapter_number DESC LIMIT 1",
            (self.novel_id,)
        )
        return row['content'] if row else ""

    async def update_compact_memory(self, chapter_number: int, chapter_content: str):
        current = self.get_compact_memory()
        preview = chapter_content[:600] if len(chapter_content) > 600 else chapter_content

        prompt = f"""以下是一部小说的全局叙事线摘要，以及最新一章的内容。
请更新叙事线摘要，确保包含最新进展，保持在一两句话以内。
只保留核心主线，忽略支线细节。

当前叙事线：{current or '（暂无）'}
最新章节（第{chapter_number}章）：{preview}

更新后的叙事线："""

        try:
            new_compact = self.llm.generate_text(prompt, max_tokens=200, temperature=0.3)
            new_compact = new_compact.strip().strip('"').strip("'")
            execute_query(
                "INSERT INTO compact_memory (novel_id, content, chapter_number) VALUES (?, ?, ?)",
                (self.novel_id, new_compact, chapter_number)
            )
            logger.info(f"Compact Memory 已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"Compact Memory 更新失败: {e}")

    # ================================================================
    # Truth Files
    # ================================================================

    def get_truth_file(self, file_type: str) -> dict:
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, file_type)
        )
        if row:
            try:
                return json.loads(row['content'])
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}

    def get_all_truth_files(self) -> Dict[str, dict]:
        rows = fetch_all(
            "SELECT file_type, content FROM truth_files WHERE novel_id = ?",
            (self.novel_id,)
        )
        result = {}
        for row in rows:
            try:
                result[row['file_type']] = json.loads(row['content'])
            except (json.JSONDecodeError, TypeError):
                result[row['file_type']] = {}
        return result

    def _save_truth_file(self, file_type: str, content: dict, chapter_number: int, delta_desc: str = ""):
        content_json = json.dumps(content, ensure_ascii=False)
        existing = fetch_one(
            "SELECT id, delta_log FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, file_type)
        )
        if existing:
            try:
                delta_log = json.loads(existing['delta_log']) if existing['delta_log'] else []
            except (json.JSONDecodeError, TypeError):
                delta_log = []
            delta_log.append({"chapter": chapter_number, "desc": delta_desc})
            if len(delta_log) > 50:
                delta_log = delta_log[-50:]
            execute_query(
                "UPDATE truth_files SET content = ?, delta_log = ?, chapter_number = ?, updated_at = CURRENT_TIMESTAMP WHERE novel_id = ? AND file_type = ?",
                (content_json, json.dumps(delta_log, ensure_ascii=False), chapter_number, self.novel_id, file_type)
            )
        else:
            execute_query(
                "INSERT INTO truth_files (novel_id, file_type, content, delta_log, chapter_number) VALUES (?, ?, ?, ?, ?)",
                (self.novel_id, file_type, content_json, json.dumps([{"chapter": chapter_number, "desc": delta_desc}], ensure_ascii=False), chapter_number)
            )

    async def init_truth_files(self, novel_data: dict, characters: list, outline: str = ""):
        existing = self.get_all_truth_files()
        if existing:
            logger.info(f"Truth Files 已存在，跳过初始化")
            return

        world_setting = novel_data.get('world_setting', '') or ''
        genre = novel_data.get('genre', '') or ''

        world_state = {
            "power_system": "",
            "current_power_ceiling": "",
            "major_factions": [],
            "core_rules": [],
            "new_rules_added": []
        }
        if world_setting:
            world_state["core_rules"].append(world_setting[:200])

        character_matrix = {"characters": [], "encounter_matrix": {}}
        for c in characters:
            character_matrix["characters"].append({
                "name": c.get('name', ''),
                "role": c.get('role', c.get('type', '')),
                "current_power": c.get('power_level', ''),
                "location": "",
                "key_relationships": {},
                "knowledge_boundary": [],
                "speech_samples": [],
                "emotional_state": "",
                "recent_changes": ""
            })

        pending_hooks = {"hooks": [], "resolved": []}

        resource_ledger = {"items": [], "money": {}, "consumables_tracking": True}

        subplot_board = {"subplots": []}

        emotional_arcs = {"arcs": []}

        main_promise = {
            "opening_promise": "",
            "current_stage": "",
            "stage_goals": [],
            "end_goal": "",
            "deviation_warning": None,
            "last_check_chapter": 0
        }

        self._save_truth_file('world_state', world_state, 0, "初始化")
        self._save_truth_file('character_matrix', character_matrix, 0, "初始化")
        self._save_truth_file('pending_hooks', pending_hooks, 0, "初始化")
        self._save_truth_file('resource_ledger', resource_ledger, 0, "初始化")
        self._save_truth_file('subplot_board', subplot_board, 0, "初始化")
        self._save_truth_file('emotional_arcs', emotional_arcs, 0, "初始化")
        self._save_truth_file('main_promise', main_promise, 0, "初始化")

        logger.info(f"Truth Files 初始化完成（7个文件）")

    async def update_world_state(self, chapter_number: int, chapter_content: str):
        if chapter_number % 10 != 0:
            return
        current = self.get_truth_file('world_state')
        preview = chapter_content[:800]

        prompt = f"""以下是小说的世界状态记录，以及最新章节的内容。
请提取新出现的世界观设定（如新的境界、势力、规则等），更新世界状态。
只输出需要更新的JSON，格式与原结构一致。

当前世界状态：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整世界状态JSON："""

        try:
            result = self.llm.generate_json(prompt, max_tokens=500, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('world_state', result, chapter_number, f"第{chapter_number}章更新")
                logger.info(f"世界状态已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"世界状态更新失败: {e}")

    async def update_character_matrix(self, chapter_number: int, chapter_content: str):
        if chapter_number % 5 != 0:
            return
        current = self.get_truth_file('character_matrix')
        preview = chapter_content[:1000]

        prompt = f"""以下是小说的角色矩阵，以及最新章节的内容。
请更新角色的状态变化（实力、位置、关系、情感、近期变化）。
同时从内容中提取每个角色2-3句代表性对话作为speech_samples（保留最近3句）。
只输出需要更新的JSON，格式与原结构一致。

当前角色矩阵：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整角色矩阵JSON："""

        try:
            result = self.llm.generate_json(prompt, max_tokens=800, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('character_matrix', result, chapter_number, f"第{chapter_number}章更新")
                logger.info(f"角色矩阵已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"角色矩阵更新失败: {e}")

    def update_pending_hooks(self, chapter_number: int, chapter_content: str):
        current = self.get_truth_file('pending_hooks')
        hooks = current.get('hooks', [])
        resolved = current.get('resolved', [])

        foreshadow_keywords = ['伏笔', '暗示', '秘密', '谜团', '悬念', '承诺', '誓言', '预言',
                               '遗言', '线索', '隐藏', '暗中', '未知', '神秘', '暗藏', '埋下',
                               '约定', '宿命', '命运', '诅咒', '禁忌', '传说']

        new_hooks = []
        for kw in foreshadow_keywords:
            idx = chapter_content.find(kw)
            if idx >= 0:
                start = max(0, idx - 20)
                end = min(len(chapter_content), idx + 50)
                snippet = chapter_content[start:end].replace('\n', ' ')
                desc = f"[第{chapter_number}章] {snippet}"
                already_exists = any(h.get('description', '').find(snippet[:20]) >= 0 for h in hooks)
                if not already_exists:
                    new_hooks.append({
                        "id": f"h{chapter_number}_{len(hooks) + len(new_hooks)}",
                        "description": desc,
                        "planted_chapter": chapter_number,
                        "status": HOOK_STATUS_PLANTED,
                        "urgency": HOOK_URGENCY_NOTE,
                        "related_characters": [],
                        "suggested_resolution": "",
                        "deadline_chapter": chapter_number + 30
                    })

        updated_hooks = []
        for h in hooks:
            if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE):
                planted = h.get('planted_chapter', 0)
                age = chapter_number - planted
                if age > 20:
                    h['status'] = HOOK_STATUS_ABANDONED
                    resolved.append({"id": h.get('id'), "description": h.get('description', ''), "resolved_chapter": chapter_number, "resolution": "超时放弃"})
                    continue
                elif age > 10:
                    h['urgency'] = HOOK_URGENCY_MUST
                    h['status'] = HOOK_STATUS_ACTIVE
                elif age > 5:
                    h['urgency'] = HOOK_URGENCY_URGENT
                    h['status'] = HOOK_STATUS_ACTIVE

                desc_text = h.get('description', '')
                keywords_in_desc = [kw for kw in foreshadow_keywords if kw in chapter_content and kw in desc_text]
                if keywords_in_desc and age >= 3:
                    h['status'] = HOOK_STATUS_RESOLVED
                    resolved.append({"id": h.get('id'), "description": desc_text, "resolved_chapter": chapter_number, "resolution": "关键词匹配自动回收"})
                    continue

            updated_hooks.append(h)

        updated_hooks.extend(new_hooks)

        active_hooks = [h for h in updated_hooks if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
        active_hooks.sort(key=lambda h: (
            0 if h.get('urgency') == HOOK_URGENCY_MUST else (1 if h.get('urgency') == HOOK_URGENCY_URGENT else 2),
            -h.get('planted_chapter', 0)
        ))
        other_hooks = [h for h in updated_hooks if h.get('status') not in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
        final_hooks = active_hooks[:15] + other_hooks

        current['hooks'] = final_hooks
        current['resolved'] = resolved[-30:]
        self._save_truth_file('pending_hooks', current, chapter_number, f"第{chapter_number}章更新伏笔")
        logger.info(f"伏笔钩子已更新（第{chapter_number}章），活跃: {len(active_hooks[:15])}，新增: {len(new_hooks)}")

    def update_resource_ledger(self, chapter_number: int, chapter_content: str):
        current = self.get_truth_file('resource_ledger')
        items = current.get('items', [])

        acquire_patterns = ['获得', '得到', '拿到', '捡到', '收获', '奖励', '赠予', '赏赐', '找到', '炼制']
        consume_patterns = ['使用', '消耗', '吃下', '喝下', '用掉', '消耗掉', '失去', '丢弃', '毁坏', '送出']

        for pattern in acquire_patterns:
            idx = chapter_content.find(pattern)
            while idx >= 0:
                start = max(0, idx - 10)
                end = min(len(chapter_content), idx + 30)
                snippet = chapter_content[start:end].replace('\n', ' ')
                already = any(it.get('acquired_context', '').find(snippet[:15]) >= 0 for it in items)
                if not already:
                    items.append({
                        "name": snippet,
                        "owner": "",
                        "acquired_chapter": chapter_number,
                        "acquired_context": snippet,
                        "status": "持有",
                        "consumed": 0
                    })
                idx = chapter_content.find(pattern, idx + 1)

        for pattern in consume_patterns:
            idx = chapter_content.find(pattern)
            while idx >= 0:
                start = max(0, idx - 10)
                end = min(len(chapter_content), idx + 30)
                snippet = chapter_content[start:end].replace('\n', ' ')
                for it in items:
                    if it.get('status') == '持有' and it.get('name', ''):
                        item_name = it['name']
                        if any(c in snippet for c in item_name[:3] if c.strip()):
                            it['consumed'] = it.get('consumed', 0) + 1
                            if it.get('consumed', 0) >= 1 and '丹' in item_name:
                                it['status'] = '已消耗'
                idx = chapter_content.find(pattern, idx + 1)

        current['items'] = items[-50:]
        self._save_truth_file('resource_ledger', current, chapter_number, f"第{chapter_number}章更新资源")

    async def update_subplot_board(self, chapter_number: int, chapter_content: str):
        current = self.get_truth_file('subplot_board')
        subplots = current.get('subplots', [])

        if not subplots and chapter_number <= 3:
            current['subplots'] = []
            self._save_truth_file('subplot_board', current, chapter_number, "初始化")
            return

        if chapter_number % 3 != 0:
            return

        active_subplots = [s for s in subplots if s.get('status') != 'completed']
        if not active_subplots and chapter_number < 10:
            return

        preview = chapter_content[:600]
        prompt = f"""以下是小说的副线进度板，以及最新章节的内容。
请更新副线的状态和进展。如果没有明确的新副线，保持原样。
只输出需要更新的JSON。

当前副线进度：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整副线进度JSON："""

        try:
            result = self.llm.generate_json(prompt, max_tokens=400, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('subplot_board', result, chapter_number, f"第{chapter_number}章更新")
        except Exception as e:
            logger.warning(f"副线进度更新失败: {e}")

    async def update_emotional_arcs(self, chapter_number: int, chapter_content: str):
        if chapter_number % 5 != 0:
            return
        current = self.get_truth_file('emotional_arcs')
        preview = chapter_content[:800]

        prompt = f"""以下是小说的情感弧记录，以及最新章节的内容。
请更新每个角色的情感状态和成长曲线，添加关键转折点。
只输出需要更新的JSON。

当前情感弧：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整情感弧JSON："""

        try:
            result = self.llm.generate_json(prompt, max_tokens=500, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('emotional_arcs', result, chapter_number, f"第{chapter_number}章更新")
        except Exception as e:
            logger.warning(f"情感弧更新失败: {e}")

    async def check_main_promise(self, chapter_number: int, chapter_content: str):
        if chapter_number % 20 != 0:
            return
        current = self.get_truth_file('main_promise')
        preview = chapter_content[:800]

        prompt = f"""以下是小说的主线承诺记录，以及最新章节的内容。
请检查当前剧情是否偏离了开局承诺，更新阶段目标和当前进展。
如果偏离超过5章，在deviation_warning中说明偏离情况。
只输出需要更新的JSON。

当前主线承诺：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整主线承诺JSON："""

        try:
            result = self.llm.generate_json(prompt, max_tokens=400, temperature=0.2)
            if isinstance(result, dict):
                result['last_check_chapter'] = chapter_number
                self._save_truth_file('main_promise', result, chapter_number, f"第{chapter_number}章检查")
                logger.info(f"主线承诺已检查（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"主线承诺检查失败: {e}")

    # ================================================================
    # Episodic Memory
    # ================================================================

    def get_episodic_memory(self, current_chapter: int) -> dict:
        recent_chapters = []
        rows = fetch_all(
            "SELECT memory_key, memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = 'episodic_recent' ORDER BY chapter_start DESC LIMIT 3",
            (self.novel_id,)
        )
        for row in reversed(rows):
            recent_chapters.append(row['memory_data'])

        mid_rows = fetch_all(
            "SELECT memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = 'episodic_mid' AND chapter_end <= ? ORDER BY chapter_start DESC LIMIT 5",
            (self.novel_id, current_chapter)
        )
        mid_summaries = [row['memory_data'] for row in reversed(mid_rows)]

        volume_rows = fetch_all(
            "SELECT summary FROM volumes WHERE novel_id = ? AND end_chapter < ? AND summary IS NOT NULL AND summary != '' ORDER BY volume_number",
            (self.novel_id, current_chapter)
        )
        far_summaries = [row['summary'] for row in volume_rows]

        return {
            "recent": "\n\n".join(recent_chapters) if recent_chapters else "",
            "mid": "\n\n".join(mid_summaries) if mid_summaries else "",
            "far": "\n\n".join(far_summaries) if far_summaries else ""
        }

    async def update_episodic_memory(self, chapter_number: int, chapter_content: str):
        preview = chapter_content[:1500] if len(chapter_content) > 1500 else chapter_content

        prompt = f"""请为以下章节内容生成一份500字以内的详细摘要，包含：
1. 本章核心事件
2. 出场角色及行为
3. 关键对话要点
4. 状态变化（实力、关系、物品等）
5. 章末钩子/悬念

章节内容（第{chapter_number}章）：
{preview}

摘要："""

        try:
            summary = self.llm.generate_text(prompt, max_tokens=400, temperature=0.3)
            summary = summary.strip()

            execute_query(
                "INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, chapter_start, chapter_end, priority, heat) VALUES (?, 'episodic_recent', ?, ?, ?, ?, 1, 1)",
                (self.novel_id, f"ch{chapter_number}", summary, chapter_number, chapter_number)
            )
            logger.info(f"近期情节记忆已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"近期情节记忆更新失败: {e}")

    async def consolidate_episodic_mid(self, chapter_number: int):
        if chapter_number % 5 != 0:
            return

        start_ch = max(1, chapter_number - 4)
        rows = fetch_all(
            "SELECT memory_key, memory_data FROM novel_memory WHERE novel_id = ? AND memory_type = 'episodic_recent' AND chapter_start >= ? AND chapter_start <= ? ORDER BY chapter_start",
            (self.novel_id, start_ch, chapter_number)
        )

        if len(rows) < 3:
            return

        recent_summaries = "\n\n".join([r['memory_data'] for r in rows])

        prompt = f"""请将以下5章的摘要合并为一份300字以内的中期摘要，保留核心事件和关键变化：

{recent_summaries}

合并后的中期摘要："""

        try:
            mid_summary = self.llm.generate_text(prompt, max_tokens=300, temperature=0.2)
            mid_summary = mid_summary.strip()

            execute_query(
                "INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, chapter_start, chapter_end, priority, heat) VALUES (?, 'episodic_mid', ?, ?, ?, ?, 0, 0)",
                (self.novel_id, f"mid_{start_ch}_{chapter_number}", mid_summary, start_ch, chapter_number)
            )
            logger.info(f"中期情节记忆已合并（第{start_ch}-{chapter_number}章）")
        except Exception as e:
            logger.warning(f"中期情节记忆合并失败: {e}")

    # ================================================================
    # 记忆更新流水线
    # ================================================================

    async def post_chapter_update(self, chapter_number: int, chapter_content: str):
        logger.info(f"开始记忆更新流水线（第{chapter_number}章）...")

        truth_existing = self.get_all_truth_files()
        if not truth_existing:
            novel = fetch_one("SELECT * FROM novels WHERE id = ?", (self.novel_id,))
            characters = fetch_all("SELECT * FROM characters WHERE novel_id = ?", (self.novel_id,))
            await self.init_truth_files(dict(novel) if novel else {}, [dict(c) for c in characters])

        await self.update_compact_memory(chapter_number, chapter_content)
        await self.update_episodic_memory(chapter_number, chapter_content)
        self.update_pending_hooks(chapter_number, chapter_content)
        self.update_resource_ledger(chapter_number, chapter_content)
        await self.update_subplot_board(chapter_number, chapter_content)
        await self.update_character_matrix(chapter_number, chapter_content)
        await self.update_emotional_arcs(chapter_number, chapter_content)
        await self.update_world_state(chapter_number, chapter_content)
        await self.check_main_promise(chapter_number, chapter_content)
        await self.consolidate_episodic_mid(chapter_number)

        logger.info(f"记忆更新流水线完成（第{chapter_number}章）")

    # ================================================================
    # 上下文构建
    # ================================================================

    async def build_context(self, chapter_number: int) -> dict:
        compact = self.get_compact_memory()
        truth_files = self.get_all_truth_files()
        episodic = self.get_episodic_memory(chapter_number)

        vector_recall = ""
        try:
            from web.api.services.vector_search import search_references
            novel = fetch_one("SELECT genre, reference_ids FROM novels WHERE id = ?", (self.novel_id,))
            if novel:
                query_text = f"第{chapter_number}章"
                outline = fetch_one(
                    "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                    (self.novel_id, chapter_number)
                )
                if outline and outline.get('outline'):
                    query_text = outline['outline'][:200]
                results = search_references(query_text, limit=3)
                if results:
                    vector_recall = "\n\n".join([r.get('content', r.get('preview', ''))[:300] for r in results[:3]])
        except Exception:
            pass

        return {
            "compact": compact,
            "truth_files": truth_files,
            "episodic": episodic,
            "vector_recall": vector_recall
        }

    # ================================================================
    # 格式化方法（供Prompt组装使用）
    # ================================================================

    @staticmethod
    def format_compact_for_prompt(compact: str) -> str:
        if not compact:
            return ""
        return f"**叙事主线**：{compact}"

    @staticmethod
    def format_truth_files_for_prompt(truth_files: dict) -> dict:
        result = {}

        cm = truth_files.get('character_matrix', {})
        chars = cm.get('characters', [])
        if chars:
            lines = []
            for c in chars[:8]:
                name = c.get('name', '')
                power = c.get('current_power', '')
                loc = c.get('location', '')
                emotion = c.get('emotional_state', '')
                speech = c.get('speech_samples', [])
                parts = [f"- {name}"]
                if power:
                    parts.append(f"实力:{power}")
                if loc:
                    parts.append(f"位置:{loc}")
                if emotion:
                    parts.append(f"情绪:{emotion}")
                if speech:
                    parts.append(f"语言风格:{' / '.join(speech[:2])}")
                lines.append(' | '.join(parts))
            result['characters_info'] = '\n'.join(lines)
        else:
            result['characters_info'] = ""

        ph = truth_files.get('pending_hooks', {})
        hooks = ph.get('hooks', [])
        active_hooks = [h for h in hooks if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
        if active_hooks:
            lines = []
            for h in active_hooks[:10]:
                urgency = h.get('urgency', '')
                desc = h.get('description', '')
                lines.append(f"[{urgency}] {desc}")
            result['foreshadowing_reminder'] = '\n'.join(lines)
        else:
            result['foreshadowing_reminder'] = ""

        rl = truth_files.get('resource_ledger', {})
        items = rl.get('items', [])
        held_items = [it for it in items if it.get('status') == '持有']
        if held_items:
            lines = [f"- {it.get('name', '未知物品')}（第{it.get('acquired_chapter', '?')}章获得）" for it in held_items[:15]]
            result['resource_constraints'] = "**当前持有物品**：\n" + '\n'.join(lines)
        else:
            result['resource_constraints'] = ""

        ea = truth_files.get('emotional_arcs', {})
        arcs = ea.get('arcs', [])
        if arcs:
            lines = []
            for a in arcs[:5]:
                name = a.get('character', '')
                emotion = a.get('current_emotion', '')
                if name and emotion:
                    lines.append(f"- {name}：{emotion}")
            result['emotional_direction'] = "**角色情感方向**：\n" + '\n'.join(lines) if lines else ""
        else:
            result['emotional_direction'] = ""

        mp = truth_files.get('main_promise', {})
        promise_lines = []
        if mp.get('opening_promise'):
            promise_lines.append(f"开局承诺：{mp['opening_promise']}")
        if mp.get('current_stage'):
            promise_lines.append(f"当前进展：{mp['current_stage']}")
        if mp.get('deviation_warning'):
            promise_lines.append(f"⚠️偏离警告：{mp['deviation_warning']}")
        result['main_promise_check'] = '\n'.join(promise_lines) if promise_lines else ""

        ws = truth_files.get('world_state', {})
        if ws:
            lines = []
            if ws.get('power_system'):
                lines.append(f"境界体系：{ws['power_system']}")
            if ws.get('major_factions'):
                lines.append(f"主要势力：{', '.join(ws['major_factions'][:5])}")
            if ws.get('core_rules'):
                lines.append(f"核心规则：{'; '.join(ws['core_rules'][:3])}")
            result['world_setting_enhanced'] = '\n'.join(lines) if lines else ""
        else:
            result['world_setting_enhanced'] = ""

        return result
