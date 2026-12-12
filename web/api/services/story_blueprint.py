"""根据已有小说设定生成人物、分卷、故事线和首批章节大纲。"""

from __future__ import annotations

import json
import re
from typing import Any
from uuid import uuid4

from web.database import fetch_all, fetch_one, transaction


BLUEPRINT_PROMPT = """你是一位资深网文策划编辑。请根据以下已有信息，为这部小说构思人物、分卷、主线故事和首批章节大纲。

【已有小说信息】
- 书名：{title}
- 题材：{genre}
- 简介/主题：{description}
- 写作风格：{writing_style}
- 世界观：{world_setting}
- 剧情结构：{plot_structure}
- 自定义规则：{custom_rules}
- 计划总章数：{target_chapters}
- 首批大纲范围：第 1-{outline_count} 章

【已有数据】
- 已有人物数量：{character_count}
- 已有分卷数量：{volume_count}
- 已有章节大纲数量：{outline_count_existing}

要求：
1. 只补全缺失部分，不推翻已有核心设定。
2. 人物至少包含主角、核心配角和对手，人物目标、执念和成长方向要相互关联。
3. 将已有世界观整理为清晰的核心规则、力量体系、主要势力和约束，并提出不冲突的补充点。
4. 分卷之间要有递进关系，每卷有独立冲突并服务全书主线。
5. 每章大纲必须包含明确目标、障碍、新信息、状态变化、代价和章尾钩子。
6. 严格输出 JSON，不要输出 Markdown 或其他文字。

输出格式：
{{
  "worldview": {{
    "summary": "",
    "core_rules": [],
    "power_system": "",
    "factions": [],
    "constraints": [],
    "proposed_additions": []
  }},
  "characters": [
    {{
      "name": "",
      "role": "protagonist|supporting|antagonist",
      "gender": "",
      "age": "",
      "personality": "",
      "appearance": "",
      "background": "",
      "relationships": "",
      "surface_goal": "",
      "stage_goal": "",
      "deep_obsession": "",
      "arc_type": "",
      "speech_habits": "",
      "speech_examples": "",
      "power_level": "",
      "power_ceiling": "",
      "power_cost": ""
    }}
  ],
  "volumes": [
    {{
      "volume_number": 1,
      "title": "",
      "outline": "",
      "summary": "",
      "start_chapter": 1,
      "end_chapter": 10
    }}
  ],
  "story_arcs": [
    {{
      "arc_name": "",
      "arc_type": "main",
      "description": "",
      "start_volume": 1,
      "end_volume": 3,
      "key_events": []
    }}
  ],
  "chapter_outlines": [
    {{
      "chapter_number": 1,
      "title": "",
      "outline": "目标：...；障碍：...；新信息：...；状态变化：...；代价：...；章尾钩子：..."
    }}
  ]
}}
"""


def _extract_json(text: str) -> dict[str, Any]:
    match = re.search(r"\{[\s\S]*\}", text or "")
    if not match:
        raise ValueError("AI 返回中没有 JSON 对象")
    data = json.loads(match.group())
    if not isinstance(data, dict):
        raise ValueError("AI 返回 JSON 类型错误")
    return data


def _safe_text(value: Any, limit: int) -> str:
    return str(value or "").strip()[:limit]


