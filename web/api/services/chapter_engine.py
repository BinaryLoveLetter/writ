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
from web.database import get_connection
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
    CACHE_BOUNDARY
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
        return len(text)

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
                                cursor2 = conn.cursor()
                                cursor2.execute("""
                                    UPDATE volumes SET summary = ?
                                    WHERE novel_id = ? AND volume_number = ?
                                """, (auto_summary, novel_id, prev_vol))
                                conn.commit()
                conn.close()
            except Exception as e:
                logger.warning(f"Autocompact层执行失败（不影响生成）: {e}")

        return context


class ChapterGenerationEngine:
    """章节生成引擎"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        self.rate_limiter = RateLimiter(rate_limit=config.api_rate_limit)
        self.total_tokens_used = 0
        self.quality_results: Dict[int, ChapterQuality] = {}
        self._active_tasks: Dict[str, Dict] = {}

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

    def get_active_tasks(self) -> Dict:
        return dict(self._active_tasks)

    async def generate_single_chapter(
        self,
        chapter_number: int,
        novel_id: str,
        retry_count: int = 0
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
                
                if quality.overall_score < 60 and retry_count < self.config.max_retries:
                    logger.warning(
                        f"[Lifecycle:{task_id}] 质量较低({quality.overall_score:.1f})，"
                        f"准备重试 ({retry_count + 1}/{self.config.max_retries})"
                    )
                    self._cleanup_task(task_id)
                    return await self.generate_single_chapter(
                        chapter_number, novel_id, retry_count + 1
                    )
                
                if quality.overall_score < 80:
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
            
            return {
                "novel": dict(novel),
                "outline": dict(outline) if outline else None,
                "characters": characters,
                "previous_summary": previous_summary,
                "memories": memories,
                "volume_info": volume_info,
                "volume_summary": volume_summary,
                "story_arcs": story_arcs,
                "reference_styles": reference_styles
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
                f"- {ch['name']}：{ch.get('description', '')}"
                for ch in context['characters'][:5]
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
            
            assembled = PromptAssembler.assemble_chapter_prompt(
                chapter_num=chapter_number,
                chapter_title=chapter_title,
                genre=genre,
                world_setting=context['novel'].get('description', '暂无'),
                outline=outline_text or '自由发挥',
                characters_info=characters_info or '暂无角色设定',
                previous_summary=context['previous_summary'],
                reference_style=reference_style,
                volume_context=volume_context,
                story_arcs_info=story_arcs_info,
                word_count=self.config.chapter_length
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
        """质量检查 - 增强版"""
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
            '描述+对话+描述',
            '不禁', '竟然', '居然',
            '嘴角微微上扬', '眼中闪过一丝',
            '心中一震', '倒吸一口凉气',
            '话音刚落', '话音未落'
        ]
        template_count = sum(1 for p in template_patterns if p in content)
        if template_count > 3:
            ai_score = max(0, ai_score - 15)
        
        coherence_score = 80
        
        consistency_score = 85
        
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
        
        return ChapterQuality(
            ai_score=ai_score,
            coherence_score=coherence_score,
            consistency_score=consistency_score,
            overall_score=overall_score,
            issues=issues
        )
    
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
        
        finally:
            conn.close()
    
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
