"""
AI生成服务 - 统一规则体系版 v2.0
所有生成入口均使用 quality_prompts.py 的 PromptAssembler 管道架构
"""
import asyncio
import logging
import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from llm_client import LLMClient
from web.api.services.quality_prompts import (
    SYSTEM_PROMPT_LOW_AI,
    CONTINUATION_PROMPT,
    OUTLINE_GENERATION_PROMPT,
    get_genre_rules_block,
    detect_genre,
    GENRE_RULES,
    PromptAssembler
)

router = APIRouter()
logger = logging.getLogger(__name__)


class ChapterGenerateRequest(BaseModel):
    novel_id: str
    chapter_title: str
    chapter_number: int
    outline: Optional[str] = ""
    previous_chapter: Optional[str] = ""
    genre: Optional[str] = "玄幻"
    world_setting: Optional[str] = ""
    characters_info: Optional[str] = ""
    reference_ids: Optional[List[str]] = None
    auto_save: Optional[bool] = True
    strict_publish_gate: bool = False


class OutlineGenerateRequest(BaseModel):
    novel_id: str
    concept: str
    genre: str = "玄幻"


class SummaryRequest(BaseModel):
    text: str
    summary_type: str = "plot"


class ContinuationRequest(BaseModel):
    text: str
    style: str = "continue"


class ConsistencyCheckRequest(BaseModel):
    chapter_content: str
    character_info: str = ""


class SelfCheckRequest(BaseModel):
    content: str
    chapter_num: int
    genre: str = "玄幻"
    novel_id: Optional[str] = None
    chapter_id: Optional[str] = None
    auto_save: bool = True


async def _llm_generate(llm_client, **kwargs):
    return await llm_client.async_generate_text(**kwargs)


def _self_check_score(overall: str, fail_count: int, partial_count: int, pass_count: int) -> float:
    if overall == "PASS":
        return 85.0 if partial_count else 92.0
    if overall == "PARTIAL":
        return max(60.0, 76.0 - fail_count * 6 - partial_count * 2)
    if overall == "FAIL":
        return max(20.0, 55.0 - fail_count * 5 - partial_count * 2 + min(pass_count, 3))
    return 0.0