async def generate_story_blueprint_preview(
    *,
    novel_id: str,
    confirm_llm: bool = False,
    max_chapter_outlines: int = 20,
) -> dict[str, Any]:
    """生成供用户审阅的构思草稿，不写入人物、分卷或大纲。"""
    if not confirm_llm:
        raise ValueError("AI 构思必须显式确认 confirm_llm=true")

    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    characters = fetch_all(
        "SELECT id, name, role FROM characters WHERE novel_id = ? ORDER BY created_at",
        (novel_id,),
    )
    volumes = fetch_all(
        "SELECT id, volume_number FROM volumes WHERE novel_id = ? ORDER BY volume_number",
        (novel_id,),
    )
    outlines = fetch_all(
        "SELECT chapter_number FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    arcs = fetch_all(
        "SELECT arc_name FROM story_arcs WHERE novel_id = ?",
        (novel_id,),
    )

    target_chapters = max(1, int(novel.get("target_chapters") or 1))
    outline_count = max(1, min(target_chapters, max(1, min(int(max_chapter_outlines or 20), 50))))
    prompt = BLUEPRINT_PROMPT.format(
        title=novel.get("title") or "未命名",
        genre=novel.get("genre") or "玄幻",
        description=novel.get("description") or "暂无",
        writing_style=novel.get("writing_style") or "默认",
        world_setting=novel.get("world_setting") or "暂无",
        plot_structure=novel.get("plot_structure") or "三幕式",
        custom_rules=novel.get("custom_rules") or "暂无",
        target_chapters=target_chapters,
        outline_count=outline_count,
        character_count=len(characters),
        volume_count=len(volumes),
        outline_count_existing=len(outlines),
    )

    from llm_client import get_router

    client = get_router().get_client("generation")
    response_text = await client.async_generate_text(
        prompt=prompt,
        system_prompt="你是小说策划编辑，只输出合法 JSON，不输出任何其他内容。",
        temperature=0.75,
        max_tokens=8000,
    )
    blueprint = _extract_json(response_text)
    return {
        "novel_id": novel_id,
        "preview_only": True,
        "llm_called": True,
        "content_included": False,
        "blueprint": blueprint,
        "current_context": {
            "world_setting": novel.get("world_setting") or "",
            "characters": [
                {"name": row.get("name") or "", "role": row.get("role") or ""}
                for row in characters
            ],
            "volume_count": len(volumes),
            "outline_count": len(outlines),
            "story_arc_count": len(arcs),
        },
        "summary": {
            "characters_proposed": len(blueprint.get("characters") or []),
            "volumes_proposed": len(blueprint.get("volumes") or []),
            "story_arcs_proposed": len(blueprint.get("story_arcs") or []),
            "chapter_outlines_proposed": min(
                len(blueprint.get("chapter_outlines") or []),
                outline_count,
            ),
        },
    }


