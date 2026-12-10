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

from web.database import fetch_one, fetch_all, execute_query, async_fetch_one, async_fetch_all, async_execute_query
from web.api.services.reference_policy import resolve_reference_mode

logger = logging.getLogger(__name__)

TRUTH_FILE_TYPES = [
    'world_state',
    'character_matrix',
    'pending_hooks',
    'resource_ledger',
    'subplot_board',
    'emotional_arcs',
    'main_promise',
    'emotional_trajectory',
    'lorebook',
    'revision_memory',
]

HOOK_STATUS_PLANTED = 'planted'
HOOK_STATUS_ACTIVE = 'active'
HOOK_STATUS_RESOLVED = 'resolved'
HOOK_STATUS_ABANDONED = 'abandoned'

HOOK_URGENCY_NOTE = '注意'
HOOK_URGENCY_URGENT = '紧急'
HOOK_URGENCY_MUST = '必须回收'

BUDGET_ALLOCATION = {
    'system_prompt': 0.08,
    'characters_info': 0.12,
    'foreshadowing_reminder': 0.05,
    'resource_constraints': 0.03,
    'emotional_direction': 0.02,
    'main_promise_check': 0.02,
    'world_setting_enhanced': 0.05,
    'compact_memory': 0.08,
    'previous_summary': 0.15,
    'outline_and_draft': 0.10,
    'output_reserve': 0.30,
}

BUDGET_PRIORITY = [
    'system_prompt',
    'outline_and_draft',
    'foreshadowing_reminder',
    'main_promise_check',
    'characters_info',
    'world_setting_enhanced',
    'compact_memory',
    'previous_summary',
    'emotional_direction',
    'resource_constraints',
]


class TokenBudgetManager:

    def __init__(self, total_budget: int = 128000):
        self.total_budget = total_budget
        self.input_budget = int(total_budget * 0.70)
        self.output_budget = int(total_budget * 0.30)
        self._spent = {}

    def _estimate_tokens(self, text: str) -> int:
        if not text:
            return 0
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        return int(chinese_chars * 1.7 + other_chars * 0.25)

    def get_budget(self, category: str) -> int:
        ratio = BUDGET_ALLOCATION.get(category, 0.02)
        return int(self.input_budget * ratio)

    def allocate(self, category: str, text: str) -> str:
        budget = self.get_budget(category)
        spent = self._estimate_tokens(text)
        self._spent[category] = spent

        if spent <= budget:
            return text

        ratio = budget / spent
        target_chars = int(len(text) * ratio)
        truncated = text[:target_chars]
        last_nl = truncated.rfind('\n')
        if last_nl > target_chars * 0.7:
            truncated = truncated[:last_nl]
        return truncated + '\n...（已截断）'

    def get_report(self) -> dict:
        total_spent = sum(self._spent.values())
        return {
            'total_budget': self.total_budget,
            'input_budget': self.input_budget,
            'output_budget': self.output_budget,
            'total_spent': total_spent,
            'remaining': self.input_budget - total_spent,
            'categories': dict(self._spent),
        }


