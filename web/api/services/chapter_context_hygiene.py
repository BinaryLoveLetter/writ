"""Context hygiene helpers for chapter generation."""

from __future__ import annotations

import logging
from typing import Any

from web.database import get_connection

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
        cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        en_chars = len(text) - cn_chars
        return int(cn_chars * 1.7 + en_chars * 0.25)

    @staticmethod
    def run_snip(context: dict[str, Any]) -> dict[str, Any]:
        """
        Snip层：移除冗余信息
        - 去除重复的角色描述
        - 去除与当前章节无关的世界观细节
        - 去除重复的记忆条目
        """
        cleaned = dict(context)

        if "characters" in cleaned and cleaned["characters"]:
            seen_names = set()
            unique_chars = []
            for ch in cleaned["characters"]:
                name = ch.get("name", "")
                if name not in seen_names:
                    seen_names.add(name)
                    unique_chars.append(ch)
            cleaned["characters"] = unique_chars[:5]

        if "memories" in cleaned and cleaned["memories"]:
            seen_content = set()
            unique_memories = []
            for mem in cleaned["memories"]:
                content_key = mem.get("content", "")[:100]
                if content_key not in seen_content:
                    seen_content.add(content_key)
                    unique_memories.append(mem)
            cleaned["memories"] = unique_memories[:5]

        if "story_arcs" in cleaned and cleaned["story_arcs"]:
            cleaned["story_arcs"] = cleaned["story_arcs"][:5]

        return cleaned

    @staticmethod
    def run_microcompact(previous_summary: str, max_chars: int | None = None) -> str:
        """
        Microcompact层：局部压缩前文摘要
        - 将前文摘要从冗长版本压缩为精简版
        - 保留关键情节转折和角色变化
        """
        if max_chars is None:
            max_chars = ContextHygienePipeline.MICROCOMPACT_MAX_CHARS

        if not previous_summary or len(previous_summary) <= max_chars:
            return previous_summary

        lines = previous_summary.split("\n")
        compressed_lines = []
        current_len = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue

            key_markers = [
                "突然",
                "然而",
                "但是",
                "不料",
                "突破",
                "发现",
                "揭露",
                "反杀",
                "翻盘",
                "危机",
                "转折",
                "真相",
                "背叛",
                "死亡",
            ]

            is_key_line = any(marker in line for marker in key_markers)

            if is_key_line:
                compressed_lines.append(line)
                current_len += len(line)
            elif current_len + len(line) <= max_chars * 0.7:
                compressed_lines.append(line)
                current_len += len(line)

            if current_len >= max_chars:
                break

        result = "\n".join(compressed_lines)
        if len(result) > max_chars:
            result = result[:max_chars] + "..."

        return result

    @staticmethod
    def run_collapse(chapters_content: list[dict[str, Any]], limit: int | None = None) -> str:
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
            content = ch.get("content", "")
            title = ch.get("title", f"第{ch.get('chapter_number', '?')}章")

            key_sentences = []
            for sentence in content.split("。"):
                sentence = sentence.strip()
                if not sentence:
                    continue

                markers = [
                    "突然",
                    "然而",
                    "但是",
                    "不料",
                    "发现",
                    "揭露",
                    "突破",
                    "反杀",
                    "危机",
                    "真相",
                    "背叛",
                    "死亡",
                    "选择",
                    "决定",
                ]
                if any(m in sentence for m in markers):
                    key_sentences.append(sentence[:80])

            if key_sentences:
                nodes.append(f"{title}：{'；'.join(key_sentences[:3])}")
            else:
                first_sentence = content.split("。")[0][:80] if content else ""
                if first_sentence:
                    nodes.append(f"{title}：{first_sentence}")

        return "\n".join(nodes[:limit])

    @staticmethod
    async def run_autocompact(
        volume_chapters: list[dict[str, Any]],
        llm_client=None,
        max_chars: int | None = None,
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
            content = ch.get("content", "")
            title = ch.get("title", f"第{ch.get('chapter_number', '?')}章")
            brief = content[:200] if content else ""
            chapter_briefs.append(f"{title}：{brief}")

        full_text = "\n".join(chapter_briefs)

        if len(full_text) <= max_chars:
            return full_text

        if llm_client:
            try:
                summary = await llm_client.async_generate_text(
                    prompt=f"请将以下章节内容压缩为一段不超过{max_chars}字的摘要，保留核心主线、角色变化和关键设定：\n\n{full_text[:3000]}",
                    max_tokens=max_chars * 2,
                    temperature=0.3,
                )
                if summary:
                    return summary[:max_chars]
            except Exception as e:
                logger.warning(f"Autocompact AI摘要失败，使用规则压缩: {e}")

        return full_text[:max_chars] + "..."

    @staticmethod
    async def apply_pipeline(
        context: dict[str, Any],
        chapter_number: int,
        novel_id: str | None = None,
        llm_client=None,
    ) -> dict[str, Any]:
        """
        执行完整的上下文卫生管道

        执行顺序：Snip → Microcompact → Collapse → Autocompact（按需）
        """
        context = ContextHygienePipeline.run_snip(context)

        if "previous_summary" in context:
            context["previous_summary"] = ContextHygienePipeline.run_microcompact(
                context["previous_summary"]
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
                            existing = context.get("previous_summary", "")
                            context["previous_summary"] = (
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
                    if vol_row and vol_row["volume_number"] > 1:
                        prev_vol = vol_row["volume_number"] - 1
                        cursor.execute("""
                            SELECT summary FROM volumes
                            WHERE novel_id = ? AND volume_number = ? AND summary IS NOT NULL
                        """, (novel_id, prev_vol))
                        summary_row = cursor.fetchone()
                        if not summary_row or not summary_row["summary"]:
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