async def apply_story_blueprint(
    *,
    novel_id: str,
    blueprint: dict[str, Any],
    confirm_apply: bool = False,
) -> dict[str, Any]:
    """保存用户确认后的构思草稿，只补全缺失数据。"""
    if not confirm_apply:
        raise ValueError("应用 AI 构思必须显式确认 confirm_apply=true")
    if not isinstance(blueprint, dict):
        raise ValueError("AI 构思数据格式无效")

    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise LookupError("novel not found")

    characters = fetch_all(
        "SELECT id, name, role FROM characters WHERE novel_id = ? ORDER BY created_at",
        (novel_id,),
    )
    volumes = fetch_all(
        "SELECT id, volume_number FROM volumes WHERE novel_id = ? ORDER BY volume_number",
        (novel_id,),
    )
    outlines = fetch_all(
        "SELECT chapter_number FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,),
    )
    arcs = fetch_all(
        "SELECT arc_name FROM story_arcs WHERE novel_id = ?",
        (novel_id,),
    )
    data = blueprint
    target_chapters = max(1, int(novel.get("target_chapters") or 1))
    outline_count = min(target_chapters, 50)
    existing_character_names = {str(row.get("name") or "").strip() for row in characters}
    existing_volume_numbers = {int(row.get("volume_number") or 0) for row in volumes}
    existing_outline_numbers = {int(row.get("chapter_number") or 0) for row in outlines}
    existing_arc_names = {str(row.get("arc_name") or "").strip() for row in arcs}

    created_characters: list[dict[str, Any]] = []
    created_volumes: list[dict[str, Any]] = []
    created_arcs: list[dict[str, Any]] = []
    created_outlines: list[dict[str, Any]] = []

    with transaction() as conn:
        cursor = conn.cursor()
        for item in list(data.get("characters") or [])[:8]:
            name = _safe_text(item.get("name"), 100)
            if not name or name in existing_character_names:
                continue
            char_id = str(uuid4())
            cursor.execute(
                """INSERT INTO characters
                   (id, novel_id, name, role, gender, age, personality, appearance,
                    background, relationships, surface_goal, stage_goal, deep_obsession,
                    arc_type, speech_habits, speech_examples, power_level, power_ceiling,
                    power_cost, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    char_id,
                    novel_id,
                    name,
                    _safe_text(item.get("role"), 40) or "supporting",
                    _safe_text(item.get("gender"), 20),
                    _safe_text(item.get("age"), 20),
                    _safe_text(item.get("personality"), 1000),
                    _safe_text(item.get("appearance"), 1000),
                    _safe_text(item.get("background"), 2000),
                    _safe_text(item.get("relationships"), 1000),
                    _safe_text(item.get("surface_goal"), 1000),
                    _safe_text(item.get("stage_goal"), 1000),
                    _safe_text(item.get("deep_obsession"), 1000),
                    _safe_text(item.get("arc_type"), 100),
                    _safe_text(item.get("speech_habits"), 1000),
                    _safe_text(item.get("speech_examples"), 1000),
                    _safe_text(item.get("power_level"), 200),
                    _safe_text(item.get("power_ceiling"), 200),
                    _safe_text(item.get("power_cost"), 500),
                    "存活",
                ),
            )
            existing_character_names.add(name)
            created_characters.append({"id": char_id, "name": name})

        for item in list(data.get("volumes") or [])[:12]:
            volume_number = int(item.get("volume_number") or 0)
            if volume_number <= 0 or volume_number in existing_volume_numbers:
                continue
            volume_id = str(uuid4())
            start_chapter = max(1, int(item.get("start_chapter") or 1))
            end_chapter = max(start_chapter, int(item.get("end_chapter") or start_chapter))
            cursor.execute(
                """INSERT INTO volumes
                   (id, novel_id, volume_number, title, outline, summary, start_chapter, end_chapter)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    volume_id,
                    novel_id,
                    volume_number,
                    _safe_text(item.get("title"), 200),
                    _safe_text(item.get("outline"), 8000),
                    _safe_text(item.get("summary"), 4000),
                    start_chapter,
                    end_chapter,
                ),
            )
            existing_volume_numbers.add(volume_number)
            created_volumes.append({"id": volume_id, "volume_number": volume_number})

        for item in list(data.get("story_arcs") or [])[:6]:
            arc_name = _safe_text(item.get("arc_name"), 200)
            if not arc_name or arc_name in existing_arc_names:
                continue
            arc_id = str(uuid4())
            key_events = item.get("key_events") or []
            cursor.execute(
                """INSERT INTO story_arcs
                   (id, novel_id, arc_name, arc_type, description, start_volume, end_volume,
                    status, key_events)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    arc_id,
                    novel_id,
                    arc_name,
                    _safe_text(item.get("arc_type"), 40) or "main",
                    _safe_text(item.get("description"), 4000),
                    int(item.get("start_volume") or 0),
                    int(item.get("end_volume") or 0),
                    "active",
                    json.dumps(key_events, ensure_ascii=False),
                ),
            )
            existing_arc_names.add(arc_name)
            created_arcs.append({"id": arc_id, "name": arc_name})

        for item in list(data.get("chapter_outlines") or [])[:outline_count]:
            chapter_number = int(item.get("chapter_number") or 0)
            if chapter_number <= 0 or chapter_number > outline_count or chapter_number in existing_outline_numbers:
                continue
            title = _safe_text(item.get("title"), 100)
            outline = _safe_text(item.get("outline"), 12000)
            if not outline:
                continue
            outline_id = str(uuid4())
            cursor.execute(
                """INSERT INTO chapter_outlines
                   (id, novel_id, chapter_number, title, outline)
                   VALUES (?, ?, ?, ?, ?)""",
                (outline_id, novel_id, chapter_number, title, outline),
            )
            existing_outline_numbers.add(chapter_number)
            created_outlines.append(
                {"id": outline_id, "chapter_number": chapter_number, "title": title}
            )

    if created_outlines:
        from web.api.services.chapter_result_contract import save_chapter_plan_contract_sync

        outline_rows = fetch_all(
            """SELECT chapter_number, title, outline
               FROM chapter_outlines
               WHERE novel_id = ? AND chapter_number <= ?""",
            (novel_id, outline_count),
        )
        for row in outline_rows:
            save_chapter_plan_contract_sync(
                novel_id=novel_id,
                chapter_number=int(row["chapter_number"]),
                title=str(row.get("title") or ""),
                outline_text=str(row.get("outline") or ""),
            )

    return {
        "novel_id": novel_id,
        "applied": True,
        "content_included": False,
        "characters": created_characters,
        "volumes": created_volumes,
        "story_arcs": created_arcs,
        "chapter_outlines": created_outlines,
        "summary": {
            "characters_created": len(created_characters),
            "volumes_created": len(created_volumes),
            "story_arcs_created": len(created_arcs),
            "chapter_outlines_created": len(created_outlines),
        },
    }