class NovelMemorySystem:
    """小说记忆系统"""

    def __init__(self, novel_id: str):
        self.novel_id = novel_id
        self._llm = None
        self._truth_cache: Dict[str, dict] = {}
        self._cache_valid = False

    def invalidate_cache(self):
        self._truth_cache.clear()
        self._cache_valid = False

    @property
    def llm(self):
        if self._llm is None:
            from llm_client import get_router
            router = get_router()
            self._llm = router.get_client("monitoring")
        return self._llm

    async def _llm_generate_text(self, prompt, **kwargs):
        return await self.llm.async_generate_text(prompt, **kwargs)

    async def _llm_generate_json(self, prompt, **kwargs):
        return await self.llm.async_generate_json(prompt, **kwargs)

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
            new_compact = await self._llm_generate_text(prompt, max_tokens=200, temperature=0.3)
            new_compact = new_compact.strip().strip('"').strip("'")
            await async_execute_query(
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
        if self._cache_valid and file_type in self._truth_cache:
            return self._truth_cache[file_type]
        row = fetch_one(
            "SELECT content FROM truth_files WHERE novel_id = ? AND file_type = ?",
            (self.novel_id, file_type)
        )
        if row:
            try:
                result = json.loads(row['content'])
            except (json.JSONDecodeError, TypeError):
                result = {}
        else:
            result = {}
        self._truth_cache[file_type] = result
        return result

    def get_all_truth_files(self) -> Dict[str, dict]:
        if self._cache_valid and self._truth_cache:
            return dict(self._truth_cache)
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
        self._truth_cache = result
        self._cache_valid = True
        return result

    def _save_truth_file(self, file_type: str, content: dict, chapter_number: int, delta_desc: str = ""):
        self._truth_cache[file_type] = content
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
                "gender": c.get('gender', ''),  # 纪实模式男女对半采样支撑，网文角色为空不影响
                "current_power": c.get('power_level', ''),
                "location": "",
                "key_relationships": {},
                "knowledge_boundary": [],
                "speech_samples": [],
                "emotional_state": "",
                "recent_changes": "",
                "location_timeline": [],
                "knowledge_timeline": []
            })

        pending_hooks = {"hooks": [], "resolved": []}

        resource_ledger = {"items": [], "money": {}, "consumables_tracking": True}

        subplot_board = {"subplots": [], "event_relations": []}

        emotional_arcs = {"arcs": []}

        main_promise = {
            "opening_promise": "",
            "current_stage": "",
            "stage_goals": [],
            "end_goal": "",
            "deviation_warning": None,
            "last_check_chapter": 0
        }

        emotional_trajectory = {
            "current_tone": "",
            "tone_history": [],
            "emotional_arc": {
                "current_phase": "",
                "trend": "",
                "climax_chapter": 0
            },
            "pacing_score": 5.0,
            "tension_level": 5
        }

        lorebook = {"entries": []}

        revision_memory = {"revisions": []}

        self._save_truth_file('world_state', world_state, 0, "初始化")
        self._save_truth_file('character_matrix', character_matrix, 0, "初始化")
        self._save_truth_file('pending_hooks', pending_hooks, 0, "初始化")
        self._save_truth_file('resource_ledger', resource_ledger, 0, "初始化")
        self._save_truth_file('subplot_board', subplot_board, 0, "初始化")
        self._save_truth_file('emotional_arcs', emotional_arcs, 0, "初始化")
        self._save_truth_file('main_promise', main_promise, 0, "初始化")
        self._save_truth_file('emotional_trajectory', emotional_trajectory, 0, "初始化")
        self._save_truth_file('lorebook', lorebook, 0, "初始化")
        self._save_truth_file('revision_memory', revision_memory, 0, "初始化")

        logger.info(f"Truth Files 初始化完成（10个文件）")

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
            result = await self._llm_generate_json(prompt, max_tokens=500, temperature=0.2)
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

重要：请同时更新encounter_matrix（角色间互动记录）。
encounter_matrix的key格式为"角色A-角色B"，每个条目包含：
- relationship_trend: 关系趋势（如"敌对→合作"、"师徒→盟友"）
- last_met_chapter: 最近一次互动的章节号
- key_event: 两人之间最近的关键事件（10字以内）

只输出需要更新的JSON，格式与原结构一致。

