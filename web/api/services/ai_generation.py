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
from pydantic import BaseModel, Field
from typing import Optional, List

from llm_client import LLMClient
from web.api.services.reference_policy import (
    ReferenceMode,
    normalize_reference_ids,
    resolve_reference_mode,
)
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
    reference_ids: Optional[List[str]] = Field(default=None, max_length=3)
    reference_mode: Optional[ReferenceMode] = None
    concept_cards: Optional[List[dict]] = None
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
    writing_style: str = ""
    ending_style: str = ""
    total_chapters: int = 0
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

        novel = await async_fetch_one("SELECT * FROM novels WHERE id = ?", (request.novel_id,))
        saved_settings = dict(novel) if novel else {}
        selected_ids = (
            request.reference_ids
            if request.reference_ids is not None
            else saved_settings.get("reference_ids")
        )
        reference_mode = resolve_reference_mode(
            request.reference_mode
            if request.reference_mode is not None
            else saved_settings.get("reference_mode"),
            selected_ids,
        )
        ref_ids = normalize_reference_ids(selected_ids) if reference_mode == "manual" else []

        reference_style = ""
        if reference_mode != "off":
            try:
                from web.api.services.reference_search import search_references_for_generation, format_reference_styles
                refs = await search_references_for_generation(
                    genre=request.genre or "",
                    reference_ids=ref_ids,
                    limit=3,
                    reference_mode=reference_mode,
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

        outline_for_prompt = outline or "自由发挥"
        chapter_plan_contract = {
            "passed": True,
            "llm_calls": False,
            "content_included": False,
            "summary": {"contract_type": "chapter_plan", "blocker_count": 0, "warning_count": 0},
            "field_status": {},
            "issues": [],
        }
        if outline:
            try:
                from web.api.services.chapter_result_contract import (
                    audit_chapter_plan_contract,
                    build_chapter_plan_contract,
                    format_plan_contract_for_prompt,
                    public_plan_contract_report,
                    save_chapter_plan_contract_async,
                )

                plan_contract = build_chapter_plan_contract(
                    novel_id=request.novel_id,
                    chapter_number=request.chapter_number,
                    title=request.chapter_title,
                    outline_text=outline,
                )
                chapter_plan_contract = public_plan_contract_report(
                    audit_chapter_plan_contract(plan_contract)
                )
                if request.auto_save and request.novel_id:
                    chapter_plan_contract = await save_chapter_plan_contract_async(
                        novel_id=request.novel_id,
                        chapter_number=request.chapter_number,
                        title=request.chapter_title,
                        outline_text=outline,
                    )
                plan_prompt = format_plan_contract_for_prompt(plan_contract)
                if plan_prompt:
                    outline_for_prompt = outline + "\n\n" + plan_prompt
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning(f"写前章节契约锁定失败（不影响生成）: {e}")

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
            outline=outline_for_prompt,
            characters_info=characters_info or "暂无角色设定",
            previous_summary=previous_chapter or "这是第一章，无需前文上下文。",
            reference_style=reference_style,
            word_count=3000,
            concept_cards=request.concept_cards,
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
        manuscript_integrity = {
            "passed": True,
            "llm_calls": False,
            "content_included": False,
            "summary": {"blocker_count": 0, "warning_count": 0},
            "issues": [],
        }
        from web.api.services.chapter_result_contract import (
            audit_chapter_result_contract,
            build_chapter_result_contract,
            public_contract_report,
        )

        chapter_result_contract = public_contract_report(
            audit_chapter_result_contract(
                build_chapter_result_contract(
                    novel_id=request.novel_id,
                    chapter_number=request.chapter_number,
                    title=request.chapter_title,
                    content=content,
                    source="ai_generation_preview",
                )
            )
        )
        publish_blocked = (
            request.strict_publish_gate
            and publish_compliance.get("status") == "BLOCKED"
        )

        saved = False
        if request.auto_save and request.novel_id:
            try:
                from web.api.services.chapter_write_service import (
                    ChapterContractBlockedError,
                    ChapterIntegrityBlockedError,
                    build_chapter_integrity_report_async,
                    save_chapter_content_async,
                )

                if publish_blocked:
                    manuscript_integrity = await build_chapter_integrity_report_async(
                        request.novel_id,
                        request.chapter_number,
                        request.chapter_title,
                        content,
                    )
                else:
                    saved_result = await save_chapter_content_async(
                        novel_id=request.novel_id,
                        chapter_number=request.chapter_number,
                        title=request.chapter_title,
                        content=content,
                        word_count=word_count,
                    )
                    manuscript_integrity = saved_result.get("manuscript_integrity") or manuscript_integrity
                    chapter_result_contract = (
                        saved_result.get("chapter_result_contract")
                        or chapter_result_contract
                    )
                    saved = True
            except ChapterIntegrityBlockedError as e:
                manuscript_integrity = e.report
            except ChapterContractBlockedError as e:
                chapter_result_contract = e.report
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

        integrity_blocked = any(
            issue.get("severity") == "blocker"
            for issue in manuscript_integrity.get("issues", [])
        )
        contract_blocked = any(
            issue.get("severity") == "blocker"
            for issue in chapter_result_contract.get("issues", [])
        )
        auto_save_blocked = bool(
            (publish_blocked or integrity_blocked or contract_blocked) and request.auto_save and request.novel_id
        )

        return {
            "success": True,
            "data": {
                "content": content,
                "word_count": word_count,
                "saved": saved,
                "save_status": "saved" if saved else "blocked" if auto_save_blocked else "preview",
                "publish_compliance": publish_compliance,
                "manuscript_integrity": {
                    "passed": bool(manuscript_integrity.get("passed")),
                    "llm_calls": False,
                    "content_included": False,
                    "summary": manuscript_integrity.get("summary") or {},
                    "issues": list(manuscript_integrity.get("issues") or [])[:5],
                },
                "chapter_result_contract": {
                    "passed": bool(chapter_result_contract.get("passed")),
                    "llm_calls": False,
                    "content_included": False,
                    "summary": chapter_result_contract.get("summary") or {},
                    "field_status": chapter_result_contract.get("field_status") or {},
                    "issues": list(chapter_result_contract.get("issues") or [])[:5],
                },
                "chapter_plan_contract": {
                    "passed": bool(chapter_plan_contract.get("passed")),
                    "llm_calls": False,
                    "content_included": False,
                    "summary": chapter_plan_contract.get("summary") or {},
                    "field_status": chapter_plan_contract.get("field_status") or {},
                    "issues": list(chapter_plan_contract.get("issues") or [])[:5],
                },
                "message": (
                    "章节生成成功；因起点发布闸门阻断未自动保存"
                    if publish_blocked and auto_save_blocked
                    else "章节生成成功；因稿件完整性硬闸门阻断未自动保存"
                    if integrity_blocked and auto_save_blocked
                    else "章节生成成功；因成稿契约硬闸门阻断未自动保存"
                    if contract_blocked and auto_save_blocked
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
        from web.api.services.chapter_outline_quality import (
            analyze_outline_text,
            outline_generation_requirements,
        )

        prompt += "\n\n" + outline_generation_requirements()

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
                "outline_quality": analyze_outline_text(
                    response,
                    novel_id=novel_id,
                    expected_chapters=50,
                )["report"],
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
            genre=request.genre,
            writing_style=request.writing_style,
            ending_style=request.ending_style,
            total_chapters=request.total_chapters,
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
