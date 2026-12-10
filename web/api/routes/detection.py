"""
AI检测与反检测 API路由
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


class AIDetectRequest(BaseModel):
    content: str
    provider: str = "auto"


class AntiDetectRewriteRequest(BaseModel):
    content: str
    target_ai_prob: float = 0.3
    novel_id: Optional[str] = None


@router.post("/detect")
async def detect_ai_content(req: AIDetectRequest):
    """检测文本是否为AI生成"""
    try:
        from web.api.services.ai_detector import AIDetector
        from config import Config

        config = Config()
        detector = AIDetector({
            "gptzero_api_key": getattr(config, 'gptzero_api_key', ''),
            "zerogpt_api_key": getattr(config, 'zerogpt_api_key', ''),
            "originality_api_key": getattr(config, 'originality_api_key', ''),
        })

        result = await detector.detect(req.content, provider=req.provider)

        return {"success": True, "data": {
            "is_ai": result.is_ai,
            "ai_probability": result.ai_probability,
            "provider": result.provider,
            "details": result.details
        }}
    except ImportError:
        raise HTTPException(status_code=501, detail="AI检测服务未配置")
    except Exception as e:
        logger.error(f"AI检测失败: {e}")
        raise HTTPException(status_code=500, detail="AI检测服务暂时不可用，请稍后重试")


@router.post("/rewrite")
async def anti_detect_rewrite(req: AntiDetectRewriteRequest):
    """反检测改写 — 降低AI痕迹"""
    try:
        from web.api.services.ai_detector import AIDetector, AntiDetectionRewriter
        from llm_client import get_router

        detector = AIDetector()
        detection_result = await detector.detect(req.content)

        llm_router = get_router()
        rewriter = AntiDetectionRewriter(llm_router=llm_router)

        rewritten, was_rewritten = await rewriter.rewrite(
            req.content,
            detection_result=detection_result,
            target_ai_prob=req.target_ai_prob
        )

        return {"success": True, "data": {
            "rewritten_content": rewritten,
            "was_rewritten": was_rewritten
        }}
    except ImportError:
        raise HTTPException(status_code=501, detail="反检测改写服务未配置")
    except Exception as e:
        logger.error(f"反检测改写失败: {e}")
        raise HTTPException(status_code=500, detail="反检测改写服务暂时不可用，请稍后重试")


@router.get("/chapter/{novel_id}/{chapter_number}")
async def detect_chapter(novel_id: str, chapter_number: int, provider: str = "auto"):
    """检测指定章节的AI痕迹"""
    try:
        from web.database import async_fetch_one
        from web.api.services.ai_detector import AIDetector
        from config import Config

        chapter = await async_fetch_one(
            "SELECT content, title FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, chapter_number)
        )
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")

        config = Config()
        detector = AIDetector({
            "gptzero_api_key": getattr(config, 'gptzero_api_key', ''),
            "zerogpt_api_key": getattr(config, 'zerogpt_api_key', ''),
            "originality_api_key": getattr(config, 'originality_api_key', ''),
        })

        result = await detector.detect(chapter['content'], provider=provider)

        return {
            "success": True,
            "data": {
                "chapter_number": chapter_number,
                "title": chapter['title'],
                "is_ai": result.is_ai,
                "ai_probability": result.ai_probability,
                "provider": result.provider,
                "details": result.details
            }
        }
    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=501, detail="AI检测服务未配置")
    except Exception as e:
        logger.error(f"章节AI检测失败: {e}")
        raise HTTPException(status_code=500, detail="AI检测服务暂时不可用，请稍后重试")


@router.post("/chapter/{novel_id}/{chapter_number}/rewrite")
async def rewrite_chapter(novel_id: str, chapter_number: int, target_ai_prob: float = 0.3):
    """对指定章节执行反检测改写"""
    if not 0 < target_ai_prob < 1:
        raise HTTPException(status_code=400, detail="target_ai_prob必须在0到1之间")
    try:
        from web.database import async_fetch_one
        from web.api.services.ai_detector import AIDetector, AntiDetectionRewriter
        from web.api.services.chapter_write_service import (
            ChapterContractBlockedError,
            ChapterIntegrityBlockedError,
            save_chapter_content_async,
        )
        from llm_client import get_router

        chapter = await async_fetch_one(
            "SELECT content, title FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, chapter_number)
        )
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")

        detector = AIDetector()
        detection_result = await detector.detect(chapter['content'])

        llm_router = get_router()
        rewriter = AntiDetectionRewriter(llm_router=llm_router)

        rewritten, was_rewritten = await rewriter.rewrite(
            chapter['content'],
            detection_result=detection_result,
            target_ai_prob=target_ai_prob
        )

        if was_rewritten:
            try:
                saved_result = await save_chapter_content_async(
                    novel_id=novel_id,
                    chapter_number=chapter_number,
                    title=chapter["title"],
                    content=rewritten,
                    word_count=len(rewritten),
                )
            except ChapterIntegrityBlockedError as exc:
                raise HTTPException(
                    status_code=400,
                    detail={"message": str(exc), "manuscript_integrity": exc.report},
                ) from exc
            except ChapterContractBlockedError as exc:
                raise HTTPException(
                    status_code=400,
                    detail={"message": str(exc), "chapter_result_contract": exc.report},
                ) from exc

        return {
            "success": True,
            "data": {
                "chapter_number": chapter_number,
                "title": chapter['title'],
                "was_rewritten": was_rewritten,
                "original_ai_prob": detection_result.ai_probability,
                "chapter_result_contract": (
                    saved_result.get("chapter_result_contract")
                    if "saved_result" in locals()
                    else None
                ),
                "rewritten_content_preview": rewritten[:500] if was_rewritten else None
            }
        }
    except HTTPException:
        raise
    except ImportError:
        raise HTTPException(status_code=501, detail="反检测改写服务未配置")
    except Exception as e:
        logger.error(f"章节反检测改写失败: {e}")
        raise HTTPException(status_code=500, detail="反检测改写服务暂时不可用，请稍后重试")


@router.get("/market/trends")
async def get_market_trends(genre: str = "", platform: str = "起点"):
    """获取网文市场趋势"""
    try:
        from web.api.services.agents import RadarAgent
        from llm_client import get_router

        llm_router = get_router()
        radar = RadarAgent(llm_client=llm_router.get_client("monitoring"))
        result = await radar.analyze_market(genre=genre, target_platform=platform)
        return {"success": True, "data": result}
    except ImportError:
        raise HTTPException(status_code=501, detail="市场分析服务未配置")
    except Exception as e:
        logger.error(f"市场趋势分析失败: {e}")
        raise HTTPException(status_code=500, detail="市场分析服务暂时不可用，请稍后重试")


@router.get("/market/novel/{novel_id}")
async def analyze_novel_market(novel_id: str):
    """分析指定小说的市场定位"""
    try:
        from web.api.services.agents import RadarAgent
        from llm_client import get_router

        llm_router = get_router()
        radar = RadarAgent(llm_client=llm_router.get_client("monitoring"))
        result = await radar.analyze_for_novel(novel_id)
        return {"success": True, "data": result}
    except ImportError:
        raise HTTPException(status_code=501, detail="市场分析服务未配置")
    except Exception as e:
        logger.error(f"小说市场分析失败: {e}")
        raise HTTPException(status_code=500, detail="市场分析服务暂时不可用，请稍后重试")