当前角色矩阵：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的完整角色矩阵JSON："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=1000, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('character_matrix', result, chapter_number, f"第{chapter_number}章更新")
                logger.info(f"角色矩阵已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"角色矩阵更新失败: {e}")

    async def update_pending_hooks(self, chapter_number: int, chapter_content: str):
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
                start = max(0, idx - 30)
                end = min(len(chapter_content), idx + 80)
                snippet = chapter_content[start:end].replace('\n', ' ')
                desc_prefix = f"[第{chapter_number}章]"
                already_exists = any(h.get('seed_excerpt', '').find(snippet[:25]) >= 0 for h in hooks)
                if not already_exists:
                    seed_excerpt = snippet
                    if len(seed_excerpt) > 100:
                        seed_excerpt = seed_excerpt[:100]
                    new_hooks.append({
                        "id": f"h{chapter_number}_{len(hooks) + len(new_hooks)}",
                        "description": f"{desc_prefix} {kw}相关伏笔",
                        "seed_excerpt": seed_excerpt,
                        "planted_chapter": chapter_number,
                        "status": HOOK_STATUS_PLANTED,
                        "urgency": HOOK_URGENCY_NOTE,
                        "related_characters": [],
                        "emotional_valence": "",
                        "narrative_significance": "",
                        "involved_objects": [],
                        "suggested_resolution": "",
                        "payoff_chapter_range": [chapter_number + 5, chapter_number + 30],
                        "semantic_tags": [kw]
                    })

        updated_hooks = []
        for h in hooks:
            if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE):
                planted = h.get('planted_chapter', 0)
                age = chapter_number - planted
                payoff_range = h.get('payoff_chapter_range', [planted + 5, planted + 30])
                
                if age > 20 or chapter_number > payoff_range[1] + 5:
                    h['status'] = HOOK_STATUS_ABANDONED
                    resolved.append({
                        "id": h.get('id'),
                        "description": h.get('description', ''),
                        "seed_excerpt": h.get('seed_excerpt', ''),
                        "resolved_chapter": chapter_number,
                        "resolution": "超时放弃"
                    })
                    continue
                elif age > 10 or chapter_number >= payoff_range[1]:
                    h['urgency'] = HOOK_URGENCY_MUST
                    h['status'] = HOOK_STATUS_ACTIVE
                elif age > 5 or chapter_number >= payoff_range[0]:
                    h['urgency'] = HOOK_URGENCY_URGENT
                    h['status'] = HOOK_STATUS_ACTIVE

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

        await self._ai_detect_hooks(chapter_number, chapter_content)
        await self._ai_check_hook_resolution(chapter_number, chapter_content)

    async def _ai_detect_hooks(self, chapter_number: int, chapter_content: str):
        if chapter_number % 5 != 0:
            return

        current = self.get_truth_file('pending_hooks')
        hooks = current.get('hooks', [])

        preview = chapter_content[:1500] if len(chapter_content) > 1500 else chapter_content

        prompt = f"""请分析以下章节内容，提取其中埋设的伏笔或悬念。
对每个伏笔，请提供：
1. description: 简短描述（10字以内）
2. seed_excerpt: 原文中的关键句子（保留原文措辞，不超过80字）
3. emotional_valence: 情感效价（如"神秘+期待"、"震惊+恐惧"）
4. narrative_significance: 叙事意义（如"开启暗线"、"暗示身份"）
5. semantic_tags: 语义标签（2-3个关键词）
6. payoff_range: 预期回收的章节范围 [最早, 最晚]（相对于当前第{chapter_number}章，最早5章后，最晚30章后）

只返回JSON数组，不要其他内容。如果没有发现伏笔，返回空数组。

章节内容（第{chapter_number}章）：
{preview}

伏笔列表："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=500, temperature=0.2)
            if not isinstance(result, list):
                result = result.get('hooks', result.get('foreshadowing', [])) if isinstance(result, dict) else []

            existing_ids = {h.get('id') for h in hooks}
            new_count = 0
            for i, item in enumerate(result):
                if not isinstance(item, dict):
                    continue
                seed = item.get('seed_excerpt', '')
                if not seed:
                    continue
                already_exists = any(
                    h.get('seed_excerpt', '').find(seed[:20]) >= 0
                    for h in hooks
                )
                if already_exists:
                    continue

                payoff_range = item.get('payoff_range', [5, 30])
                if not isinstance(payoff_range, list) or len(payoff_range) != 2:
                    payoff_range = [5, 30]

                new_hook = {
                    "id": f"h{chapter_number}_ai{i}",
                    "description": item.get('description', 'AI检测伏笔'),
                    "seed_excerpt": seed[:100],
                    "planted_chapter": chapter_number,
                    "status": HOOK_STATUS_PLANTED,
                    "urgency": HOOK_URGENCY_NOTE,
                    "related_characters": [],
                    "emotional_valence": item.get('emotional_valence', ''),
                    "narrative_significance": item.get('narrative_significance', ''),
                    "involved_objects": [],
                    "suggested_resolution": "",
                    "payoff_chapter_range": [
                        chapter_number + max(5, payoff_range[0]),
                        chapter_number + min(50, payoff_range[1])
                    ],
                    "semantic_tags": item.get('semantic_tags', [])
                }

                hook_id = new_hook['id']
                counter = 1
                while hook_id in existing_ids:
                    hook_id = f"h{chapter_number}_ai{i}_{counter}"
                    counter += 1
                new_hook['id'] = hook_id
                existing_ids.add(hook_id)

                hooks.append(new_hook)
                new_count += 1

            if new_count > 0:
                current['hooks'] = hooks
                self._save_truth_file('pending_hooks', current, chapter_number, f"第{chapter_number}章AI检测伏笔")
                logger.info(f"AI伏笔检测完成（第{chapter_number}章），新增: {new_count}")
        except Exception as e:
            logger.warning(f"AI伏笔检测失败（第{chapter_number}章）: {e}")

    async def _ai_check_hook_resolution(self, chapter_number: int, chapter_content: str):
        if chapter_number % 5 != 0:
            return

        current = self.get_truth_file('pending_hooks')
        hooks = current.get('hooks', [])
        resolved = current.get('resolved', [])

        active_hooks = [h for h in hooks if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
        if not active_hooks:
            return

        payoff_candidates = []
        for h in active_hooks:
            payoff_range = h.get('payoff_chapter_range', [0, 999])
            if not isinstance(payoff_range, list) or len(payoff_range) != 2:
                payoff_range = [0, 999]
            if payoff_range[0] <= chapter_number <= payoff_range[1] + 3:
                payoff_candidates.append(h)

        if not payoff_candidates:
            return

        hooks_text = "\n".join([
            f"- [{h['id']}] {h.get('description', '')}\n  原文摘录：{h.get('seed_excerpt', '无')}"
            for h in payoff_candidates[:8]
        ])

        preview = chapter_content[:1200] if len(chapter_content) > 1200 else chapter_content

        prompt = f"""以下是小说中尚未回收的伏笔，以及最新章节的内容。
