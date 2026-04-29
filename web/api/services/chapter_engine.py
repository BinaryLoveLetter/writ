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
    RateLimiter,
    estimate_cost,
    VolumeConfig
)
from web.database import get_connection, fetch_one, fetch_all, execute_query
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from llm_client import LLMClient
from web.api.services.quality_prompts import (
    STATIC_SYSTEM_PROMPT,
    SYSTEM_PROMPT_LOW_AI,
    CHAPTER_GENERATION_PROMPT,
    CONSISTENCY_CHECK_PROMPT,
    CHAPTER_SELF_CHECK_PROMPT,
    get_genre_rules_block,
    detect_genre,
    GOLDEN_THREE_RULES,
    CHAPTER_SELF_CHECK_RULES,
    LONG_SERIAL_RULES,
    PromptAssembler,
    CACHE_BOUNDARY,
    detect_chapter_rhythm,
    get_rhythm_template_block,
    CHAPTER_RHYTHM_TEMPLATES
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
        from llm_client import LLMClient
        return LLMClient().count_tokens(text)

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
                loop = asyncio.get_event_loop()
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
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT chapter_number, title, content FROM chapters
                    WHERE novel_id = ? AND chapter_number < ?
                    ORDER BY chapter_number DESC LIMIT 5
                """, (novel_id, chapter_number))
                recent_chapters = [dict(row) for row in cursor.fetchall()]
                conn.close()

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
            conn = None
            try:
                conn = get_connection()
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
                                conn.commit()
            except Exception as e:
                logger.warning(f"Autocompact层执行失败（不影响生成）: {e}")
            finally:
                if conn:
                    try:
                        conn.close()
                    except Exception:
                        pass

        return context


class ChapterGenerationEngine:
    """章节生成引擎"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        self.rate_limiter = RateLimiter(rate_limit=config.api_rate_limit)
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
        except Exception:
            pass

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
            
            llm_client_for_hygiene = LLMClient()
            context = await ContextHygienePipeline.apply_pipeline(
                context=context,
                chapter_number=chapter_number,
                novel_id=novel_id,
                llm_client=llm_client_for_hygiene
            )
            logger.info(f"[Lifecycle:{task_id}] 上下文卫生管道执行完成")
            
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
            
            # Phase 4: 质量检查
            self._update_task_phase(task_id, "quality_check")
            self_check_result = None
            if self.config.enable_quality_check:
                quality = await self._check_quality(chapter_data, context)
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
            await self._save_chapter(novel_id, chapter_number, chapter_data)
            
            if self_check_result:
                await self._save_self_check_result(
                    novel_id, chapter_number, self_check_result
                )
            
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
        """获取生成上下文"""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM novels WHERE id = ?", (novel_id,))
            novel = cursor.fetchone()
            
            if not novel:
                return None
            
            cursor.execute("""
                SELECT * FROM chapter_outlines 
                WHERE novel_id = ? AND chapter_number = ?
            """, (novel_id, chapter_number))
            outline = cursor.fetchone()
            
            cursor.execute("""
                SELECT * FROM characters WHERE novel_id = ?
            """, (novel_id,))
            characters = [dict(row) for row in cursor.fetchall()]
            
            previous_summary = await self._get_previous_summary(
                novel_id, chapter_number
            )
            
            cursor.execute("""
                SELECT * FROM novel_memory WHERE novel_id = ?
                ORDER BY created_at DESC LIMIT 10
            """, (novel_id,))
            memories = [dict(row) for row in cursor.fetchall()]
            
            volume_info = None
            cursor.execute("""
                SELECT * FROM volumes WHERE novel_id = ? 
                AND start_chapter <= ? AND end_chapter >= ?
            """, (novel_id, chapter_number, chapter_number))
            volume_row = cursor.fetchone()
            if volume_row:
                volume_info = dict(volume_row)
            
            volume_summary = None
            if volume_info and volume_info.get('volume_number', 0) > 1:
                cursor.execute("""
                    SELECT summary FROM volumes WHERE novel_id = ? 
                    AND volume_number = ? AND summary IS NOT NULL
                """, (novel_id, volume_info['volume_number'] - 1))
                prev_vol = cursor.fetchone()
                if prev_vol and prev_vol['summary']:
                    volume_summary = prev_vol['summary']
            
            cursor.execute("""
                SELECT * FROM story_arcs WHERE novel_id = ? AND status = 'active'
            """, (novel_id,))
            story_arcs = [dict(row) for row in cursor.fetchall()]
            
            reference_styles = ""
            try:
                genre = dict(novel).get('genre', '') if novel else ''
                if genre:
                    cursor.execute("""
                        SELECT title, style_notes, plot_types FROM "references"
                        WHERE style_notes IS NOT NULL AND style_notes != ''
                        AND plot_types LIKE ?
                        LIMIT 3
                    """, (f'%{genre}%',))
                else:
                    cursor.execute("""
                        SELECT title, style_notes, plot_types FROM "references"
                        WHERE style_notes IS NOT NULL AND style_notes != ''
                        LIMIT 3
                    """)
                refs = cursor.fetchall()
                if refs:
                    ref_parts = []
                    for r in refs:
                        try:
                            import json as json_lib
                            analysis = json_lib.loads(r['style_notes'])
                            ref_parts.append(
                                f"《{r['title']}》({r.get('plot_types', '')})：\n"
                                f"  语言风格：{analysis.get('language_style', '')}\n"
                                f"  节奏特征：{analysis.get('rhythm', '')}\n"
                                f"  角色模式：{analysis.get('character_patterns', '')}\n"
                                f"  剧情模式：{analysis.get('plot_patterns', '')}\n"
                                f"  模仿建议：{analysis.get('imitation_guide', '')}"
                            )
                        except Exception:
                            if r['style_notes']:
                                ref_parts.append(f"《{r['title']}》：{r['style_notes'][:500]}")
                    if ref_parts:
                        reference_styles = "\n\n".join(ref_parts)
            except Exception:
                pass
            
            foreshadowing_reminder = ""
            try:
                cursor.execute("""
                    SELECT memory_data FROM novel_memory
                    WHERE novel_id = ? AND memory_type = 'foreshadowing'
                """, (novel_id,))
                foreshadow_rows = cursor.fetchall()
                active_foreshadows = []
                for row in foreshadow_rows:
                    try:
                        import json as json_lib
                        fdata = json_lib.loads(row['memory_data'])
                        if fdata.get('status') == 'planted' and fdata.get('chapter_planted', 0) < chapter_number:
                            chapters_passed = chapter_number - fdata.get('chapter_planted', 0)
                            urgency = "紧急" if chapters_passed > 10 else "注意" if chapters_passed > 5 else ""
                            if urgency:
                                active_foreshadows.append(
                                    f"[{urgency}] {fdata.get('description', '')} (第{fdata.get('chapter_planted', '?')}章埋下)"
                                )
                    except Exception:
                        pass
                if active_foreshadows:
                    foreshadowing_reminder = "【重要伏笔提醒】\n以下伏笔需要在后续章节中回收或呼应：\n" + "\n".join(active_foreshadows[:5])
            except Exception:
                pass
            
            character_states_text = ""
            try:
                cursor.execute("""
                    SELECT memory_key, memory_data FROM novel_memory
                    WHERE novel_id = ? AND memory_type = 'character_states'
                    ORDER BY updated_at DESC
                """, (novel_id,))
                char_state_rows = cursor.fetchall()
                char_states = []
                seen_chars = set()
                for row in char_state_rows:
                    try:
                        import json as json_lib
                        sdata = json_lib.loads(row['memory_data'])
                        char_name = row['memory_key']
                        if char_name not in seen_chars:
                            seen_chars.add(char_name)
                            changes = sdata.get('changes', {})
                            if changes:
                                char_states.append(f"{char_name}：{json_lib.dumps(changes, ensure_ascii=False)}")
                    except Exception:
                        pass
                if char_states:
                    character_states_text = "\n".join(char_states[:5])
            except Exception:
                pass
            
            mid_term_memory = ""
            if chapter_number > 5:
                try:
                    lookback = min(20, chapter_number - 1)
                    cursor.execute("""
                        SELECT chapter_number, title, content FROM chapters
                        WHERE novel_id = ? AND chapter_number < ? AND chapter_number >= ?
                        ORDER BY chapter_number DESC LIMIT 10
                    """, (novel_id, chapter_number, chapter_number - lookback))
                    mid_chapters = [dict(row) for row in cursor.fetchall()]
                    if mid_chapters:
                        collapsed = ContextHygienePipeline.run_collapse(mid_chapters, limit=8)
                        if collapsed:
                            mid_term_memory = collapsed
                except Exception:
                    pass
            
            long_term_memory = ""
            if chapter_number > 20:
                try:
                    cursor.execute("""
                        SELECT memory_data FROM novel_memory
                        WHERE novel_id = ? AND memory_type = 'chapter_summaries'
                        ORDER BY updated_at DESC LIMIT 30
                    """, (novel_id,))
                    summary_rows = cursor.fetchall()
                    if summary_rows:
                        import json as json_lib
                        long_parts = []
                        for row in summary_rows:
                            try:
                                sdata = json_lib.loads(row['memory_data'])
                                summary_text = sdata.get('summary', '')
                                if summary_text:
                                    long_parts.append(summary_text[:100])
                            except Exception:
                                pass
                        if long_parts:
                            long_term_memory = "【全书关键事件回顾】\n" + "\n".join(long_parts[:15])
                except Exception:
                    pass
            
            if mid_term_memory:
                previous_summary = f"【中期记忆（近{lookback}章关键节点）】\n{mid_term_memory}\n\n【紧邻前文】\n{previous_summary}"
            
            if long_term_memory:
                previous_summary = long_term_memory + "\n\n" + previous_summary
            
            return {
                "novel": dict(novel),
                "outline": dict(outline) if outline else None,
                "characters": characters,
                "previous_summary": previous_summary,
                "memories": memories,
                "volume_info": volume_info,
                "volume_summary": volume_summary,
                "story_arcs": story_arcs,
                "reference_styles": reference_styles,
                "foreshadowing_reminder": foreshadowing_reminder,
                "character_states_text": character_states_text
            }
        
        finally:
            conn.close()
    
    async def _get_previous_summary(
        self,
        novel_id: str,
        current_chapter: int
    ) -> str:
        """获取前文章节摘要"""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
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
        
        finally:
            conn.close()
    
    async def _call_ai_api(
        self,
        novel_id: str,
        chapter_number: int,
        context: Dict
    ) -> Optional[Dict]:
        """调用AI API生成章节 - 使用PromptAssembler管道架构"""
        try:
            outline_text = context['outline']['outline'] if context['outline'] else ''
            characters_info = "\n".join([
                self._format_character_info(ch) for ch in context['characters'][:5]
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
                thrill_density=thrill_density
            )
            
            prompt = assembled['full_prompt']
            system_prompt = assembled['system_prompt']
            
            logger.info(f"Prompt组装完成: 稳定前缀={len(assembled['static_prefix'])}字, "
                       f"动态区={len(assembled['dynamic_zone'])}字, "
                       f"预估Token={assembled['sections']['estimated_tokens']}")
            
            llm_client = LLMClient()
            
            loop = asyncio.get_event_loop()
            content = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=self.config.creativity,
                    max_tokens=self.config.chapter_length * 2
                )
            )
            
            if not content:
                logger.error("AI返回为空")
                return None
            
            tokens_used = len(content)
            
            title = chapter_title if chapter_title != f'第{chapter_number}章' else f"第{chapter_number}章"
            if '\n' in content:
                first_line = content.split('\n')[0].strip()
                if first_line and len(first_line) < 50 and len(first_line) > 1:
                    if title == f"第{chapter_number}章":
                        title = first_line
                    content = '\n'.join(content.split('\n')[1:])
            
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
        context: Dict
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
        
        return ChapterQuality(
            ai_score=ai_score,
            coherence_score=coherence_score,
            consistency_score=consistency_score,
            overall_score=overall_score,
            issues=issues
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
        """
        score = 70.0
        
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
        
        return min(100, max(0, score))
    
    async def _save_chapter(
        self,
        novel_id: str,
        chapter_number: int,
        chapter_data: Dict
    ):
        """保存章节到数据库"""
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            # 检查是否已存在
            cursor.execute("""
                SELECT id FROM chapters 
                WHERE novel_id = ? AND chapter_number = ?
            """, (novel_id, chapter_number))
            
            existing = cursor.fetchone()
            
            if existing:
                # 更新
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
                # 插入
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
            
            conn.commit()
            logger.info(f"第{chapter_number}章已保存到数据库")
            
            self._extract_character_states(novel_id, chapter_number, chapter_data['content'])
            self._extract_foreshadowing(novel_id, chapter_number, chapter_data['content'])
        
        finally:
            conn.close()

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
            
            llm_client = LLMClient()
            loop = asyncio.get_event_loop()
            
            check_result = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=assembled['full_prompt'],
                    system_prompt=assembled['system_prompt'],
                    max_tokens=2000,
                    temperature=0.3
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
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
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
            
            conn.commit()
            logger.info(f"第{chapter_number}章自检结果已保存")
        
        except Exception as e:
            logger.warning(f"保存自检结果失败: {e}")
        finally:
            conn.close()
    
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
            conn = get_connection()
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
            conn.close()
            
            if not chapters:
                return None
            
            chapter_summaries = []
            for ch in chapters:
                content_preview = ch['content'][:500] if ch['content'] else ''
                chapter_summaries.append(f"第{ch['chapter_number']}章《{ch['title']}》：{content_preview}...")
            
            llm_client = LLMClient()
            loop = asyncio.get_event_loop()
            
            summary = await loop.run_in_executor(
                None,
                lambda: llm_client.generate_text(
                    prompt=f"""请为以下卷的所有章节生成一份简洁的卷级摘要（不超过800字），概括主要剧情发展、角色变化和关键事件：

卷名：{volume['title']}
章节内容：
{chr(10).join(chapter_summaries)}

请生成摘要：""",
                    max_tokens=1500,
                    temperature=0.3
                )
            )
            
            if summary:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE volumes SET summary = ? WHERE novel_id = ? AND volume_number = ?
                """, (summary, novel_id, volume_number))
                conn.commit()
                conn.close()
            
            return summary
            
        except Exception as e:
            logger.error(f"生成卷级摘要失败: {e}")
            return None