async def _save_self_check_if_requested(request: SelfCheckRequest, payload: dict) -> bool:
    if not request.auto_save or not request.novel_id:
        return False

    from web.database import async_execute_query, async_fetch_one

    chapter = await async_fetch_one(
        "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (request.novel_id, request.chapter_num),
    )
    if not chapter:
        return False

    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    record_payload = {
        "overall_score": payload["overall_score"],
        "overall_rating": payload["overall_rating"],
        "fail_count": payload["fail_count"],
        "partial_count": payload["partial_count"],
        "pass_count": payload["pass_count"],
        "checked_at": checked_at,
        "source": "editor_self_check",
        "raw_result": payload["check_result"],
    }
    check_result = json.dumps(record_payload, ensure_ascii=False)
    existing = await async_fetch_one(
        "SELECT id FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?",
        (request.novel_id, request.chapter_num),
    )
    if existing:
        await async_execute_query(
            """UPDATE chapter_self_checks
               SET check_result = ?, overall_rating = ?, checked_at = ?
               WHERE novel_id = ? AND chapter_number = ?""",
            (check_result, payload["overall_rating"], checked_at, request.novel_id, request.chapter_num),
        )
    else:
        await async_execute_query(
            """INSERT INTO chapter_self_checks
               (id, novel_id, chapter_number, check_result, overall_rating, checked_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                f"check_{request.novel_id}_ch{request.chapter_num}_{uuid4().hex[:8]}",
                request.novel_id,
                request.chapter_num,
                check_result,
                payload["overall_rating"],
                checked_at,
            ),
        )
    return True


@router.post("/generate-chapter")
async def generate_chapter(request: ChapterGenerateRequest):
    """AI生成章节内容 - 使用PromptAssembler管道架构"""
    try:
        from web.database import fetch_one, fetch_all, async_fetch_one, async_fetch_all, async_execute_query
        llm_client = LLMClient()

        reference_style = ""
        try:
            from web.api.services.reference_search import search_references_for_generation, format_reference_styles
            ref_ids = [rid.strip() for rid in (request.reference_ids or []) if rid.strip()] or None
            refs = await search_references_for_generation(
                genre=request.genre or "",
                reference_ids=ref_ids,
                limit=3,
            )
            reference_style = format_reference_styles(refs, rhythm_type="transition")
            if reference_style:
                reference_style = "## 参考风格（请模仿以下风格特征创作）\n" + reference_style
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"参考风格检索失败（不影响生成）: {e}")

        outline = request.outline or ""
        if not outline and request.novel_id:
            outline_row = await async_fetch_one(
                "SELECT outline FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
                (request.novel_id, request.chapter_number)
            )
            if outline_row and outline_row.get('outline'):
                outline = outline_row['outline']

        previous_chapter = request.previous_chapter or ""
        if not previous_chapter and request.novel_id:
            prev_row = await async_fetch_one(
                "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                (request.novel_id, request.chapter_number - 1)
            )
            if prev_row and prev_row.get('content'):
                previous_chapter = prev_row['content'][-3000:]

        characters_info = request.characters_info or ""
        if not characters_info and request.novel_id:
            chars = await async_fetch_all(
                "SELECT name, role, personality, appearance FROM characters WHERE novel_id = ?",
                (request.novel_id,)
            )
            if chars:
                char_lines = []
                for c in chars:
                    line = f"- {c['name']}（{c.get('role', '角色')}）"
                    if c.get('personality'):
                        line += f"：{c['personality']}"
                    char_lines.append(line)
                characters_info = "\n".join(char_lines)

        assembled = PromptAssembler.assemble_chapter_prompt(
            chapter_num=request.chapter_number,
            chapter_title=request.chapter_title,
            genre=request.genre or "玄幻",
            world_setting=request.world_setting or "暂无",
            outline=outline or "自由发挥",
            characters_info=characters_info or "暂无角色设定",
            previous_summary=previous_chapter or "这是第一章，无需前文上下文。",
            reference_style=reference_style,
            word_count=3000
        )

        content = await _llm_generate(
            llm_client,
            prompt=assembled['full_prompt'],
            system_prompt=assembled['system_prompt'],
            max_tokens=8000,
            temperature=0.7
        )

        if len(content) < 1500:
            import logging
            logging.getLogger(__name__).warning(f"第{request.chapter_number}章生成字数不足({len(content)}字)，尝试续写补足")
            continuation_prompt = f"请继续写下去，当前章节尚未完成，还需要至少{3000 - len(content)}字才能完成本章。请从上文最后一段自然续写，不要重复已有内容。\n\n已有内容末尾：\n{content[-500:]}"
            continuation = await _llm_generate(
                llm_client,
                prompt=continuation_prompt,
                system_prompt=assembled['system_prompt'],
                max_tokens=6000,
                temperature=0.7
            )
            if continuation and len(continuation) > 100:
                content = content + "\n" + continuation

        word_count = len(content)
        from web.api.services.qidian_publish_audit import (
            audit_qidian_publish_risk,
            summarize_qidian_publish_risk,
        )
        publish_issues = audit_qidian_publish_risk(
            content,
            {
                "novel": {"id": request.novel_id, "genre": request.genre},
                "chapter_number": request.chapter_number,
                "chapter_title": request.chapter_title,
            },
            chapter_number=request.chapter_number,
            title=request.chapter_title,
        )
        publish_compliance = summarize_qidian_publish_risk(publish_issues)
        publish_blocked = (
            request.strict_publish_gate
            and publish_compliance.get("status") == "BLOCKED"
        )
        auto_save_blocked = bool(publish_blocked and request.auto_save and request.novel_id)

        saved = False
        if request.auto_save and request.novel_id and not publish_blocked:
            try:
                from web.database import execute_query, fetch_one
                from uuid import uuid4
                existing = await async_fetch_one(
                    "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
                    (request.novel_id, request.chapter_number)
                )
                if existing:
                    await async_execute_query(
                        """UPDATE chapters SET title = ?, content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP
                           WHERE novel_id = ? AND chapter_number = ?""",
                        (request.chapter_title, content, word_count, request.novel_id, request.chapter_number)
                    )
                else:
                    chapter_id = f"{request.novel_id}_ch{request.chapter_number}_{uuid4().hex[:8]}"
                    await async_execute_query(
                        """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (chapter_id, request.novel_id, request.chapter_number,
                         request.chapter_title, content, word_count)
                    )
                saved = True
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"自动保存章节失败: {e}")

            if saved:
                try:
                    from web.api.services.memory_system import NovelMemorySystem
                    memory = NovelMemorySystem(request.novel_id)
                    await memory.post_chapter_update(request.chapter_number, content)
                except Exception as me:
                    import logging
                    logging.getLogger(__name__).warning(f"记忆系统更新失败: {me}")

        return {
            "success": True,
            "data": {
                "content": content,
                "word_count": word_count,
                "publish_compliance": publish_compliance,
                "message": (
                    "章节生成成功；因起点发布闸门阻断未自动保存"
                    if auto_save_blocked
                    else f"章节生成成功{'并已保存' if saved else ''}"
                )
            }
        }

    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"章节生成失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="章节生成失败，请检查API配置和参数后重试")


