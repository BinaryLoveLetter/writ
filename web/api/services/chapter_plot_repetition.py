"""Plot repetition checks for chapter generation."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def build_plot_repetition_prompt(outline: str, chapter_number: int, chapter_summaries: list[dict[str, Any]]) -> str:
    summaries_text = "\n".join([
        f"第{s.get('chapter', i + 1)}章：{s.get('summary', '')[:100]}"
        for i, s in enumerate(chapter_summaries[-30:])
    ])

    return f"""以下是新章节的大纲和最近30章的摘要。
请判断新章节大纲是否与已有章节存在桥段重复（相似度≥0.7）。
只返回重复的桥段描述，如果没有则返回空数组。

新章节大纲（第{chapter_number}章）：
{outline[:500]}

最近章节摘要：
{summaries_text}

重复桥段列表（JSON数组，每项含chapter和description）："""


async def check_plot_repetition(
    outline: str,
    chapter_number: int,
    context: dict[str, Any],
    llm_client,
    *,
    novel_id: str = "",
) -> list[str]:
    truth_files = context.get("truth_files", {})
    compact_memory = truth_files.get("compact_memory", {})
    chapter_summaries = compact_memory.get("chapter_summaries", [])

    if not chapter_summaries or not outline:
        return []

    prompt = build_plot_repetition_prompt(outline, chapter_number, chapter_summaries)
    if "最近章节摘要：\n\n" in prompt:
        return []

    try:
        result = await llm_client.async_generate_json(
            prompt=prompt,
            max_tokens=300,
            temperature=0.1,
            affinity_key=f"novel_{novel_id}",
        )
        if isinstance(result, list):
            return [
                f"与第{r.get('chapter', '?')}章重复：{r.get('description', '')}"
                for r in result
                if isinstance(r, dict)
            ]
    except Exception as e:
        logger.warning(f"桥段复读检测失败: {e}")
    return []
