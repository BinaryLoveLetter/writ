"""
章节生成引擎 - 专业版

核心功能：
1. 智能章节生成（基于大纲和上下文）
2. 质量检查（AI感检测、连贯性、一致性）
3. 自动重试机制
4. Token使用统计
"""

import asyncio
import logging
from typing import Optional, Dict, List
from datetime import datetime

from web.api.services.novel_generator import (
    GenerationConfig,
    ChapterQuality,
    QualityIssue,
    RateLimiter,
    estimate_cost,
)
from web.database import get_connection, fetch_one, fetch_all, execute_query, async_fetch_one, async_fetch_all, async_execute_query
from web.api.services.reference_search import search_references_for_generation, format_reference_styles
from llm_client import LLMClient
from web.api.services.quality_prompts import (
    PromptAssembler,
    detect_chapter_rhythm,
)

logger = logging.getLogger(__name__)


class ContextHygienePipeline:
    """
    上下文卫生管道 - 基于codespider-pro Context Hygiene System
    
    分层压缩策略：
    1. Snip层：移除冗余信息（重复角色描述、重复世界观）
    2. Microcompact层：局部压缩（前文摘要从3000字→800字）
    3. Collapse层：投影轻量视图（只保留关键情节节点）
    4. Autocompact层：全局摘要（整卷→一段话）
    
    设计原则：
    - 优先保留近期高粒度上下文，而非全部压缩为粗略摘要
    - 每层有独立职责：Snip去冗余，Microcompact缩局部，Collapse投影，Autocompact全局摘要
    - 溢出恢复作为状态机处理，中间错误不提前暴露
    - 任务预算在压缩边界间持续追踪
    """

    CONTEXT_BUDGET_TOKENS = 8000
    SNIP_REDUNDANCY_THRESHOLD = 0.6
    MICROCOMPACT_MAX_CHARS = 800
    COLLAPSE_NODE_LIMIT = 10
    AUTOCOMPACT_MAX_CHARS = 500

    @staticmethod
    def estimate_tokens(text: str) -> int:
        cn_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        en_chars = len(text) - cn_chars
        return int(cn_chars * 1.7 + en_chars * 0.25)

    @staticmethod
    def run_snip(context: Dict) -> Dict:
        """
        Snip层：移除冗余信息
        - 去除重复的角色描述
        - 去除与当前章节无关的世界观细节
        - 去除重复的记忆条目
        """
        cleaned = dict(context)

        if 'characters' in cleaned and cleaned['characters']:
            seen_names = set()
            unique_chars = []
            for ch in cleaned['characters']:
                name = ch.get('name', '')
                if name not in seen_names:
                    seen_names.add(name)
                    unique_chars.append(ch)
            cleaned['characters'] = unique_chars[:5]

        if 'memories' in cleaned and cleaned['memories']:
            seen_content = set()
            unique_memories = []
            for mem in cleaned['memories']:
                content_key = mem.get('content', '')[:100]
                if content_key not in seen_content:
                    seen_content.add(content_key)
                    unique_memories.append(mem)
            cleaned['memories'] = unique_memories[:5]

        if 'story_arcs' in cleaned and cleaned['story_arcs']:
            cleaned['story_arcs'] = cleaned['story_arcs'][:5]

        return cleaned

    @staticmethod
    def run_microcompact(previous_summary: str, max_chars: int = None) -> str:
        """
        Microcompact层：局部压缩前文摘要
        - 将前文摘要从冗长版本压缩为精简版
        - 保留关键情节转折和角色变化
        """
        if max_chars is None:
            max_chars = ContextHygienePipeline.MICROCOMPACT_MAX_CHARS

        if not previous_summary or len(previous_summary) <= max_chars:
            return previous_summary

        lines = previous_summary.split('\n')
        compressed_lines = []
        current_len = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            key_markers = ['突然', '然而', '但是', '不料', '突破', '发现', '揭露',
                          '反杀', '翻盘', '危机', '转折', '真相', '背叛', '死亡']

            is_key_line = any(marker in line for marker in key_markers)

            if is_key_line:
                compressed_lines.append(line)
                current_len += len(line)
            elif current_len + len(line) <= max_chars * 0.7:
                compressed_lines.append(line)
                current_len += len(line)

            if current_len >= max_chars:
                break

        result = '\n'.join(compressed_lines)
        if len(result) > max_chars:
            result = result[:max_chars] + '...'

        return result

    @staticmethod
    def run_collapse(chapters_content: List[Dict], limit: int = None) -> str:
        """
        Collapse层：投影轻量视图
        - 从多章内容中提取关键情节节点
        - 只保留转折点、角色变化、新信息
        """
        if limit is None:
            limit = ContextHygienePipeline.COLLAPSE_NODE_LIMIT

        if not chapters_content:
            return ""

        nodes = []
        for ch in chapters_content:
            content = ch.get('content', '')
            title = ch.get('title', f"第{ch.get('chapter_number', '?')}章")

            key_sentences = []
            for sentence in content.split('。'):
                sentence = sentence.strip()
                if not sentence:
                    continue

                markers = ['突然', '然而', '但是', '不料', '发现', '揭露', '突破',
                          '反杀', '危机', '真相', '背叛', '死亡', '选择', '决定']
                if any(m in sentence for m in markers):
                    key_sentences.append(sentence[:80])

            if key_sentences:
                nodes.append(f"{title}：{'；'.join(key_sentences[:3])}")
            else:
                first_sentence = content.split('。')[0][:80] if content else ''
                if first_sentence:
                    nodes.append(f"{title}：{first_sentence}")

        return '\n'.join(nodes[:limit])

    @staticmethod
    async def run_autocompact(
        volume_chapters: List[Dict],
        llm_client=None,
        max_chars: int = None
    ) -> str:
        """
        Autocompact层：全局摘要
        - 用AI将整卷内容压缩为一段话
        - 保留核心主线、角色弧光、关键设定
        """
        if max_chars is None:
            max_chars = ContextHygienePipeline.AUTOCOMPACT_MAX_CHARS

        if not volume_chapters:
            return ""

        chapter_briefs = []
        for ch in volume_chapters:
            content = ch.get('content', '')
            title = ch.get('title', f"第{ch.get('chapter_number', '?')}章")
            brief = content[:200] if content else ''
            chapter_briefs.append(f"{title}：{brief}")

        full_text = '\n'.join(chapter_briefs)

        if len(full_text) <= max_chars:
            return full_text

        if llm_client:
            try:
                loop = asyncio.get_running_loop()
                summary = await loop.run_in_executor(
                    None,
                    lambda: llm_client.generate_text(
                        prompt=f"请将以下章节内容压缩为一段不超过{max_chars}字的摘要，保留核心主线、角色变化和关键设定：\n\n{full_text[:3000]}",
                        max_tokens=max_chars * 2,
                        temperature=0.3
                    )
                )
                if summary:
                    return summary[:max_chars]
            except Exception as e:
                logger.warning(f"Autocompact AI摘要失败，使用规则压缩: {e}")

        return full_text[:max_chars] + '...'

    @staticmethod
    async def apply_pipeline(
        context: Dict,
        chapter_number: int,
        novel_id: str = None,
        llm_client=None
    ) -> Dict:
        """
        执行完整的上下文卫生管道
        
        执行顺序：Snip → Microcompact → Collapse → Autocompact（按需）
        """
        context = ContextHygienePipeline.run_snip(context)

        if 'previous_summary' in context:
            context['previous_summary'] = ContextHygienePipeline.run_microcompact(
                context['previous_summary']
            )

        if chapter_number > 10 and novel_id:
            try:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT chapter_number, title, content FROM chapters
                        WHERE novel_id = ? AND chapter_number < ?
                        ORDER BY chapter_number DESC LIMIT 5
                    """, (novel_id, chapter_number))
                    recent_chapters = [dict(row) for row in cursor.fetchall()]

                    if recent_chapters:
                        collapsed = ContextHygienePipeline.run_collapse(recent_chapters)
                        if collapsed:
                            existing = context.get('previous_summary', '')
                            context['previous_summary'] = (
                                f"【近期关键节点】\n{collapsed}\n\n"
                                f"【紧邻前文】\n{existing}"
                            )
            except Exception as e:
                logger.warning(f"Collapse层执行失败（不影响生成）: {e}")

        if chapter_number > 50 and novel_id and llm_client:
            try:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT volume_number FROM volumes WHERE novel_id = ?
                        ORDER BY volume_number DESC LIMIT 1
                    """, (novel_id,))
                    vol_row = cursor.fetchone()
                    if vol_row and vol_row['volume_number'] > 1:
                        prev_vol = vol_row['volume_number'] - 1
                        cursor.execute("""
                            SELECT summary FROM volumes
                            WHERE novel_id = ? AND volume_number = ? AND summary IS NOT NULL
                        """, (novel_id, prev_vol))
                        summary_row = cursor.fetchone()
                        if not summary_row or not summary_row['summary']:
                            cursor.execute("""
                                SELECT chapter_number, title, content FROM chapters
                                WHERE novel_id = ? AND chapter_number >= (
                                    SELECT start_chapter FROM volumes WHERE novel_id = ? AND volume_number = ?
                                ) AND chapter_number <= (
                                    SELECT end_chapter FROM volumes WHERE novel_id = ? AND volume_number = ?
                                )
                            """, (novel_id, novel_id, prev_vol, novel_id, prev_vol))
                            vol_chapters = [dict(row) for row in cursor.fetchall()]
                            if vol_chapters:
                                auto_summary = await ContextHygienePipeline.run_autocompact(
                                    vol_chapters, llm_client
                                )
                                if auto_summary:
                                    cursor.execute("""
                                        UPDATE volumes SET summary = ?
                                        WHERE novel_id = ? AND volume_number = ?
                                    """, (auto_summary, novel_id, prev_vol))
            except Exception as e:
                logger.warning(f"Autocompact层执行失败（不影响生成）: {e}")

        return context


def _extract_evidence(content: str, keyword: str, context_radius: int = 50) -> str:
    if not keyword or not content:
        return ""
    idx = content.find(keyword)
    if idx < 0:
        return ""
    start = max(0, idx - context_radius)
    end = min(len(content), idx + len(keyword) + context_radius)
    evidence = content[start:end].replace('\n', ' ').strip()
    if start > 0:
        evidence = '...' + evidence
    if end < len(content):
        evidence = evidence + '...'
    return evidence