@router.post("/generate-outline")
async def generate_outline(request: OutlineGenerateRequest):
    """生成小说大纲 - 使用题材自适应规则"""
    try:
        novel_id = request.novel_id
        concept = request.concept
        genre = request.genre

        llm_client = LLMClient()

        genre_rules_block = get_genre_rules_block(genre)

        prompt = OUTLINE_GENERATION_PROMPT.format(
            genre=genre,
            title=concept[:50],
            theme=concept,
            world_setting="根据题材自动生成",
            main_character="根据题材自动设计",
            chapter_count=50,
            genre_rules_block=genre_rules_block
        )

        response = await _llm_generate(
            llm_client,
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT_LOW_AI,
            max_tokens=4000,
            temperature=0.8
        )

        return {
            "success": True,
            "data": {
                "outline": response,
                "message": "大纲生成成功"
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"大纲生成失败: {e}")
        raise HTTPException(status_code=503, detail=f"大纲生成失败，请检查API配置: {str(e)[:100]}")


@router.post("/summarize")
async def generate_summary(request: SummaryRequest):
    """生成文本总结"""
    try:
        llm_client = LLMClient()

        summary_prompts = {
            "plot": "请总结以下文本的主要剧情要点：",
            "character": "请分析以下文本中的角色特点和性格：",
            "technique": "请分析以下文本使用的写作技巧和手法：",
            "reference": "请总结这部作品的核心元素和可借鉴之处："
        }

        prompt_type = summary_prompts.get(request.summary_type, summary_prompts["plot"])

        prompt = f"""{prompt_type}

{request.text[:3000]}

请用简洁的要点形式总结，不超过500字。"""

        response = await _llm_generate(
            llm_client,
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT_LOW_AI,
            max_tokens=1000,
            temperature=0.5
        )

        return {
            "success": True,
            "data": {
                "summary": response,
                "type": request.summary_type
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail="总结生成失败")


@router.post("/suggest-continuation")
async def suggest_continuation(request: ContinuationRequest):
    """智能续写建议 - 使用专业续写模板"""
    try:
        llm_client = LLMClient()

        prompt = CONTINUATION_PROMPT.format(text=request.text[-2000:])

        response = await _llm_generate(
            llm_client,
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT_LOW_AI,
            max_tokens=1500,
            temperature=0.9
        )

        return {
            "success": True,
            "data": {
                "suggestion": response,
                "style": request.style
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail="续写建议生成失败")


@router.post("/check-consistency")
async def check_consistency(request: ConsistencyCheckRequest):
    """一致性检查 - 使用PromptAssembler组装"""
    try:
        llm_client = LLMClient()

        assembled = PromptAssembler.assemble_consistency_check_prompt(
            content=request.chapter_content,
            character_info=request.character_info or "暂无角色设定"
        )

        response = await _llm_generate(
            llm_client,
            prompt=assembled['full_prompt'],
            system_prompt=assembled['system_prompt'],
            max_tokens=1500,
            temperature=0.3
        )

        verdict = "PASS"
        if "VERDICT: FAIL" in response:
            verdict = "FAIL"
        elif "VERDICT: PARTIAL" in response:
            verdict = "PARTIAL"

        return {
            "success": True,
            "data": {
                "issues": response,
                "verdict": verdict,
                "message": "一致性检查完成"
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail="检查失败")


@router.post("/self-check")
async def self_check_chapter(request: SelfCheckRequest):
    """章节自检 - 证据驱动判定版（Verification Agent）"""
    try:
        llm_client = LLMClient()

        assembled = PromptAssembler.assemble_self_check_prompt(
            content=request.content,
            chapter_num=request.chapter_num,
            genre=request.genre
        )

        response = await _llm_generate(
            llm_client,
            prompt=assembled['full_prompt'],
            system_prompt=assembled['system_prompt'],
            max_tokens=2000,
            temperature=0.3
        )

        fail_count = response.count("FAIL")
        partial_count = response.count("PARTIAL")
        pass_count = response.count("PASS")

        if "综合判定" in response:
            verdict_section = response.split("综合判定")[1][:50]
            if "FAIL" in verdict_section:
                overall = "FAIL"
            elif "PARTIAL" in verdict_section:
                overall = "PARTIAL"
            else:
                overall = "PASS"
        else:
            if fail_count >= 3:
                overall = "FAIL"
            elif fail_count >= 1 or partial_count >= 3:
                overall = "PARTIAL"
            else:
                overall = "PASS"

        payload = {
            "check_result": response,
            "overall_rating": overall,
            "overall_score": _self_check_score(overall, fail_count, partial_count, pass_count),
            "fail_count": fail_count,
            "partial_count": partial_count,
            "pass_count": pass_count,
            "saved": False,
            "message": "章节自检完成"
        }
        payload["saved"] = await _save_self_check_if_requested(request, payload)

        return {
            "success": True,
            "data": payload
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail="自检失败")


@router.get("/genre-rules/{genre}")
async def get_genre_rules(genre: str):
    """获取指定题材的写作规则"""
    detected = detect_genre(genre)
    rules = GENRE_RULES.get(detected, GENRE_RULES["玄幻"])
    return {
        "success": True,
        "data": {
            "genre": detected,
            "rules": rules
        }
    }


@router.get("/genre-list")
async def get_genre_list():
    """获取所有支持的题材列表"""
    return {
        "success": True,
        "data": {
            "genres": list(GENRE_RULES.keys())
        }
    }