请判断哪些伏笔在本章中已经被回收或呼应。
判断标准：本章内容直接回应了伏笔的原文摘录中的情节或暗示。
只返回已被回收的伏笔ID列表（JSON数组），如果没有则返回空数组。

未回收伏笔：
{hooks_text}

最新章节（第{chapter_number}章）：
{preview}

已被回收的伏笔ID列表："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=200, temperature=0.1)
            if isinstance(result, dict):
                result = result.get('ids', result.get('resolved', []))
            if not isinstance(result, list):
                return

            resolved_ids = set()
            for item in result:
                if isinstance(item, str):
                    resolved_ids.add(item)
                elif isinstance(item, dict):
                    rid = item.get('id', '')
                    if rid:
                        resolved_ids.add(rid)

            if not resolved_ids:
                return

            resolved_count = 0
            for h in hooks:
                if h.get('id') in resolved_ids and h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE):
                    h['status'] = HOOK_STATUS_RESOLVED
                    resolved.append({
                        "id": h.get('id'),
                        "description": h.get('description', ''),
                        "seed_excerpt": h.get('seed_excerpt', ''),
                        "resolved_chapter": chapter_number,
                        "resolution": "AI语义判断回收"
                    })
                    resolved_count += 1

            if resolved_count > 0:
                current['hooks'] = hooks
                current['resolved'] = resolved[-30:]
                self._save_truth_file('pending_hooks', current, chapter_number, f"第{chapter_number}章AI回收伏笔")
                logger.info(f"AI伏笔回收完成（第{chapter_number}章），回收: {resolved_count}")
        except Exception as e:
            logger.warning(f"AI伏笔回收检测失败（第{chapter_number}章）: {e}")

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
            result = await self._llm_generate_json(prompt, max_tokens=400, temperature=0.2)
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
            result = await self._llm_generate_json(prompt, max_tokens=500, temperature=0.2)
            if isinstance(result, dict):
                self._save_truth_file('emotional_arcs', result, chapter_number, f"第{chapter_number}章更新")
        except Exception as e:
            logger.warning(f"情感弧更新失败: {e}")

    async def update_emotional_trajectory(self, chapter_number: int, chapter_content: str):
        if chapter_number % 3 != 0:
            return
        current = self.get_truth_file('emotional_trajectory')
        preview = chapter_content[:1000]

        prompt = f"""分析以下章节的叙事基调和情感状态。
请返回JSON，包含以下字段：
1. current_tone: 当前叙事基调（如"紧张+压抑"、"轻松+期待"、"悲壮+热血"）
2. emotional_arc: 情感弧状态
   - current_phase: 当前阶段（rising_tension/rising_action/climax/falling_action/resolution/breathing）
   - trend: 趋势（intensifying/stable/deescalating/fluctuating）
   - climax_chapter: 预期高潮章节号（0表示未知）
3. pacing_score: 节奏评分（1-10，5为适中）
4. tension_level: 紧张度（1-10）

当前轨迹：{json.dumps(current, ensure_ascii=False, indent=2)}
最新章节（第{chapter_number}章）：{preview}

更新后的JSON："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=300, temperature=0.2)
            if isinstance(result, dict):
                tone_history = current.get('tone_history', [])
                tone_history.append({
                    "chapter": chapter_number,
                    "tone": result.get('current_tone', ''),
                    "tension": result.get('tension_level', 5)
                })
                if len(tone_history) > 30:
                    tone_history = tone_history[-30:]
                result['tone_history'] = tone_history
                self._save_truth_file('emotional_trajectory', result, chapter_number, f"第{chapter_number}章更新")
                logger.info(f"情感轨迹已更新（第{chapter_number}章），基调：{result.get('current_tone', '?')}")
        except Exception as e:
            logger.warning(f"情感轨迹更新失败: {e}")

    async def update_location_timeline(self, chapter_number: int, chapter_content: str):
        if chapter_number % 3 != 0:
            return
        current = self.get_truth_file('character_matrix')
        characters = current.get('characters', [])
        if not characters:
            return

        char_names = [c.get('name', '') for c in characters[:8] if c.get('name')]
        preview = chapter_content[:1200]

        prompt = f"""分析以下章节内容，提取每个角色的位置变化和获得的新知识。