def _check_timeline_consistency(content: str, truth_files: dict, chapter_number: int) -> list:
    from web.api.services.novel_generator import QualityIssue
    issues = []
    character_matrix = truth_files.get('character_matrix', {})
    characters = character_matrix.get('characters', [])

    mentioned_with_location = []
    for ch in characters:
        name = ch.get('name', '')
        if not name or name not in content:
            continue
        location = ch.get('location', '')
        timeline = ch.get('location_timeline', [])
        if timeline:
            recent = [t for t in timeline if abs(t.get('chapter', 0) - chapter_number) <= 3]
            if recent:
                last_loc = recent[-1].get('location', '')
                last_ch = recent[-1].get('chapter', 0)
                mentioned_with_location.append({
                    'name': name,
                    'last_location': last_loc,
                    'last_chapter': last_ch
                })

    for i, a in enumerate(mentioned_with_location):
        for b in mentioned_with_location[i + 1:]:
            if not a['last_location'] or not b['last_location']:
                continue
            if a['last_location'] == b['last_location']:
                continue
            distance_keywords = ['千里之外', '万里之遥', '天涯海角', '遥不可及',
                                '隔了', '距离', '之远', '山川相隔']
            both_in_content = a['name'] in content and b['name'] in content
            if both_in_content:
                interaction_patterns = [f'{a["name"]}对{b["name"]}', f'{b["name"]}对{a["name"]}',
                                       f'{a["name"]}和{b["name"]}', f'{b["name"]}和{a["name"]}']
                has_interaction = any(p in content for p in interaction_patterns)
                if has_interaction:
                    loc_a_far = any(kw in a['last_location'] for kw in distance_keywords)
                    loc_b_far = any(kw in b['last_location'] for kw in distance_keywords)
                    if not (loc_a_far or loc_b_far):
                        if a['last_location'] != b['last_location'] and a['last_chapter'] >= chapter_number - 1:
                            evidence = _extract_evidence(content, a['name'], 50)
                            issues.append(QualityIssue(
                                category="timeline",
                                subcategory="location_contradiction",
                                severity="warning",
                                description=f"位置矛盾：{a['name']}在{a['last_location']}，{b['name']}在{b['last_location']}，但本章有互动",
                                evidence=evidence,
                                suggestion=f"确认{a['name']}和{b['name']}是否已移动到同一地点"
                            ))

    subplot_board = truth_files.get('subplot_board', {})
    event_relations = subplot_board.get('event_relations', [])
    if len(event_relations) >= 3:
        before_graph = {}
        for rel in event_relations:
            rel_type = rel.get('relation_type', '')
            if rel_type in ('BEFORE', 'AFTER'):
                f = rel.get('from_event', '')
                t = rel.get('to_event', '')
                if f and t:
                    if rel_type == 'AFTER':
                        f, t = t, f
                    if f not in before_graph:
                        before_graph[f] = set()
                    before_graph[f].add(t)

        def has_path(graph, start, end, visited=None):
            if visited is None:
                visited = set()
            if start == end:
                return True
            if start in visited:
                return False
            visited.add(start)
            for neighbor in graph.get(start, set()):
                if has_path(graph, neighbor, end, visited):
                    return True
            return False

        for event_a in before_graph:
            for event_b in before_graph.get(event_a, set()):
                if has_path(before_graph, event_b, event_a):
                    issues.append(QualityIssue(
                        category="timeline",
                        subcategory="event_order_contradiction",
                        severity="warning",
                        description=f"事件顺序矛盾：{event_a}应在{event_b}之前，但也存在反向路径",
                        evidence=f"{event_a} → {event_b} (BEFORE)，但{event_b}也能到达{event_a}",
                        suggestion="检查事件的时间顺序是否一致"
                    ))
                    break
            else:
                continue
            break

    time_expressions = {
        '三天后': 3, '五天后': 5, '七天后': 7, '十天后': 10,
        '半月后': 15, '一个月后': 30, '半年后': 180, '一年后': 365,
        '翌日': 1, '次日': 1, '第二天': 1, '数日后': 4,
        '数月后': 90, '片刻后': 0, '不久后': 1, '转眼间': 0
    }
    for expr, days in time_expressions.items():
        if expr in content:
            idx = content.find(expr)
            context_fragment = content[max(0, idx - 30):idx + len(expr) + 30]
            if days > 7:
                issues.append(QualityIssue(
                    category="timeline",
                    subcategory="time_span",
                    severity="info",
                    description=f"时间跨度较大：{expr}（约{days}天），请确认与前后文时间线一致",
                    evidence=context_fragment,
                    suggestion=f"验证{expr}的时间跨度是否与剧情节奏匹配"
                ))
            break

    return issues