角色列表：{', '.join(char_names)}

对每个出现的角色，请提供：
1. name: 角色名
2. location: 当前位置（如未提及则留空）
3. new_knowledge: 本章新获得的知识/信息（如有）

只返回JSON数组，不要其他内容。如果没有角色出现，返回空数组。

章节内容（第{chapter_number}章）：
{preview}

角色位置和知识更新："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=500, temperature=0.2)
            if not isinstance(result, list):
                result = result.get('updates', result.get('characters', [])) if isinstance(result, dict) else []

            updated = False
            for item in result:
                if not isinstance(item, dict):
                    continue
                name = item.get('name', '')
                if not name:
                    continue
                for ch in characters:
                    if ch.get('name') == name:
                        location = item.get('location', '')
                        if location:
                            ch['location'] = location
                            timeline = ch.get('location_timeline', [])
                            timeline.append({"chapter": chapter_number, "location": location})
                            if len(timeline) > 30:
                                timeline = timeline[-30:]
                            ch['location_timeline'] = timeline
                        new_knowledge = item.get('new_knowledge', '')
                        if new_knowledge:
                            k_timeline = ch.get('knowledge_timeline', [])
                            k_timeline.append({"chapter": chapter_number, "learned": new_knowledge})
                            if len(k_timeline) > 30:
                                k_timeline = k_timeline[-30:]
                            ch['knowledge_timeline'] = k_timeline
                        updated = True
                        break

            if updated:
                current['characters'] = characters
                self._save_truth_file('character_matrix', current, chapter_number, f"第{chapter_number}章更新位置/知识")
                logger.info(f"角色位置时间线已更新（第{chapter_number}章）")
        except Exception as e:
            logger.warning(f"角色位置时间线更新失败: {e}")

    async def update_event_relations(self, chapter_number: int, chapter_content: str):
        if chapter_number % 5 != 0:
            return
        current = self.get_truth_file('subplot_board')
        existing_relations = current.get('event_relations', [])
        preview = chapter_content[:1200]

        prompt = f"""分析以下章节内容，提取事件之间的时序和因果关系。
对每对有关系的事件，请提供：
1. from_event: 前一个事件（简短描述，10字以内）
2. to_event: 后一个事件（简短描述，10字以内）
3. relation_type: 关系类型（BEFORE/AFTER/CAUSES/ENABLES）

只返回JSON数组，不要其他内容。如果没有发现事件关系，返回空数组。

章节内容（第{chapter_number}章）：
{preview}

事件关系列表："""

        try:
            result = await self._llm_generate_json(prompt, max_tokens=400, temperature=0.2)
            if not isinstance(result, list):
                result = result.get('relations', result.get('events', [])) if isinstance(result, dict) else []

            new_count = 0
            for item in result:
                if not isinstance(item, dict):
                    continue
                from_ev = item.get('from_event', '')
                to_ev = item.get('to_event', '')
                rel_type = item.get('relation_type', '')
                if not from_ev or not to_ev or rel_type not in ('BEFORE', 'AFTER', 'CAUSES', 'ENABLES'):
                    continue
                duplicate = any(
                    r.get('from_event') == from_ev and r.get('to_event') == to_ev
                    for r in existing_relations
                )
                if duplicate:
                    continue
                existing_relations.append({
                    "from_event": from_ev,
                    "to_event": to_ev,
                    "relation_type": rel_type,
                    "chapter": chapter_number
                })
                new_count += 1

            if new_count > 0:
                if len(existing_relations) > 100:
                    existing_relations = existing_relations[-100:]
                current['event_relations'] = existing_relations
                self._save_truth_file('subplot_board', current, chapter_number, f"第{chapter_number}章更新事件关系")
                logger.info(f"事件关系已更新（第{chapter_number}章），新增: {new_count}")
        except Exception as e:
            logger.warning(f"事件关系更新失败: {e}")

    async def update_tkg(self, chapter_number: int, chapter_content: str):
        if chapter_number % 3 != 0:
            return
        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, extract_tkg_from_chapter, ensure_tkg_table
            )
            ensure_tkg_table()

            tkg = TemporalKnowledgeGraph(self.novel_id)
            new_edges = await extract_tkg_from_chapter(
                chapter_content, chapter_number, self.novel_id, llm_client=self.llm
            )
            if new_edges:
                added = tkg.add_edges_batch(new_edges, chapter_number)
                logger.info(f"TKG已更新（第{chapter_number}章），新增边: {added}")
        except Exception as e:
            logger.warning(f"TKG更新失败: {e}")

    def get_tkg_conflicts(self) -> list:
        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, TemporalConflictAnalyzer, ensure_tkg_table
            )
            ensure_tkg_table()

            tkg = TemporalKnowledgeGraph(self.novel_id)
            truth_files = self.get_all_truth_files()
            analyzer = TemporalConflictAnalyzer(tkg, truth_files)
            return analyzer.analyze()
        except Exception as e:
            logger.warning(f"TKG冲突分析失败: {e}")
            return []

    def get_tkg_statistics(self) -> dict:
        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, ensure_tkg_table
            )
            ensure_tkg_table()

            tkg = TemporalKnowledgeGraph(self.novel_id)
            return tkg.get_statistics()
        except Exception as e:
            logger.warning(f"TKG统计获取失败: {e}")
            return {}

    def get_tkg_visualization(self) -> dict:
        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, ensure_tkg_table
            )
            ensure_tkg_table()

            tkg = TemporalKnowledgeGraph(self.novel_id)
            return tkg.to_visualization_data()
        except Exception as e:
            logger.warning(f"TKG可视化数据获取失败: {e}")
            return {"nodes": [], "edges": []}

    def record_revision(self, chapter_number: int, patches: list, mode: str = "patch"):
        current = self.get_truth_file('revision_memory')
        revisions = current.get('revisions', [])

        for p in patches[:5]:
            reason = getattr(p, 'reason', '') if hasattr(p, 'reason') else p.get('reason', '')
            search_text = getattr(p, 'search_text', '') if hasattr(p, 'search_text') else p.get('search_text', '')
            revision_entry = {
                "chapter": chapter_number,
                "mode": mode,
                "reason": reason,
                "changed_text_preview": search_text[:50] if search_text else "",
                "affected_entities": [],
                "constraints": []
            }
            if reason:
                import re
                names_in_reason = re.findall(r'[\u4e00-\u9fff]{2,4}', reason)
                if names_in_reason:
                    revision_entry["affected_entities"] = names_in_reason[:3]
                if "不应" in reason or "不能" in reason or "避免" in reason:
                    revision_entry["constraints"] = [reason[:60]]

            revisions.append(revision_entry)

        if len(revisions) > 50:
            revisions = revisions[-50:]
        current['revisions'] = revisions
        self._save_truth_file('revision_memory', current, chapter_number, f"第{chapter_number}章记录修订")
        logger.info(f"修订记忆已记录（第{chapter_number}章），{len(patches)}条修订")

    @staticmethod
    def _extract_dialogues(name: str, content: str) -> list:
        import re
        dialogues = []
        patterns = [
            rf'{name}[说道喊叫问答笑吼道]*[：:]"(.+?)"',
            rf'{name}[说道喊叫问答笑吼道]*[：:]「(.+?)」',
            rf'"(.+?)"[，。]({name})[说道道]',
            rf'「(.+?)」[，。]({name})[说道道]',
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, content):
                text = match.group(1).strip()
                if text and len(text) >= 4 and len(text) <= 60:
                    dialogues.append(f"「{text}」")
        return dialogues[:15]

    async def update_speech_samples(self, chapter_number: int, chapter_content: str):
        cm = self.get_truth_file('character_matrix')
        characters = cm.get('characters', [])
        if not characters:
            return

        updated = False
        for char in characters:
            name = char.get('name', '')
            if not name:
                continue

            last_updated = char.get('speech_sample_updated_chapter', 0)
            if chapter_number - last_updated < 30 and last_updated > 0:
                continue

            dialogues = self._extract_dialogues(name, chapter_content)
            if not dialogues:
                continue

            existing = char.get('speech_samples', [])
            all_samples = existing + dialogues
            unique_samples = list(dict.fromkeys(all_samples))[:8]

            char['speech_samples'] = unique_samples[:4]
            char['speech_sample_updated_chapter'] = chapter_number
            updated = True

        if updated:
            self._save_truth_file('character_matrix', cm, chapter_number, f"第{chapter_number}章更新角色对白样本")
            logger.info(f"角色对白样本已更新（第{chapter_number}章）")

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
            result = await self._llm_generate_json(prompt, max_tokens=400, temperature=0.2)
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
            summary = await self._llm_generate_text(prompt, max_tokens=400, temperature=0.3)
            summary = summary.strip()

            await async_execute_query(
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
        rows = await async_fetch_all(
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
            mid_summary = await self._llm_generate_text(prompt, max_tokens=300, temperature=0.2)
            mid_summary = mid_summary.strip()

            await async_execute_query(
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
            novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (self.novel_id,))
            characters = await async_fetch_all("SELECT * FROM characters WHERE novel_id = ?", (self.novel_id,))
            await self.init_truth_files(dict(novel) if novel else {}, [dict(c) for c in characters])

        updates = [
            (self.update_compact_memory, "Compact Memory更新"),
            (self.update_episodic_memory, "Episodic Memory更新"),
            (self.update_pending_hooks, "Pending Hooks更新"),
            (self.update_subplot_board, "副线进度更新"),
            (self.update_character_matrix, "角色矩阵更新"),
            (self.update_emotional_arcs, "情感弧更新"),
            (self.update_emotional_trajectory, "情感轨迹更新"),
            (self.update_location_timeline, "位置时间线更新"),
            (self.update_event_relations, "事件关系更新"),
            (self.update_tkg, "时序知识图谱更新"),
            (self.update_world_state, "世界状态更新"),
            (self.check_main_promise, "主线承诺检查"),
        ]
        for update_fn, name in updates:
            try:
                await update_fn(chapter_number, chapter_content)
            except Exception as e:
                logger.warning(f"{name}失败: {e}")

        self.update_resource_ledger(chapter_number, chapter_content)
        await self.consolidate_episodic_mid(chapter_number)

        logger.info(f"记忆更新流水线完成（第{chapter_number}章）")

    # ================================================================
    # 上下文构建
    # ================================================================

    async def build_context(self, chapter_number: int, *, include_vector_recall: bool = True) -> dict:
        compact = self.get_compact_memory()
        truth_files = self.get_all_truth_files()
        episodic = self.get_episodic_memory(chapter_number)

        vector_recall = ""
        if not include_vector_recall:
            return {
                "compact": compact,
                "truth_files": truth_files,
                "episodic": episodic,
                "vector_recall": vector_recall
            }
        try:
            novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (self.novel_id,))
            if novel and resolve_reference_mode(novel.get('reference_mode'), novel.get('reference_ids')) == 'auto':
                from web.api.services.vector_search import semantic_search
                query_text = f"第{chapter_number}章"
                outline = await async_fetch_one(
                    "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                    (self.novel_id, chapter_number)
                )
                if outline and outline.get('outline'):
                    query_text = outline['outline'][:200]
                results = semantic_search(query_text, n_results=3)
                if results:
                    snippets = [
                        (
                            r.get('content')
                            or r.get('preview')
                            or r.get('summary')
                            or r.get('title')
                            or ''
                        )[:300]
                        for r in results[:3]
                    ]
                    vector_recall = "\n\n".join(snippet for snippet in snippets if snippet)
        except Exception as e:
            logger.warning(f"向量召回失败，跳过参考记忆注入: {e}")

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
    def format_truth_files_for_prompt(truth_files: dict, budget_manager: TokenBudgetManager = None) -> dict:
        if budget_manager is None:
            budget_manager = TokenBudgetManager()

        result = {}

        cm = truth_files.get('character_matrix', {})
        chars = cm.get('characters', [])
        encounters = cm.get('encounter_matrix', {})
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

                if encounters:
                    for enc_key, enc_data in encounters.items():
                        if name and name in enc_key:
                            parts_list = enc_key.split('-')
                            other_name = ''
                            for p in parts_list:
                                if p.strip() and p.strip() != name:
                                    other_name = p.strip()
                                    break
                            if not other_name:
                                continue
                            trend = enc_data.get('relationship_trend', '')
                            last_met = enc_data.get('last_met_chapter', '')
                            key_event = enc_data.get('key_event', '')
                            rel_parts = []
                            if trend:
                                rel_parts.append(f"关系:{trend}")
                            if last_met:
                                rel_parts.append(f"最近互动:第{last_met}章")
                            if key_event:
                                rel_parts.append(f"关键事件:{key_event}")
                            if rel_parts:
                                lines.append(f"  → 与{other_name}：{' | '.join(rel_parts)}")

            result['characters_info'] = budget_manager.allocate('characters_info', '\n'.join(lines))
        else:
            result['characters_info'] = ""

        ph = truth_files.get('pending_hooks', {})
        hooks = ph.get('hooks', [])
        active_hooks = [h for h in hooks if h.get('status') in (HOOK_STATUS_PLANTED, HOOK_STATUS_ACTIVE)]
        if active_hooks:
            active_hooks.sort(key=lambda h: (
                0 if h.get('urgency') == HOOK_URGENCY_MUST else (1 if h.get('urgency') == HOOK_URGENCY_URGENT else 2),
                -h.get('planted_chapter', 0)
            ))
            budget_hooks = active_hooks[:5]
            lines = [f"（伏笔预算：{len(budget_hooks)}/{len(active_hooks)}，按优先级选取）"]
            for h in budget_hooks:
                urgency = h.get('urgency', '')
                desc = h.get('description', '')
                line = f"[{urgency}] {desc}"
                significance = h.get('narrative_significance', '')
                if significance:
                    line += f"\n  叙事意义：{significance}"
                excerpt = h.get('seed_excerpt', '')
                if excerpt and len(excerpt) <= 80:
                    line += f"\n  原文线索：{excerpt}"
                suggestion = h.get('suggested_resolution', '')
                if suggestion:
                    line += f"\n  建议方向：{suggestion}"
                lines.append(line)
            result['foreshadowing_reminder'] = budget_manager.allocate('foreshadowing_reminder', '\n'.join(lines))
        else:
            result['foreshadowing_reminder'] = ""

        rl = truth_files.get('resource_ledger', {})
        items = rl.get('items', [])
        held_items = [it for it in items if it.get('status') == '持有']
        if held_items:
            lines = [f"- {it.get('name', '未知物品')}（第{it.get('acquired_chapter', '?')}章获得）" for it in held_items[:15]]
            result['resource_constraints'] = budget_manager.allocate('resource_constraints', "**当前持有物品**：\n" + '\n'.join(lines))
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
            result['emotional_direction'] = budget_manager.allocate('emotional_direction', "**角色情感方向**：\n" + '\n'.join(lines)) if lines else ""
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
        result['main_promise_check'] = budget_manager.allocate('main_promise_check', '\n'.join(promise_lines)) if promise_lines else ""

        ws = truth_files.get('world_state', {})
        if ws:
            lines = []
            if ws.get('power_system'):
                lines.append(f"境界体系：{ws['power_system']}")
            if ws.get('major_factions'):
                lines.append(f"主要势力：{', '.join(ws['major_factions'][:5])}")
            if ws.get('core_rules'):
                lines.append(f"核心规则：{'; '.join(ws['core_rules'][:3])}")
            result['world_setting_enhanced'] = budget_manager.allocate('world_setting_enhanced', '\n'.join(lines)) if lines else ""
        else:
            result['world_setting_enhanced'] = ""

        lb = truth_files.get('lorebook', {})
        entries = lb.get('entries', [])
        if entries:
            outline_text = truth_files.get('_outline_text', '')
            prev_text = truth_files.get('_prev_summary_text', '')
            scan_text = (outline_text + ' ' + prev_text)[:2000]
            triggered = []
            for entry in entries:
                if not entry.get('enabled', True):
                    continue
                keyword = entry.get('keyword', '')
                if not keyword:
                    continue
                if keyword in scan_text:
                    triggered.append(entry)
            if triggered:
                triggered.sort(key=lambda e: e.get('priority', 1), reverse=True)
                lb_lines = []
                for entry in triggered[:5]:
                    keyword = entry.get('keyword', '')
                    content_text = entry.get('inject_content', '')
                    if content_text:
                        lb_lines.append(f"【{keyword}】{content_text[:200]}")
                if lb_lines:
                    result['lorebook_injection'] = budget_manager.allocate('world_setting_enhanced', '\n'.join(lb_lines))
                else:
                    result['lorebook_injection'] = ""
            else:
                result['lorebook_injection'] = ""
        else:
            result['lorebook_injection'] = ""

        return result