def _fuzzy_find(text: str, search: str, threshold: float = 0.75) -> int:
    if not search or not text:
        return -1
    exact = text.find(search)
    if exact >= 0:
        return exact
    search_len = len(search)
    if search_len < 4:
        return -1
    best_pos = -1
    best_score = 0.0
    step = max(1, search_len // 4)
    for i in range(0, len(text) - search_len + 1, step):
        window = text[i:i + search_len]
        matches = sum(1 for a, b in zip(window, search) if a == b)
        score = matches / search_len
        if score > best_score:
            best_score = score
            best_pos = i
    if best_score >= threshold:
        return best_pos
    return -1


def apply_patches(content: str, patches: List) -> dict:
    from web.api.services.novel_generator import TextPatch, PatchResult
    applied = []
    failed = []
    result = content
    for patch in patches:
        if isinstance(patch, dict):
            patch = TextPatch(**patch)
        search_text = patch.search_text
        replace_text = patch.replace_text
        if not search_text:
            failed.append(patch)
            continue
        pos = result.find(search_text)
        if pos >= 0:
            result = result[:pos] + replace_text + result[pos + len(search_text):]
            applied.append(patch)
            continue
        fuzzy_pos = _fuzzy_find(result, search_text)
        if fuzzy_pos >= 0:
            fuzzy_len = len(search_text)
            result = result[:fuzzy_pos] + replace_text + result[fuzzy_pos + fuzzy_len:]
            applied.append(patch)
            continue
        failed.append(patch)
    diff_lines = []
    for p in applied:
        diff_lines.append(f"- {p.search_text[:30]}... → + {p.replace_text[:30]}...")
    diff_summary = '\n'.join(diff_lines) if diff_lines else "无修改"
    return PatchResult(
        original_content=content,
        patched_content=result,
        applied_patches=applied,
        failed_patches=failed,
        diff_summary=diff_summary
    )


def generate_search_replace_patches(content: str, issues: list, llm_client=None) -> list:
    from web.api.services.novel_generator import TextPatch
    if not issues:
        return []
    critical_issues = [i for i in issues if getattr(i, 'severity', '') == 'critical']
    if not critical_issues:
        critical_issues = issues[:3]
    issue_descriptions = []
    for i, issue in enumerate(critical_issues[:5]):
        desc = getattr(issue, 'description', str(issue))
        evidence = getattr(issue, 'evidence', '')
        suggestion = getattr(issue, 'suggestion', '')
        issue_descriptions.append(f"{i + 1}. 问题：{desc}\n   原文证据：{evidence}\n   建议：{suggestion}")

    if not llm_client:
        patches = []
        for issue in critical_issues[:3]:
            evidence = getattr(issue, 'evidence', '')
            suggestion = getattr(issue, 'suggestion', '')
            if evidence and len(evidence) > 5:
                patches.append(TextPatch(
                    search_text=evidence.replace('...', '').strip()[:80],
                    replace_text=suggestion if suggestion else evidence,
                    reason=getattr(issue, 'description', '')
                ))
        return patches

    prompt = f"""基于以下问题列表，生成SEARCH/REPLACE格式的修改指令。
对每个问题，找到原文中需要修改的片段，给出替换后的文本。

问题列表：
{chr(10).join(issue_descriptions)}

原文（前1500字）：
{content[:1500]}

请输出JSON数组，每个元素包含：
- search_text: 原文中需要查找的片段（尽量精确，20-60字）
- replace_text: 替换后的新文本
- reason: 修改原因

只输出JSON数组，不要其他内容。"""

    try:
        result = llm_client.generate_json(prompt, max_tokens=800, temperature=0.3)
        if isinstance(result, dict):
            result = result.get('patches', result.get('edits', []))
        if not isinstance(result, list):
            return []
        patches = []
        for item in result[:5]:
            if isinstance(item, dict) and item.get('search_text'):
                patches.append(TextPatch(
                    search_text=item['search_text'],
                    replace_text=item.get('replace_text', item['search_text']),
                    reason=item.get('reason', '')
                ))
        return patches
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return []


class ChapterGenerationEngine:
    """章节生成引擎"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        from llm_client import get_router
        self.llm_router = get_router()

        effective_rate_limit = config.api_rate_limit
        parallel_info = self.llm_router.get_parallel_info()
        if parallel_info.get("enabled"):
            effective_rate_limit = parallel_info.get("writing_throughput", config.api_rate_limit)
            logger.info(f"多Key并行模式: {parallel_info['writing_keys']}个Key, 总速率 {effective_rate_limit}次/分")

        self.rate_limiter = RateLimiter(rate_limit=effective_rate_limit)
        self.total_tokens_used = 0
        self.quality_results: Dict[int, ChapterQuality] = {}
        self._active_tasks: Dict[str, Dict] = {}
        self._quality_threshold = 60
        self._quality_self_check_threshold = 80
        self._load_quality_threshold()
    
    def _load_quality_threshold(self):
        """从小说配置加载质量阈值"""
        try:
            from web.database import fetch_one
            novel = fetch_one("SELECT quality_threshold FROM novels WHERE id = ?", (self.config.novel_id,))
            if novel and novel.get('quality_threshold'):
                from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS
                preset = QUALITY_THRESHOLD_PRESETS.get(novel['quality_threshold'])
                if preset:
                    self._quality_threshold = preset['min_overall_score']
                    self._quality_self_check_threshold = preset.get('auto_retry_threshold', 80)
        except Exception as e:
            logger.warning(f"操作失败: {e}")

    def _make_task_id(self, novel_id: str, chapter_number: int) -> str:
        return f"{novel_id}_ch{chapter_number}"

    def _register_task(self, task_id: str, chapter_number: int, novel_id: str):
        self._active_tasks[task_id] = {
            "chapter_number": chapter_number,
            "novel_id": novel_id,
            "status": "init",
            "started_at": datetime.now().isoformat(),
            "phase": "created"
        }

    def _update_task_phase(self, task_id: str, phase: str):
        if task_id in self._active_tasks:
            self._active_tasks[task_id]["phase"] = phase
            self._active_tasks[task_id]["status"] = "running"

    def _cleanup_task(self, task_id: str):
        self._active_tasks.pop(task_id, None)

    @staticmethod
    def _format_character_info(ch: dict) -> str:
        parts = [f"- {ch.get('name', '未知')}"]
        
        if ch.get('personality'):
            parts.append(f"  性格：{ch['personality']}")
        if ch.get('description'):
            parts.append(f"  描述：{ch['description']}")
        
        goal_parts = []
        if ch.get('surface_goal'):
            goal_parts.append(f"表层目标：{ch['surface_goal']}")
        if ch.get('stage_goal'):
            goal_parts.append(f"阶段目标：{ch['stage_goal']}")
        if ch.get('deep_obsession'):
            goal_parts.append(f"深层执念：{ch['deep_obsession']}")
        if goal_parts:
            parts.append("  【目标层】" + " | ".join(goal_parts))
        
        if ch.get('arc_type'):
            parts.append(f"  成长弧线：{ch['arc_type']}")
        
        speech_parts = []
        if ch.get('speech_habits'):
            speech_parts.append(f"口头禅/语癖：{ch['speech_habits']}")
        if ch.get('speech_examples'):
            speech_parts.append(f"示例台词：{ch['speech_examples']}")
        if speech_parts:
            parts.append("  【语言标记】" + " | ".join(speech_parts))
        
        power_parts = []
        if ch.get('power_level'):
            power_parts.append(f"当前实力：{ch['power_level']}")
        if ch.get('power_ceiling'):
            power_parts.append(f"天花板：{ch['power_ceiling']}")
        if ch.get('power_cost'):
            power_parts.append(f"代价：{ch['power_cost']}")
        if power_parts:
            parts.append("  【战力体系】" + " | ".join(power_parts))
        
        return "\n".join(parts)

    @staticmethod
    def _rule_based_audit(content: str, context: Dict) -> List[Dict]:
        issues = []

        truth_files = context.get('truth_files', {})
        character_matrix = truth_files.get('character_matrix', {})
        characters = character_matrix.get('characters', [])

        dead_chars = []
        for c in characters:
            status = c.get('status', '')
            if status in ('死亡', 'dead', '已死亡', '阵亡', '陨落'):
                name = c.get('name', '')
                if name and len(name) >= 2:
                    dead_chars.append(name)

        for name in dead_chars:
            active_patterns = [f'{name}说', f'{name}道', f'{name}笑', f'{name}点头',
                               f'{name}站起', f'{name}走', f'{name}挥', f'{name}握']
            for p in active_patterns:
                if p in content:
                    issues.append({
                        "type": "dead_character_active",
                        "severity": "critical",
                        "description": f"已死亡角色'{name}'出现主动行为：{p}",
                        "evidence": p
                    })
                    break

        genre_profile = context.get('genre_profile', {})
        taboo_words = genre_profile.get('taboo', [])
        for word in taboo_words:
            if word and word in content:
                issues.append({
                    "type": "genre_taboo",
                    "severity": "warning",
                    "description": f"题材禁忌词出现：{word}",
                    "evidence": word
                })

        protagonist = ''
        for c in characters:
            if c.get('is_protagonist') or c.get('role') == '主角':
                protagonist = c.get('name', '')
                break
        if not protagonist:
            novel = context.get('novel', {})
            protagonist = novel.get('protagonist_name', '')

        if protagonist and len(protagonist) >= 2:
            surname = protagonist[0]
            for c in characters:
                cn = c.get('name', '')
                if cn != protagonist and cn.startswith(surname) and len(cn) == len(protagonist):
                    if cn in content:
                        surrounding = content[max(0, content.index(cn) - 10):content.index(cn) + len(cn) + 10]
                        if protagonist not in surrounding:
                            issues.append({
                                "type": "protagonist_name_variant",
                                "severity": "critical",
                                "description": f"疑似主角名变体：{cn}（主角名为{protagonist}）",
                                "evidence": cn
                            })

        sentences = []
        for sep in ['。', '！', '？']:
            for s in content.split(sep):
                s = s.strip()
                if s and len(s) > 5:
                    sentences.append(s)
        if sentences:
            lengths = [len(s) for s in sentences]
            if len(lengths) > 10:
                avg_len = sum(lengths) / len(lengths)
                uniform_count = sum(1 for l in lengths if abs(l - avg_len) < 3)
                if uniform_count / len(lengths) > 0.7:
                    issues.append({
                        "type": "sentence_uniformity",
                        "severity": "warning",
                        "description": f"句子长度过于均匀（平均{avg_len:.0f}字，{uniform_count}/{len(lengths)}句偏差<3字）",
                        "evidence": f"均匀度{uniform_count / len(lengths):.0%}"
                    })

        if len(content) < 1500:
            issues.append({
                "type": "word_count_abnormal",
                "severity": "warning",
                "description": f"章节字数过少：{len(content)}字",
                "evidence": f"{len(content)}字"
            })

        meta_leak_patterns = ['```', '```json', '作为AI', '作为人工智能', '以上是', '以下是生成']
        for p in meta_leak_patterns:
            if p in content:
                issues.append({
                    "type": "meta_info_leak",
                    "severity": "critical",
                    "description": f"元信息泄露：内容中包含'{p}'",
                    "evidence": p
                })

        return issues

    async def _check_plot_repetition(self, outline: str, chapter_number: int, context: Dict) -> List[str]:
        truth_files = context.get('truth_files', {})
        compact_memory = truth_files.get('compact_memory', {})
        chapter_summaries = compact_memory.get('chapter_summaries', [])

        if not chapter_summaries or not outline:
            return []

        summaries_text = "\n".join([
            f"第{s.get('chapter', i + 1)}章：{s.get('summary', '')[:100]}"
            for i, s in enumerate(chapter_summaries[-30:])
        ])

        if not summaries_text.strip():
            return []

        prompt = f"""以下是新章节的大纲和最近30章的摘要。
请判断新章节大纲是否与已有章节存在桥段重复（相似度≥0.7）。
只返回重复的桥段描述，如果没有则返回空数组。

新章节大纲（第{chapter_number}章）：
{outline[:500]}

最近章节摘要：
{summaries_text}

重复桥段列表（JSON数组，每项含chapter和description）："""

        try:
            llm_client = self.llm_router.get_client("plot_repetition_check")
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_json(
                    prompt=prompt,
                    max_tokens=300,
                    temperature=0.1,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
            )
            if isinstance(result, list):
                return [f"与第{r.get('chapter', '?')}章重复：{r.get('description', '')}" for r in result if isinstance(r, dict)]
        except Exception as e:
            logger.warning(f"桥段复读检测失败: {e}")
        return []

    def get_active_tasks(self) -> Dict:
        return dict(self._active_tasks)

    async def generate_single_chapter(
        self,
        chapter_number: int,
        novel_id: str,
        retry_count: int = 0,
        quality_feedback: str = ""
    ) -> Optional[Dict]:
        """
        生成单个章节 - 完整生命周期管理
        
        生命周期阶段：
        1. created: 任务创建，分配稳定ID
        2. context_fork: 上下文分叉，获取并清洁上下文
        3. generating: AI生成中
        4. quality_check: 质量检查中
        5. saving: 保存结果中
        6. completed/failed: 终态
        
        Args:
            chapter_number: 章节号
            novel_id: 小说ID
            retry_count: 当前重试次数
        
        Returns:
            章节数据字典，失败返回None
        """
        task_id = self._make_task_id(novel_id, chapter_number)
        self._register_task(task_id, chapter_number, novel_id)
        
        try:
            logger.info(f"[Lifecycle:{task_id}] 开始生成第{chapter_number}章...")
            
            # Phase 1: API限流控制
            await self.rate_limiter.acquire()
            self._update_task_phase(task_id, "rate_limited")
            
            # Phase 2: 上下文分叉 - 获取并清洁上下文
            self._update_task_phase(task_id, "context_fork")
            context = await self._get_generation_context(novel_id, chapter_number)
            
            if not context:
                logger.error(f"[Lifecycle:{task_id}] 无法获取第{chapter_number}章的上下文")
                return None

            novel = context.get('novel', {})
            genre = novel.get('genre', '')
            if genre:
                from web.api.services.genre_profiles import get_genre_profile
                genre_profile = get_genre_profile(genre)
                context['genre_profile'] = genre_profile
            
            total_chapters = novel.get('target_chapters', 50) if novel else 50
            is_volume_end = False
            if context.get('current_volume'):
                vol = context['current_volume']
                if vol.get('end_chapter') and chapter_number >= vol.get('end_chapter', 0):
                    is_volume_end = True
            rhythm_type = detect_chapter_rhythm(chapter_number, total_chapters, is_volume_end)
            context['rhythm_type'] = rhythm_type
            
            llm_client_for_hygiene = self.llm_router.get_client("context_hygiene")
            context = await ContextHygienePipeline.apply_pipeline(
                context=context,
                chapter_number=chapter_number,
                novel_id=novel_id,
                llm_client=llm_client_for_hygiene
            )
            logger.info(f"[Lifecycle:{task_id}] 上下文卫生管道执行完成")

            # Phase 2.5: PlannerAgent — 生成章节意图
            try:
                from web.api.services.agents import PlannerAgent
                planner = PlannerAgent(llm_client=self.llm_router.get_client("monitoring"))
                chapter_plan = await planner.plan_chapter(chapter_number, context)
                context['chapter_plan'] = chapter_plan
                logger.info(f"[Lifecycle:{task_id}] PlannerAgent: {chapter_plan.get('chapter_intent', '无意图')}")

                plan_injection = ""
                if chapter_plan.get('reader_experience'):
                    plan_injection += f"**读者预期感受**：{chapter_plan['reader_experience']}\n"
                key_scenes = chapter_plan.get('key_scenes', [])
                if key_scenes:
                    plan_injection += "**段落创作意图**：\n"
                    for ks in key_scenes[:5]:
                        scene_desc = ks.get('scene', '')
                        reaction = ks.get('reader_reaction', '')
                        technique = ks.get('technique', '')
                        if scene_desc:
                            line = f"- {scene_desc}"
                            if reaction:
                                line += f" → 让读者{reaction}"
                            if technique:
                                line += f"（{technique}）"
                            plan_injection += line + "\n"
                if plan_injection:
                    context['author_intent_injection'] = plan_injection
            except Exception as e:
                logger.debug(f"PlannerAgent跳过: {e}")

            outline_text = context.get('outline', {}).get('outline', '') if context.get('outline') else ''
            if outline_text and chapter_number > 5:
                try:
                    repetitions = await self._check_plot_repetition(outline_text, chapter_number, context)
                    if repetitions:
                        context['plot_repetition_warning'] = (
                            "⚠️ 以下桥段与已有章节相似，请避免复读：\n"
                            + "\n".join(f"- {r}" for r in repetitions)
                        )
                        logger.info(f"[Lifecycle:{task_id}] 桥段复读检测发现{len(repetitions)}个相似桥段")
                except Exception as e:
                    logger.warning(f"桥段复读检测异常: {e}")

            # Phase 3: AI生成
            self._update_task_phase(task_id, "generating")
            if quality_feedback:
                context['quality_feedback'] = quality_feedback
            chapter_data = await self._call_ai_api(
                novel_id=novel_id,
                chapter_number=chapter_number,
                context=context
            )
            
            if not chapter_data:
                raise Exception("AI生成失败")
            
            # Phase 3.1: 字数自适应补全
            content = chapter_data.get('content', '')
            min_word_count = int(self.config.chapter_length * 0.8)
            if content and len(content) < min_word_count:
                logger.info(f"[Lifecycle:{task_id}] 字数不足（{len(content)}/{min_word_count}），启动自适应续写")
                try:
                    continuation = await self._auto_continue_chapter(
                        content, context, chapter_number, task_id
                    )
                    if continuation:
                        chapter_data['content'] = content + '\n\n' + continuation
                        chapter_data['word_count'] = len(chapter_data['content'])
                        logger.info(f"[Lifecycle:{task_id}] 续写完成，总字数: {chapter_data['word_count']}")
                except Exception as e:
                    logger.warning(f"自适应续写失败: {e}")
            
            # Phase 3.5: 章末规则审查（正则快速检查，<0.1秒）
            content = chapter_data.get('content', '')
            if content:
                rule_issues = self._rule_based_audit(content, context)
                critical_rule_issues = [i for i in rule_issues if i.get('severity') == 'critical']
                if critical_rule_issues and retry_count < 1:
                    feedback = "【章末规则审查发现严重问题】\n"
                    for i in critical_rule_issues:
                        feedback += f"- {i['description']}\n"
                    feedback += "\n请修正以上问题后重新生成。禁止出现上述错误。"
                    logger.warning(f"[Lifecycle:{task_id}] 规则审查发现{len(critical_rule_issues)}个严重问题，触发retry")
                    self._cleanup_task(task_id)
                    return await self.generate_single_chapter(
                        chapter_number, novel_id,
                        retry_count=retry_count + 1,
                        quality_feedback=feedback
                    )
                elif rule_issues:
                    logger.info(f"[Lifecycle:{task_id}] 规则审查发现{len(rule_issues)}个问题（无critical），继续流程")

            # Phase 4: 质量检查
            self._update_task_phase(task_id, "quality_check")
            self_check_result = None
            if self.config.enable_quality_check:
                quality = await self._check_quality(chapter_data, context, chapter_number)
                self.quality_results[chapter_number] = quality

                critical_issues = [i for i in quality.detailed_issues if getattr(i, 'severity', '') == 'critical']
                if critical_issues and retry_count < self.config.max_retries:
                    logger.info(f"[Lifecycle:{task_id}] 发现{len(critical_issues)}个严重问题，启动Agent协作修订")
                    chapter_data = await self._agent_collaborative_revise(
                        chapter_data, context, quality.detailed_issues
                    )
                    quality = await self._check_quality(chapter_data, context, chapter_number)
                    self.quality_results[chapter_number] = quality
                
                if quality.overall_score < self._quality_threshold and retry_count < self.config.max_retries:
                    logger.warning(
                        f"[Lifecycle:{task_id}] 质量较低({quality.overall_score:.1f})，"
                        f"准备重试 ({retry_count + 1}/{self.config.max_retries})"
                    )
                    feedback = (
                        f"【质量反馈】上次生成评分仅{quality.overall_score:.1f}分，需改进：\n"
                        f"- AI感评分: {quality.ai_score:.1f}/10\n"
                        f"- 连贯性: {quality.coherence_score:.1f}/10\n"
                        f"- 一致性: {quality.consistency_score:.1f}/10\n"
                        f"请特别注意降低AI痕迹、增强情节连贯性、保持角色一致性。"
                    )
                    self._cleanup_task(task_id)
                    return await self.generate_single_chapter(
                        chapter_number, novel_id, retry_count + 1, quality_feedback=feedback
                    )
                
                if quality.overall_score < self._quality_self_check_threshold:
                    self_check_result = await self._ai_self_check(
                        chapter_data, chapter_number, context
                    )
            
            # Phase 5: 保存结果
            self._update_task_phase(task_id, "saving")

            # Phase 4.5: NormalizerAgent — 调整字数/节奏/段落
            try:
                from web.api.services.agents import NormalizerAgent
                normalizer = NormalizerAgent()
                norm_result = await normalizer.normalize(
                    chapter_data.get('content', ''),
                    target_length=self.config.chapter_length,
                    rhythm_type=rhythm_type
                )
                if norm_result.get('was_fixed') and norm_result.get('fixed_content'):
                    chapter_data['content'] = norm_result['fixed_content']
                    chapter_data['word_count'] = len(norm_result['fixed_content'])
                    logger.info(f"[Lifecycle:{task_id}] NormalizerAgent: 修复{len(norm_result.get('issues', []))}个问题")
                elif norm_result.get('issues'):
                    logger.debug(f"[Lifecycle:{task_id}] NormalizerAgent: 发现{len(norm_result['issues'])}个问题但无需修复")
            except Exception as e:
                logger.debug(f"NormalizerAgent跳过: {e}")

            # Phase 4.6: 风格内化润色（仅AI感超标时触发）
            try:
                if quality and quality.ai_score > 6.0:
                    from web.api.services.quality_prompts import HUMANIZE_PROMPT
                    ref_style = context.get('reference_styles', '')
                    if not ref_style:
                        ref_style = context.get('reference_style', '')
                    if ref_style.startswith('##'):
                        ref_style = ref_style[len('## 参考风格（请模仿以下风格特征创作）\n'):]
                    humanize_prompt = HUMANIZE_PROMPT.format(
                        text=chapter_data.get('content', ''),
                        reference_style=ref_style[:800] if ref_style else "自然流畅的网文风格"
                    )
                    polished = await asyncio.get_running_loop().run_in_executor(
                        None,
                        lambda: self.llm_router.get_client("generation").generate_text(
                            prompt=humanize_prompt,
                            system_prompt="你是一位经验丰富的网文编辑，擅长让AI生成的文字更像真人写的。",
                            max_tokens=int(self.config.chapter_length * 1.2),
                            temperature=0.3,
                            affinity_key=f"novel_{self.config.novel_id}"
                        )
                    )
                    if polished and len(polished) > len(chapter_data.get('content', '')) * 0.7:
                        chapter_data['content'] = polished
                        chapter_data['word_count'] = len(polished)
                        logger.info(f"[Lifecycle:{task_id}] 风格内化润色完成（AI感{quality.ai_score:.1f}>6.0）")
            except Exception as e:
                logger.debug(f"风格内化润色跳过: {e}")

            await self._save_chapter(novel_id, chapter_number, chapter_data)
            
            if self_check_result:
                await self._save_self_check_result(
                    novel_id, chapter_number, self_check_result
                )

            try:
                from web.api.services.memory_system import NovelMemorySystem
                memory = NovelMemorySystem(novel_id)
                content = chapter_data.get('content', '')
                if content:
                    await memory.update_speech_samples(chapter_number, content)
            except Exception as e:
                logger.warning(f"对白样本更新失败: {e}")

            # Phase 6: 更新统计
            tokens_used = chapter_data.get('tokens_used', 0)
            self.total_tokens_used += tokens_used
            
            self._update_task_phase(task_id, "completed")
            logger.info(f"[Lifecycle:{task_id}] ✅ 第{chapter_number}章生成成功")
            
            result = {
                "chapter_number": chapter_number,
                "title": chapter_data.get('title', ''),
                "word_count": chapter_data.get('word_count', 0),
                "quality_score": self.quality_results.get(chapter_number),
                "tokens_used": tokens_used
            }
            
            if self_check_result:
                result["self_check"] = self_check_result
            
            return result
        
        except Exception as e:
            logger.error(f"[Lifecycle:{task_id}] ❌ 第{chapter_number}章生成失败: {e}")
            
            if self.config.auto_retry and retry_count < self.config.max_retries:
                logger.info(f"[Lifecycle:{task_id}] 准备重试 ({retry_count + 1}/{self.config.max_retries})")
                await asyncio.sleep(2)
                self._cleanup_task(task_id)
                return await self.generate_single_chapter(
                    chapter_number, novel_id, retry_count + 1
                )
            
            return None
        
        finally:
            self._cleanup_task(task_id)
    
    async def _get_generation_context(
        self,
        novel_id: str,
        chapter_number: int
    ) -> Optional[Dict]:
        """获取生成上下文（HEMA+ Truth记忆架构）"""
        try:
            novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
            if not novel:
                return None
            novel = dict(novel)

            outline = await async_fetch_one(
                "SELECT * FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                (novel_id, chapter_number)
            )

            from web.api.services.memory_system import NovelMemorySystem
            memory = NovelMemorySystem(novel_id)

            truth_existing = memory.get_all_truth_files()
            if not truth_existing:
                characters = await async_fetch_all("SELECT * FROM characters WHERE novel_id = ?", (novel_id,))
                await memory.init_truth_files(novel, [dict(c) for c in characters])

            memory_context = await memory.build_context(chapter_number)

            reference_styles = ""
            try:
                genre = novel.get('genre', '')
                ref_ids_str = novel.get('reference_ids', '')
                ref_ids = [rid.strip() for rid in ref_ids_str.split(',') if rid.strip()] if ref_ids_str else None
                refs = await search_references_for_generation(
                    genre=genre,
                    reference_ids=ref_ids,
                    limit=3,
                )
                total_chapters = novel.get('target_chapters', 50)
                is_volume_end = False
                rhythm_type_for_ref = detect_chapter_rhythm(chapter_number, total_chapters, is_volume_end)
                reference_styles = format_reference_styles(refs, rhythm_type=rhythm_type_for_ref)
            except Exception as e:
                logger.warning(f"参考风格检索失败: {e}")

            volume_info = None
            vol_row = await async_fetch_one(
                "SELECT * FROM volumes WHERE novel_id = ? AND start_chapter <= ? AND end_chapter >= ?",
                (novel_id, chapter_number, chapter_number)
            )
            if vol_row:
                volume_info = dict(vol_row)

            volume_summary = None
            if volume_info and volume_info.get('volume_number', 0) > 1:
                prev_vol = await async_fetch_one(
                    "SELECT summary FROM volumes WHERE novel_id = ? AND volume_number = ? AND summary IS NOT NULL",
                    (novel_id, volume_info['volume_number'] - 1)
                )
                if prev_vol and prev_vol['summary']:
                    volume_summary = prev_vol['summary']

            story_arcs = []
            arc_rows = await async_fetch_all(
                "SELECT * FROM story_arcs WHERE novel_id = ? AND status = 'active'",
                (novel_id,)
            )
            story_arcs = [dict(r) for r in arc_rows]

            from web.api.services.memory_system import TokenBudgetManager
            budget_mgr = TokenBudgetManager(total_budget=128000)

            truth_data = memory_context.get('truth_files', {})
            if outline:
                outline_text = outline.get('outline', '') or outline.get('content', '') or ''
                truth_data['_outline_text'] = outline_text

            formatted = NovelMemorySystem.format_truth_files_for_prompt(
                truth_data,
                budget_manager=budget_mgr
            )

            outline_text = ""
            if outline:
                outline_text = outline.get('outline', '') or outline.get('content', '') or ''
            formatted['lorebook_injection'] = formatted.get('lorebook_injection', '')

            episodic = memory_context.get('episodic', {})
            previous_summary = ""
            if episodic.get('far'):
                previous_summary += f"【已完成卷摘要】\n{episodic['far']}\n\n"
            if episodic.get('mid'):
                previous_summary += f"【中期记忆】\n{episodic['mid']}\n\n"
            if episodic.get('recent'):
                previous_summary += f"【近期章节摘要】\n{episodic['recent']}"
            previous_summary = budget_mgr.allocate('previous_summary', previous_summary)

            if chapter_number > 5:
                try:
                    lookback = min(20, chapter_number - 1)
                    mid_chapters = await async_fetch_all(
                        "SELECT chapter_number, title, content FROM chapters WHERE novel_id = ? AND chapter_number < ? AND chapter_number >= ? ORDER BY chapter_number DESC LIMIT 10",
                        (novel_id, chapter_number, chapter_number - lookback)
                    )
                    if mid_chapters:
                        mid_chapters = [dict(r) for r in mid_chapters]
                        collapsed = ContextHygienePipeline.run_collapse(mid_chapters, limit=8)
                        if collapsed:
                            previous_summary += f"\n\n【紧邻前文压缩】\n{collapsed}"
                except Exception as e:
                    logger.warning(f"操作失败: {e}")

            prev_chapter_excerpt = ""
            if chapter_number > 1:
                try:
                    from web.database import fetch_one
                    prev_ch = await async_fetch_one(
                        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ? ORDER BY chapter_number DESC LIMIT 1",
                        (novel_id, chapter_number - 1)
                    )
                    if prev_ch and prev_ch.get('content'):
                        content = prev_ch['content']
                        excerpt_len = min(800, len(content))
                        prev_chapter_excerpt = content[-excerpt_len:] if len(content) > excerpt_len else content
                except Exception as e:
                    logger.warning(f"获取前文原文片段失败: {e}")

            return {
                "novel": novel,
                "outline": dict(outline) if outline else None,
                "characters": [],
                "previous_summary": previous_summary,
                "memories": [],
                "volume_info": volume_info,
                "volume_summary": volume_summary,
                "story_arcs": story_arcs,
                "reference_styles": reference_styles,
                "prev_chapter_excerpt": prev_chapter_excerpt,
                "foreshadowing_reminder": formatted.get('foreshadowing_reminder', ''),
                "character_states_text": formatted.get('characters_info', ''),
                "compact_memory": budget_mgr.allocate('compact_memory', memory_context.get('compact', '')),
                "resource_constraints": formatted.get('resource_constraints', ''),
                "emotional_direction": formatted.get('emotional_direction', ''),
                "main_promise_check": formatted.get('main_promise_check', ''),
                "world_setting_enhanced": formatted.get('world_setting_enhanced', ''),
                "vector_recall": memory_context.get('vector_recall', ''),
                "truth_files": memory_context.get('truth_files', {}),
                "budget_report": budget_mgr.get_report(),
            }
        except Exception as e:
            logger.error(f"获取生成上下文失败: {e}")
            return None

    async def _get_previous_summary(
        self,
        novel_id: str,
        current_chapter: int
    ) -> str:
        """获取前文章节摘要"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                context_window = self.config.context_window if hasattr(self.config, 'context_window') else 3
                
                cursor.execute("""
                    SELECT chapter_number, title, content
                    FROM chapters
                    WHERE novel_id = ? AND chapter_number < ?
                    ORDER BY chapter_number DESC
                    LIMIT ?
                """, (novel_id, current_chapter, context_window))
                
                chapters = cursor.fetchall()
            
            if not chapters:
                return "这是第一章，无需前文上下文。"
            
            summaries = []
            for ch in reversed(chapters):
                content_preview = ch['content'][:300] if ch['content'] else ''
                summaries.append(
                    f"第{ch['chapter_number']}章《{ch['title']}》：{content_preview}..."
                )
            
            return "\n\n".join(summaries)
        except Exception as e:
            logger.error(f"获取前文摘要失败: {e}")
            return "这是第一章，无需前文上下文。"

    async def _auto_continue_chapter(
        self,
        existing_content: str,
        context: Dict,
        chapter_number: int,
        task_id: str
    ) -> Optional[str]:
        """字数不足时自适应续写章节"""
        target_length = self.config.chapter_length
        current_length = len(existing_content)
        needed = target_length - current_length

        if needed < 200:
            return None

        rhythm_type = context.get('rhythm_type', 'transition')
        last_500 = existing_content[-500:] if len(existing_content) > 500 else existing_content

        prompt = f"""请续写以下章节内容。当前章节字数不足，需要再写约{needed}字。

**重要规则**：
1. 必须从上文最后一个场景自然延续，不能重复已写内容
2. 续写部分必须推进剧情，不能只是情绪渲染
3. 章尾必须留下钩子（悬念/危机/新信息）
4. 节奏类型：{rhythm_type}，续写要符合该节奏的情绪曲线
5. 禁止使用AI痕迹词（心中一紧、嘴角微微上扬、深吸一口气等）

**上文末尾**：
{last_500}

请直接续写正文，不要加标题或分隔符："""

        try:
            llm_client = self.llm_router.get_client("writing")
            loop = asyncio.get_running_loop()
            continuation = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=prompt,
                    max_tokens=min(needed + 500, 3000),
                    temperature=0.85,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
            )
            if continuation and len(continuation.strip()) > 100:
                return continuation.strip()
        except Exception as e:
            logger.warning(f"续写API调用失败: {e}")

        return None

    async def _call_ai_api(
        self,
        novel_id: str,
        chapter_number: int,
        context: Dict
    ) -> Optional[Dict]:
        """调用AI API生成章节 - 使用PromptAssembler管道架构"""
        try:
            outline_text = context['outline']['outline'] if context['outline'] else ''
            characters_info = context.get('character_states_text', '')
            if not characters_info:
                characters_info = "\n".join([
                    self._format_character_info(ch) for ch in context.get('characters', [])[:5]
                ])
            
            volume_context = ""
            if context.get('volume_info'):
                vol = context['volume_info']
                volume_context = f"\n【当前卷信息】\n卷名：{vol.get('title', '')}\n卷大纲：{vol.get('outline', '')}\n"
            
            if context.get('volume_summary'):
                volume_context += f"\n【上一卷摘要】\n{context['volume_summary']}\n"
            
            story_arcs_info = ""
            if context.get('story_arcs'):
                arcs = [f"- {arc['arc_name']}（{arc.get('arc_type', '主线')}）：{arc.get('description', '')}" for arc in context['story_arcs'][:5]]
                story_arcs_info = "\n【活跃故事线】\n" + "\n".join(arcs) + "\n"
            
            reference_style = ""
            if context.get('reference_styles'):
                reference_style = "## 参考风格（请模仿以下风格特征创作）\n" + context['reference_styles']

            style_anchor_from_prev = ""
            if context.get('prev_chapter_excerpt'):
                excerpt = context['prev_chapter_excerpt']
                style_anchor_from_prev = (
                    "\n## ⚠️ 风格锚定（必须严格保持与以下前文一致的写作风格）\n"
                    "以下是本书上一章的结尾段落。你的续写必须在语言风格、句式节奏、\n"
                    "描写方式、对话风格上与这段文字保持高度一致，不能出现任何风格跳跃：\n\n"
                    f"> {excerpt}\n\n"
                    "⚠️ 关键要求：你的写作风格、用词习惯、叙述视角必须与上述段落完全一致！\n"
                )
            
            genre = context['novel'].get('genre', '玄幻')
            chapter_title = context['outline'].get('title', f'第{chapter_number}章') if context['outline'] else f'第{chapter_number}章'
            
            total_chapters = context['novel'].get('target_chapters', 50) or 50
            is_volume_end = False
            if context.get('volume_info'):
                vol = context['volume_info']
                if vol.get('end_chapter') and chapter_number >= vol['end_chapter']:
                    is_volume_end = True
            is_volume_start = False
            if context.get('volume_info'):
                vol = context['volume_info']
                if vol.get('start_chapter') and chapter_number <= vol['start_chapter']:
                    is_volume_start = True
            
            foreshadowing_reminder = context.get('foreshadowing_reminder', '')
            character_states = context.get('character_states_text', '')
            
            writing_style = context['novel'].get('writing_style', '')
            custom_rules = context['novel'].get('custom_rules', '')
            thrill_density = context['novel'].get('thrill_density', '')
            
            assembled = PromptAssembler.assemble_chapter_prompt(
                chapter_num=chapter_number,
                chapter_title=chapter_title,
                genre=genre,
                world_setting=context['novel'].get('world_setting', '') or context['novel'].get('description', '暂无'),
                outline=outline_text or '自由发挥',
                characters_info=characters_info or '暂无角色设定',
                previous_summary=context['previous_summary'],
                reference_style=reference_style,
                volume_context=volume_context,
                story_arcs_info=story_arcs_info,
                word_count=self.config.chapter_length,
                total_chapters=total_chapters,
                is_volume_end=is_volume_end,
                is_volume_start=is_volume_start,
                foreshadowing_reminder=foreshadowing_reminder,
                character_states=character_states,
                writing_style=writing_style,
                custom_rules=custom_rules,
                thrill_density=thrill_density,
                compact_memory=context.get('compact_memory', ''),
                resource_constraints=context.get('resource_constraints', ''),
                emotional_direction=context.get('author_intent_injection', '') + context.get('emotional_direction', ''),
                main_promise_check=context.get('main_promise_check', ''),
                world_setting_enhanced=context.get('world_setting_enhanced', ''),
                plot_repetition_warning=context.get('plot_repetition_warning', ''),
                style_anchor_from_prev=style_anchor_from_prev
            )
            
            prompt = assembled['full_prompt']
            system_prompt = assembled['system_prompt']
            
            logger.info(f"Prompt组装完成: 稳定前缀={len(assembled['static_prefix'])}字, "
                       f"动态区={len(assembled['dynamic_zone'])}字, "
                       f"预估Token={assembled['sections']['estimated_tokens']}")
            
            llm_client = self.llm_router.get_client("chapter_generation")
            
            loop = asyncio.get_running_loop()
            content = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=self.config.creativity,
                    max_tokens=self.config.chapter_length * 2,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
            )
            
            if not content:
                logger.error("AI返回为空")
                return None
            
            tokens_used = len(content)
            
            title = chapter_title if chapter_title != f'第{chapter_number}章' else f"第{chapter_number}章"
            if '\n' in content:
                lines = content.split('\n')
                first_line = lines[0].strip()
                if first_line and 1 < len(first_line) < 50:
                    if title == f"第{chapter_number}章":
                        title = first_line
                    content = '\n'.join(lines[1:])
            
            content = content.strip()
            if not content:
                logger.error("AI返回内容为空（去除首行后）")
                return None
            
            word_count = len(content)
            
            return {
                "title": title,
                "content": content,
                "word_count": word_count,
                "tokens_used": tokens_used
            }
        
        except Exception as e:
            logger.error(f"AI API调用失败: {e}")
            return None
    
    async def _check_quality(
        self,
        chapter_data: Dict,
        context: Dict,
        chapter_number: int = 0
    ) -> ChapterQuality:
        """质量检查 - 真实计算版"""
        content = chapter_data.get('content', '')
        word_count = chapter_data.get('word_count', 0)
        
        ai_indicators = [
            '首先', '其次', '最后', '总之', '综上所述', '总而言之',
            '值得注意的是', '显而易见', '毫无疑问', '值得一提的是',
            '不禁', '竟然', '居然', '心中暗想', '暗自思忖',
            '与此同时', '话分两头', '且说', '话说回来'
        ]
        ai_count = sum(1 for indicator in ai_indicators if indicator in content)
        ai_score = max(0, 100 - (ai_count * 10))
        
        template_patterns = [
            '嘴角微微上扬', '眼中闪过一丝',
            '心中一震', '倒吸一口凉气',
            '话音刚落', '话音未落'
        ]
        template_count = sum(1 for p in template_patterns if p in content)
        if template_count > 3:
            ai_score = max(0, ai_score - 15)
        
        coherence_score = self._calc_coherence(content, context)
        
        consistency_score = self._calc_consistency(content, context)
        
        has_change = any(kw in content for kw in [
            '突然', '然而', '但是', '可是', '不料', '谁知',
            '就在这时', '就在此刻', '就在此时'
        ])
        has_hook = any(kw in content[-500:] for kw in [
            '？', '！', '……', '——', '却不知道', '并不知道',
            '殊不知', '谁能想到', '然而', '但是', '就在'
        ])
        
        serial_quality_bonus = 0
        if has_change:
            serial_quality_bonus += 5
        if has_hook:
            serial_quality_bonus += 5
        if word_count >= self.config.chapter_length * 0.8:
            serial_quality_bonus += 5
        
        overall_score = (ai_score * 0.3 + coherence_score * 0.2 + consistency_score * 0.2 + 
                        min(100, serial_quality_bonus * 5 + 60) * 0.3)
        
        issues = []
        if word_count < self.config.chapter_length * 0.7:
            issues.append(f"字数不足（{word_count}/{self.config.chapter_length}）")
        if ai_score < 60:
            issues.append("AI感较强，建议人工润色")
        if not has_change:
            issues.append("章节缺乏变化点，可能读起来平淡")
        if not has_hook:
            issues.append("章尾缺少钩子，读者可能没有继续读的动力")
        if template_count > 5:
            issues.append("模板化表达过多，建议增加个性化描写")
        if coherence_score < 70:
            issues.append("章节连贯性不足，前后文衔接可能有问题")
        if consistency_score < 70:
            issues.append("角色行为一致性不足，可能偏离角色设定")

        truth_files = context.get('truth_files', {})
        detailed_issues = []

        character_matrix = truth_files.get('character_matrix', {})
        characters = character_matrix.get('characters', [])
        knowledge_warnings = []
        for ch in characters:
            name = ch.get('name', '')
            knowledge = ch.get('knowledge_boundary', [])
            if name and knowledge and name in content:
                for k in knowledge:
                    if k and k in content:
                        evidence = _extract_evidence(content, k, 40)
                        knowledge_warnings.append(f"{name}可能不应知道「{k}」")
                        detailed_issues.append(QualityIssue(
                            category="characterization",
                            subcategory="knowledge_conflict",
                            severity="warning",
                            description=f"{name}可能不应知道「{k}」",
                            evidence=evidence,
                            suggestion=f"检查{name}是否通过合理途径获知此信息"
                        ))
        if knowledge_warnings:
            issues.append(f"知识边界矛盾：{'；'.join(knowledge_warnings[:3])}")

        for ch in characters:
            name = ch.get('name', '')
            personality = ch.get('personality', '')
            if name and personality and name in content:
                char_lines = [l for l in content.split('\n') if name in l]
                if char_lines:
                    quiet_traits = ['冷酷', '沉默', '寡言', '冷漠', '沉稳']
                    loud_traits = ['热情', '开朗', '活泼', '乐观', '豪爽']
                    has_quiet = any(t in personality for t in quiet_traits)
                    has_loud = any(t in personality for t in loud_traits)
                    exclamations = sum(1 for l in char_lines if '！' in l or '!' in l)
                    if has_quiet and exclamations > len(char_lines) * 0.6:
                        evidence = _extract_evidence(content, name, 60)
                        detailed_issues.append(QualityIssue(
                            category="characterization",
                            subcategory="personality_drift",
                            severity="warning",
                            description=f"{name}性格偏移：设定为{personality[:10]}，但对话过于激动",
                            evidence=evidence,
                            suggestion=f"调整{name}的对话语气，使其符合{personality[:10]}的性格"
                        ))

        resource_ledger = truth_files.get('resource_ledger', {})
        consumed = [it for it in resource_ledger.get('items', []) if it.get('status') == '已消耗']
        resource_warnings = []
        for it in consumed:
            item_name = it.get('name', '')
            if item_name and len(item_name) >= 3:
                use_patterns = [f'拿出{item_name[:3]}', f'取出{item_name[:3]}', f'使用{item_name[:3]}']
                if any(p in content for p in use_patterns):
                    resource_warnings.append(item_name[:6])
                    evidence = _extract_evidence(content, item_name[:3], 50)
                    detailed_issues.append(QualityIssue(
                        category="factual",
                        subcategory="resource_contradiction",
                        severity="critical",
                        description=f"使用了已消耗物品「{item_name}」",
                        evidence=evidence,
                        suggestion=f"移除对{item_name}的使用，或修改其状态为持有"
                    ))
        if resource_warnings:
            issues.append(f"资源矛盾：使用了已消耗物品（{'、'.join(resource_warnings[:3])}）")

        pending_hooks = truth_files.get('pending_hooks', {})
        must_hooks = [h for h in pending_hooks.get('hooks', [])
                      if h.get('urgency') == '必须回收' and h.get('status') in ('planted', 'active')]
        if must_hooks:
            any_advanced = any(h.get('description', '')[:10] in content for h in must_hooks[:3])
            if not any_advanced:
                issues.append(f"有{len(must_hooks)}个必须回收的伏笔未在本章推进")
                for h in must_hooks[:3]:
                    detailed_issues.append(QualityIssue(
                        category="plot",
                        subcategory="foreshadowing_neglect",
                        severity="warning",
                        description=f"必须回收的伏笔未推进：{h.get('description', '')[:20]}",
                        evidence=h.get('seed_excerpt', '')[:60],
                        suggestion=f"在本章中回应或推进此伏笔"
                    ))

        abandoned_hooks = [h for h in pending_hooks.get('hooks', [])
                          if h.get('status') == 'abandoned']
        if len(abandoned_hooks) > 3:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="subplot_fracture",
                severity="info",
                description=f"有{len(abandoned_hooks)}个伏笔被放弃，可能造成副线断裂",
                evidence="",
                suggestion="检查是否有需要回收的副线"
            ))

        world_state = truth_files.get('world_state', {})
        core_rules = world_state.get('core_rules', [])
        if core_rules:
            rule_violations = []
            violation_patterns = ['无视', '打破', '违反', '违背', '突破限制']
            for rule in core_rules[:3]:
                if rule and len(rule) >= 4:
                    if any(vp in content and rule[:4] in content for vp in violation_patterns):
                        rule_violations.append(rule[:10])
                        evidence = _extract_evidence(content, rule[:4], 50)
                        detailed_issues.append(QualityIssue(
                            category="world_rule",
                            subcategory="rule_violation",
                            severity="critical",
                            description=f"世界规则可能被违反：{rule[:20]}",
                            evidence=evidence,
                            suggestion=f"确保角色行为符合世界规则「{rule[:20]}」"
                        ))
            if rule_violations:
                issues.append(f"世界规则可能被违反：{'、'.join(rule_violations)}")

        power_system = world_state.get('power_system', '')
        if power_system and len(power_system) > 10:
            for ch in characters:
                name = ch.get('name', '')
                power = ch.get('current_power', '')
                if name and power and name in content:
                    downgrade_words = ['跌落', '倒退', '退化', '失去修为', '修为尽废']
                    for dw in downgrade_words:
                        if dw in content:
                            idx = content.find(dw)
                            context_fragment = content[max(0, idx - 30):idx + 40]
                            if name in context_fragment:
                                detailed_issues.append(QualityIssue(
                                    category="characterization",
                                    subcategory="power_fluctuation",
                                    severity="warning",
                                    description=f"{name}实力可能无解释地变化",
                                    evidence=context_fragment,
                                    suggestion=f"确保{name}的实力变化有合理的剧情解释"
                                ))
                                break

        trajectory = truth_files.get('emotional_trajectory', {})
        tone_history = trajectory.get('tone_history', [])
        if len(tone_history) >= 2:
            prev_tone = tone_history[-1].get('tone', '')
            prev_tension = tone_history[-1].get('tension', 5)
            if prev_tone:
                calm_keywords = ['轻松', '温馨', '平静', '日常', '欢乐']
                intense_keywords = ['紧张', '绝望', '恐惧', '悲壮', '压抑', '愤怒']
                prev_calm = any(k in prev_tone for k in calm_keywords)
                prev_intense = any(k in prev_tone for k in intense_keywords)
                if prev_calm and prev_tension <= 3:
                    sudden_intense_words = ['突然', '猛然', '骤然', '一瞬间']
                    extreme_emotion_words = ['绝望', '崩溃', '恐惧', '死亡', '毁灭']
                    has_sudden = any(w in content[:len(content)//2] for w in sudden_intense_words)
                    has_extreme = any(w in content[:len(content)//2] for w in extreme_emotion_words)
                    if has_extreme and not has_sudden:
                        evidence = _extract_evidence(content, extreme_emotion_words[0] if any(w in content for w in extreme_emotion_words) else '', 50)
                        detailed_issues.append(QualityIssue(
                            category="characterization",
                            subcategory="tone_discontinuity",
                            severity="warning",
                            description=f"基调突变：前章基调「{prev_tone}」，本章突然出现极端情感",
                            evidence=evidence,
                            suggestion="增加过渡段落，使情感变化更自然"
                        ))

        pacing_score = trajectory.get('pacing_score', 5.0)
        if pacing_score < 3.0:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="pacing_monotony",
                severity="info",
                description=f"节奏评分偏低（{pacing_score}/10），可能节奏过慢",
                evidence="",
                suggestion="增加冲突、转折或新信息来提升节奏"
            ))
        elif pacing_score > 9.0:
            detailed_issues.append(QualityIssue(
                category="plot",
                subcategory="pacing_monotony",
                severity="info",
                description=f"节奏评分偏高（{pacing_score}/10），可能节奏过紧",
                evidence="",
                suggestion="增加喘息空间，让读者消化前文"
            ))
        
        timeline_issues = _check_timeline_consistency(content, truth_files, chapter_number)
        for ti in timeline_issues:
            detailed_issues.append(ti)
            if ti.severity == 'critical':
                issues.append(ti.description)

        try:
            from web.api.services.temporal_knowledge_graph import (
                TemporalKnowledgeGraph, TemporalConflictAnalyzer, ensure_tkg_table
            )
            ensure_tkg_table()
            novel_id = context.get('novel', {}).get('id', '')
            if novel_id:
                tkg = TemporalKnowledgeGraph(novel_id)
                tca = TemporalConflictAnalyzer(tkg, truth_files)
                tca_conflicts = tca.analyze()
                for conflict in tca_conflicts[:5]:
                    detailed_issues.append(QualityIssue(
                        category="timeline",
                        subcategory=conflict.get("type", "tkg_conflict"),
                        severity=conflict.get("severity", "warning"),
                        description=conflict.get("description", ""),
                        evidence="",
                        suggestion=conflict.get("suggestion", ""),
                    ))
                    if conflict.get("severity") == "critical":
                        issues.append(conflict.get("description", ""))
        except Exception as e:
            logger.warning(f"TCA冲突检测失败（不影响生成）: {e}")

        hook_keywords = ['？', '！', '……', '——', '却不知道', '并不知道', '殊不知', '谁能想到', '然而', '但是', '就在', '暗藏', '隐秘']
        hook_count = sum(1 for kw in hook_keywords if kw in content[-500:])
        hook_density = min(1.0, hook_count / 6.0)

        genre_profile = context.get('genre_profile', {})
        genre_cool_keywords = genre_profile.get('cool_point_types', [])
        cool_point_keywords = genre_cool_keywords or ['突破', '升级', '觉醒', '逆袭', '打脸', '获宝', '夺宝', '击败', '碾压', '震惊全场', '实力暴涨', '一剑斩杀']
        cool_count = sum(1 for kw in cool_point_keywords if kw in content)
        cool_point_density = min(1.0, cool_count / 3.0)

        micro_payoff_count = 0
        resolved_hooks = [h for h in pending_hooks.get('hooks', []) if h.get('status') == 'resolved' and h.get('planted_chapter', 0) >= chapter_number - 5]
        micro_payoff_count = len(resolved_hooks)

        debt_count = len([h for h in pending_hooks.get('hooks', []) if h.get('status') in ('planted', 'active')])

        readability_score = int(
            hook_density * 30 +
            cool_point_density * 25 +
            min(micro_payoff_count, 3) / 3 * 20 +
            max(0, 1 - debt_count / 10) * 25
        )

        readability = {
            "hook_density": round(hook_density, 2),
            "cool_point_density": round(cool_point_density, 2),
            "micro_payoff_count": micro_payoff_count,
            "debt_count": debt_count,
            "readability_score": readability_score
        }

        if readability_score < 40:
            issues.append(f"追读力偏低（{readability_score}/100），建议增加钩子或爽点")

        from web.api.services.anti_slop import AntiSlopChecker
        from web.api.services.quality_prompts import detect_chapter_rhythm
        genre = context.get('novel', {}).get('genre', '') or context.get('genre_profile', {}).get('name', '')
        rhythm_type = context.get('rhythm_type', 'transition')
        ref_ids_str = context.get('novel', {}).get('reference_ids', '')
        ref_ids = [rid.strip() for rid in ref_ids_str.split(',') if rid.strip()] if ref_ids_str else []
        slop_checker = AntiSlopChecker(genre=genre, rhythm_type=rhythm_type, reference_ids=ref_ids)
        slop_issues = slop_checker.check(content, context)
        slop_score = slop_checker.get_slop_score(content, context)
        for si in slop_issues:
            detailed_issues.append(QualityIssue(
                category="characterization" if "show_dont_tell" in si.get("type", "") else "factual",
                subcategory=si.get("type", "slop_unknown"),
                severity=si.get("severity", "info"),
                description=si.get("description", ""),
                evidence=si.get("evidence", ""),
                suggestion=si.get("suggestion", "")
            ))
        if slop_score > 0:
            ai_score = max(0, ai_score - slop_score)
            if slop_score > 10:
                issues.append(f"AI痕迹较重（Anti-Slop扣{slop_score:.0f}分），建议润色")

        # 外部AI检测（可选，需配置API Key）
        enable_ai_detection = getattr(self.config, 'enable_ai_detection', False)
        if enable_ai_detection:
            try:
                from web.api.services.ai_detector import AIDetector, AntiDetectionRewriter
                detector_config = {
                    "gptzero_api_key": getattr(self.config, 'gptzero_api_key', ''),
                    "zerogpt_api_key": getattr(self.config, 'zerogpt_api_key', ''),
                    "originality_api_key": getattr(self.config, 'originality_api_key', ''),
                }
                detector = AIDetector(detector_config)
                detection_result = await detector.detect(content)
                if detection_result.is_ai and detection_result.ai_probability > 0.5:
                    ai_score = max(0, ai_score - int(detection_result.ai_probability * 15))
                    issues.append(f"外部AI检测：AI概率{detection_result.ai_probability:.0%}（{detection_result.provider}）")
                    detailed_issues.append(QualityIssue(
                        category="factual",
                        subcategory="ai_detection_external",
                        severity="warning",
                        description=f"外部AI检测判定为AI生成（概率{detection_result.ai_probability:.0%}，提供商：{detection_result.provider}）",
                        evidence=f"检测详情：{detection_result.details}",
                        suggestion="建议使用反检测改写管线降低AI痕迹"
                    ))
            except Exception as e:
                logger.debug(f"外部AI检测跳过: {e}")

        return ChapterQuality(
            ai_score=ai_score,
            coherence_score=coherence_score,
            consistency_score=consistency_score,
            overall_score=overall_score,
            issues=issues,
            detailed_issues=detailed_issues,
            readability=readability
        )

    @staticmethod
    def _calc_coherence(content: str, context: Dict) -> float:
        """
        真实计算连贯性分数
        
        检查维度：
        1. 段落间过渡词使用
        2. 前文关键词回引率
        3. 场景连续性
        4. 对话/叙述比例
        """
        score = 70.0
        
        paragraphs = [p.strip() for p in content.split('\n') if p.strip()]
        if len(paragraphs) < 2:
            return 50.0
        
        transition_words = [
            '然而', '但是', '不过', '可是', '因此', '所以',
            '于是', '接着', '随后', '然后', '这时', '此刻',
            '与此同时', '就在这时', '话分两头'
        ]
        transition_count = sum(
            1 for p in paragraphs[1:]
            if any(tw in p[:20] for tw in transition_words)
        )
        transition_ratio = transition_count / max(len(paragraphs) - 1, 1)
        if 0.1 <= transition_ratio <= 0.5:
            score += 10
        elif transition_ratio > 0.5:
            score -= 5
        
        prev_summary = context.get('previous_summary', '')
        if prev_summary and len(prev_summary) > 20:
            def char_bigrams(text):
                return set(text[i:i+2] for i in range(len(text) - 1) if not text[i].isspace() and not text[i+1].isspace())
            prev_bigrams = char_bigrams(prev_summary)
            content_bigrams = char_bigrams(content)
            overlap = prev_bigrams & content_bigrams
            overlap_ratio = len(overlap) / max(len(prev_bigrams), 1)
            if overlap_ratio > 0.02:
                score += min(15, overlap_ratio * 100)
            else:
                score -= 10
        
        dialogue_lines = [p for p in paragraphs if '"' in p or '"' in p or '「' in p or '"' in p]
        dialogue_ratio = len(dialogue_lines) / max(len(paragraphs), 1)
        if 0.15 <= dialogue_ratio <= 0.6:
            score += 5
        elif dialogue_ratio > 0.7:
            score -= 5
        
        outline = context.get('outline', {})
        if outline and outline.get('outline'):
            outline_text = outline['outline']
            outline_bigrams = set(outline_text[i:i+2] for i in range(len(outline_text) - 1) if not outline_text[i].isspace())
            content_bigrams_set = set(content[i:i+2] for i in range(len(content) - 1) if not content[i].isspace())
            outline_overlap = outline_bigrams & content_bigrams_set
            if len(outline_bigrams) > 0 and len(outline_overlap) / len(outline_bigrams) > 0.05:
                score += 5
        
        return min(100, max(0, score))

    @staticmethod
    def _calc_consistency(content: str, context: Dict) -> float:
        """
        真实计算一致性分数

        检查维度：
        1. 角色名是否出现且行为匹配
        2. 角色语言标记是否一致
        3. 世界观术语一致性
        4. 实力一致性（对比 character_matrix）
        5. 资源一致性（对比 resource_ledger）
        """
        score = 70.0

        truth_files = context.get('truth_files', {})
        character_matrix = truth_files.get('character_matrix', {})
        characters = character_matrix.get('characters', [])
        if not characters:
            characters = context.get('characters', [])
        if not characters:
            return 75.0

        mentioned_chars = []
        for ch in characters:
            name = ch.get('name', '')
            if name and name in content:
                mentioned_chars.append(ch)

        if mentioned_chars:
            score += min(15, len(mentioned_chars) * 5)
        else:
            score -= 10

        for ch in mentioned_chars:
            speech_habits = ch.get('speech_habits', '')
            if speech_habits:
                habit_words = [w.strip() for w in speech_habits.replace('，', ',').split(',') if w.strip()]
                has_habit = any(h in content for h in habit_words if len(h) >= 2)
                if has_habit:
                    score += 3
                else:
                    score -= 2

            personality = ch.get('personality', '')
            if personality:
                negative_traits = ['冷酷', '沉默', '寡言', '冷漠']
                positive_traits = ['热情', '开朗', '活泼', '乐观']
                has_negative = any(t in personality for t in negative_traits)
                has_positive = any(t in personality for t in positive_traits)

                char_dialogues = []
                for line in content.split('\n'):
                    if ch.get('name', '') in line and ('"' in line or '"' in line):
                        char_dialogues.append(line)

                if char_dialogues:
                    if has_negative:
                        exclamations = sum(1 for d in char_dialogues if '！' in d or '!' in d)
                        if exclamations > len(char_dialogues) * 0.5:
                            score -= 3
                    if has_positive:
                        exclamations = sum(1 for d in char_dialogues if '！' in d or '!' in d)
                        if exclamations < len(char_dialogues) * 0.2:
                            score -= 2

            power = ch.get('current_power', '')
            name = ch.get('name', '')
            if name and power and name in content:
                downgrade_words = ['跌落', '倒退', '退化', '失去修为', '修为尽废']
                if any(w in content for w in downgrade_words):
                    score -= 5

        novel = context.get('novel', {})
        genre = novel.get('genre', '')
        if genre:
            genre_keywords = {
                '玄幻': ['修炼', '灵气', '功法', '境界', '丹药'],
                '都市': ['公司', '总裁', '合同', '会议', '项目'],
                '仙侠': ['飞剑', '道法', '仙器', '渡劫', '灵根'],
                '科幻': ['量子', '星舰', 'AI', '基因', '虫洞']
            }
            keywords = genre_keywords.get(genre, [])
            if keywords:
                keyword_hits = sum(1 for k in keywords if k in content)
                if keyword_hits > 0:
                    score += min(10, keyword_hits * 3)

        resource_ledger = truth_files.get('resource_ledger', {})
        consumed = [it for it in resource_ledger.get('items', []) if it.get('status') == '已消耗']
        for it in consumed:
            item_name = it.get('name', '')
            if item_name and len(item_name) >= 3:
                use_patterns = [f'拿出{item_name[:3]}', f'取出{item_name[:3]}', f'使用{item_name[:3]}']
                if any(p in content for p in use_patterns):
                    score -= 10

        return min(100, max(0, score))
    
    async def _save_chapter(
        self,
        novel_id: str,
        chapter_number: int,
        chapter_data: Dict
    ):
        """保存章节到数据库"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id FROM chapters 
                    WHERE novel_id = ? AND chapter_number = ?
                """, (novel_id, chapter_number))
                
                existing = cursor.fetchone()
                
                if existing:
                    cursor.execute("""
                        UPDATE chapters
                        SET title = ?, content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE novel_id = ? AND chapter_number = ?
                    """, (
                        chapter_data['title'],
                        chapter_data['content'],
                        chapter_data['word_count'],
                        novel_id,
                        chapter_number
                    ))
                else:
                    import uuid
                    chapter_id = f"{novel_id}_ch{chapter_number}_{uuid.uuid4().hex[:8]}"
                    
                    cursor.execute("""
                        INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        chapter_id,
                        novel_id,
                        chapter_number,
                        chapter_data['title'],
                        chapter_data['content'],
                        chapter_data['word_count']
                    ))
            
            logger.info(f"第{chapter_number}章已保存到数据库")
            
            try:
                from web.api.services.memory_system import NovelMemorySystem
                memory = NovelMemorySystem(novel_id)
                await memory.post_chapter_update(chapter_number, chapter_data['content'])
            except Exception as me:
                logger.warning(f"记忆系统更新失败，回退到旧逻辑: {me}")
                self._extract_character_states(novel_id, chapter_number, chapter_data['content'])
                self._extract_foreshadowing(novel_id, chapter_number, chapter_data['content'])
        except Exception as e:
            logger.error(f"保存章节失败: {e}")

    @staticmethod
    def _extract_character_states(novel_id: str, chapter_number: int, content: str):
        """从生成内容中提取角色状态变化并写入记忆"""
        import json as json_lib
        try:
            characters = fetch_all(
                "SELECT name FROM characters WHERE novel_id = ?", (novel_id,)
            )
            char_names = [ch['name'] for ch in characters if ch.get('name')]
            
            state_keywords = {
                '受伤': ['受伤', '吐血', '重伤', '断臂', '失明'],
                '突破': ['突破', '进阶', '觉醒', '蜕变', '领悟'],
                '获得': ['获得', '得到', '收获', '入手', '掌握'],
                '失去': ['失去', '丧失', '陨落', '牺牲', '被夺'],
                '关系变化': ['结盟', '背叛', '和解', '反目', '认亲']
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
                        (novel_id, memory_key)
                    )
                    if existing:
                        old_data = json_lib.loads(existing['memory_data'])
                        old_changes = old_data.get('changes', {})
                        old_changes.update(changes)
                        new_data = {
                            'character_name': name,
                            'last_updated_chapter': chapter_number,
                            'changes': old_changes
                        }
                    else:
                        new_data = {
                            'character_name': name,
                            'last_updated_chapter': chapter_number,
                            'changes': changes
                        }
                    
                    execute_query(
                        'INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, updated_at) VALUES (?, "character_states", ?, ?, CURRENT_TIMESTAMP)',
                        (novel_id, memory_key, json_lib.dumps(new_data, ensure_ascii=False))
                    )
        except Exception as e:
            logger.warning(f"角色状态提取失败: {e}")

    @staticmethod
    def _extract_foreshadowing(novel_id: str, chapter_number: int, content: str):
        """从生成内容中检测可能的伏笔并写入记忆"""
        import json as json_lib
        try:
            foreshadow_indicators = [
                '神秘', '未知', '似乎', '仿佛', '隐约', '暗藏',
                '不简单', '不寻常', '另有隐情', '背后',
                '意味深长', '若有所思', '欲言又止'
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
                    "source": "auto_extracted"
                }
                execute_query(
                    'INSERT OR REPLACE INTO novel_memory (novel_id, memory_type, memory_key, memory_data, updated_at) VALUES (?, "foreshadowing", ?, ?, CURRENT_TIMESTAMP)',
                    (novel_id, memory_key, json_lib.dumps(fdata, ensure_ascii=False))
                )
        except Exception as e:
            logger.warning(f"伏笔自动提取失败: {e}")
    
    async def _agent_collaborative_revise(self, chapter_data: Dict, context: Dict, issues: list) -> Dict:
        from web.api.services.agents import CriticAgent, EditorAgent, VerifierAgent
        from web.api.services.chapter_engine import apply_patches

        content = chapter_data.get('content', '')
        if not content:
            return chapter_data

        critic = CriticAgent(llm_client=self.llm_router.get_client("critic_evaluation"))
        editor = EditorAgent(llm_client=self.llm_router.get_client("editor_agent"))
        verifier = VerifierAgent(llm_client=self.llm_router.get_client("verifier_check"))

        critic_issues = await critic.evaluate(content, context)
        all_issues = list(issues) + critic_issues

        patches = await editor.generate_patches(content, all_issues)
        if not patches:
            logger.info("Agent协作修订：Editor未生成Patch，跳过修订")
            return chapter_data

        result = apply_patches(content, patches)
        if not result.applied_patches:
            logger.info("Agent协作修订：所有Patch匹配失败，跳过修订")
            return chapter_data

        verification = await verifier.verify(content, result.patched_content, result.applied_patches, all_issues)
        if verification.get('verified', True):
            chapter_data['content'] = result.patched_content
            chapter_data['word_count'] = len(result.patched_content)
            logger.info(f"Agent协作修订完成：应用{len(result.applied_patches)}个Patch，验证通过")
            try:
                from web.api.services.memory_system import NovelMemorySystem
                novel_id = context.get('novel', {}).get('id', '')
                if novel_id:
                    memory = NovelMemorySystem(novel_id)
                    chapter_num = context.get('chapter_number', 1)
                    memory.record_revision(chapter_num, result.applied_patches, mode="agent_collaborative")
            except Exception as e:
                logger.warning(f"修订记忆记录失败: {e}")
        else:
            logger.warning(f"Agent协作修订验证未通过：{verification.get('assessment', '')}")

        return chapter_data

    async def _ai_self_check(
        self,
        chapter_data: Dict,
        chapter_number: int,
        context: Dict
    ) -> Optional[Dict]:
        """AI深度自检 - 证据驱动判定版（Verification Agent）"""
        try:
            content = chapter_data.get('content', '')
            genre = context['novel'].get('genre', '玄幻')
            
            assembled = PromptAssembler.assemble_self_check_prompt(
                content=content,
                chapter_num=chapter_number,
                genre=genre
            )
            
            llm_client = self.llm_router.get_client("self_check")
            loop = asyncio.get_running_loop()
            
            check_result = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=assembled['full_prompt'],
                    system_prompt=assembled['system_prompt'],
                    max_tokens=2000,
                    temperature=0.3,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
            )
            
            if not check_result:
                return None
            
            fail_count = check_result.count("FAIL")
            partial_count = check_result.count("PARTIAL")
            pass_count = check_result.count("PASS")
            
            if "综合判定" in check_result:
                if "FAIL" in check_result.split("综合判定")[1][:50]:
                    overall_rating = "FAIL"
                elif "PARTIAL" in check_result.split("综合判定")[1][:50]:
                    overall_rating = "PARTIAL"
                else:
                    overall_rating = "PASS"
            else:
                if fail_count >= 3:
                    overall_rating = "FAIL"
                elif fail_count >= 1 or partial_count >= 3:
                    overall_rating = "PARTIAL"
                else:
                    overall_rating = "PASS"
            
            return {
                "chapter_number": chapter_number,
                "check_result": check_result,
                "overall_rating": overall_rating,
                "fail_count": fail_count,
                "partial_count": partial_count,
                "pass_count": pass_count,
                "checked_at": datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.warning(f"AI自检失败（不影响生成）: {e}")
            return None
    
    async def _save_self_check_result(
        self,
        novel_id: str,
        chapter_number: int,
        self_check: Dict
    ):
        """保存自检结果到数据库"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                import json as json_lib
                cursor.execute("""
                    SELECT id FROM chapters 
                    WHERE novel_id = ? AND chapter_number = ?
                """, (novel_id, chapter_number))
                chapter = cursor.fetchone()
                
                if not chapter:
                    return
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chapter_self_checks (
                        id TEXT PRIMARY KEY,
                        novel_id TEXT NOT NULL,
                        chapter_number INTEGER NOT NULL,
                        check_result TEXT,
                        overall_rating TEXT,
                        checked_at TEXT,
                        FOREIGN KEY (novel_id) REFERENCES novels(id)
                    )
                """)
                
                cursor.execute("""
                    SELECT id FROM chapter_self_checks 
                    WHERE novel_id = ? AND chapter_number = ?
                """, (novel_id, chapter_number))
                existing = cursor.fetchone()
                
                import uuid
                if existing:
                    cursor.execute("""
                        UPDATE chapter_self_checks
                        SET check_result = ?, overall_rating = ?, checked_at = ?
                        WHERE novel_id = ? AND chapter_number = ?
                    """, (
                        self_check.get('check_result', ''),
                        self_check.get('overall_rating', ''),
                        self_check.get('checked_at', ''),
                        novel_id,
                        chapter_number
                    ))
                else:
                    check_id = f"check_{novel_id}_ch{chapter_number}_{uuid.uuid4().hex[:8]}"
                    cursor.execute("""
                        INSERT INTO chapter_self_checks 
                        (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        check_id,
                        novel_id,
                        chapter_number,
                        self_check.get('check_result', ''),
                        self_check.get('overall_rating', ''),
                        self_check.get('checked_at', '')
                    ))
            
            logger.info(f"第{chapter_number}章自检结果已保存")
        
        except Exception as e:
            logger.warning(f"保存自检结果失败: {e}")

    def get_statistics(self) -> Dict:
        """获取生成统计"""
        estimated_cost = estimate_cost(self.total_tokens_used)
        
        return {
            "total_tokens_used": self.total_tokens_used,
            "estimated_cost": estimated_cost,
            "chapters_generated": len(self.quality_results),
            "average_quality": (
                sum(q.overall_score for q in self.quality_results.values()) / 
                len(self.quality_results) if self.quality_results else 0
            )
        }
    
    async def generate_volume_summary(
        self,
        novel_id: str,
        volume_number: int
    ) -> Optional[str]:
        """生成卷级摘要"""
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT * FROM volumes 
                    WHERE novel_id = ? AND volume_number = ?
                """, (novel_id, volume_number))
                volume = cursor.fetchone()
                
                if not volume:
                    return None
                
                cursor.execute("""
                    SELECT chapter_number, title, content 
                    FROM chapters 
                    WHERE novel_id = ? AND chapter_number >= ? AND chapter_number <= ?
                    ORDER BY chapter_number
                """, (novel_id, volume['start_chapter'], volume['end_chapter']))
                
                chapters = cursor.fetchall()
            
            if not chapters:
                return None
            
            chapter_summaries = []
            for ch in chapters:
                content_preview = ch['content'][:500] if ch['content'] else ''
                chapter_summaries.append(f"第{ch['chapter_number']}章《{ch['title']}》：{content_preview}...")
            
            llm_client = self.llm_router.get_client("context_hygiene")
            loop = asyncio.get_running_loop()
            
            summary = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=f"""请为以下卷的所有章节生成一份简洁的卷级摘要（不超过800字），概括主要剧情发展、角色变化和关键事件：

卷名：{volume['title']}
章节内容：
{chr(10).join(chapter_summaries)}

请生成摘要：""",
                    max_tokens=1500,
                    temperature=0.3,
                    affinity_key=f"novel_{self.config.novel_id}"
                )
            )
            
            if summary:
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE volumes SET summary = ? WHERE novel_id = ? AND volume_number = ?
                    """, (summary, novel_id, volume_number))
            
            return summary
            
        except Exception as e:
            logger.error(f"生成卷级摘要失败: {e}")
            return None
