"""
章节管理API路由（简化版）
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4

from web.database import execute_query, fetch_one, fetch_all

router = APIRouter()


class ChapterCreate(BaseModel):
    novel_id: str
    chapter_number: Optional[int] = None
    title: str
    outline: Optional[str] = None
    content: Optional[str] = ""


@router.get("/")
async def list_chapters(novel_id: str):
    """获取章节列表"""
    chapters = fetch_all(
        "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number",
        (novel_id,)
    )
    return {"success": True, "data": chapters}


@router.post("/")
async def create_chapter(chapter: ChapterCreate):
    """创建章节（支持大纲和正文）"""
    results = []
    
    if chapter.outline:
        outline_id = str(uuid4())
        ch_num = chapter.chapter_number
        if ch_num is None:
            existing = fetch_all(
                "SELECT * FROM chapter_outlines WHERE novel_id = ? ORDER BY chapter_number DESC LIMIT 1",
                (chapter.novel_id,)
            )
            ch_num = (existing[0]["chapter_number"] + 1) if existing else 1
        existing_outline = fetch_one(
            "SELECT id FROM chapter_outlines WHERE novel_id = ? AND chapter_number = ?",
            (chapter.novel_id, ch_num)
        )
        if existing_outline:
            execute_query(
                "UPDATE chapter_outlines SET title = ?, outline = ? WHERE novel_id = ? AND chapter_number = ?",
                (chapter.title, chapter.outline, chapter.novel_id, ch_num)
            )
            results.append(f"大纲第{ch_num}章已更新")
        else:
            execute_query(
                "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
                (outline_id, chapter.novel_id, ch_num, chapter.title, chapter.outline)
            )
            results.append(f"大纲第{ch_num}章已创建")
    
    if chapter.content:
        chapter_id = str(uuid4())
        ch_num = chapter.chapter_number
        if ch_num is None:
            existing = fetch_all(
                "SELECT * FROM chapters WHERE novel_id = ? ORDER BY chapter_number DESC LIMIT 1",
                (chapter.novel_id,)
            )
            ch_num = (existing[0]["chapter_number"] + 1) if existing else 1
        word_count = len(chapter.content)
        existing_ch = fetch_one(
            "SELECT id FROM chapters WHERE novel_id = ? AND chapter_number = ?",
            (chapter.novel_id, ch_num)
        )
        if existing_ch:
            execute_query(
                "UPDATE chapters SET title = ?, content = ?, word_count = ?, updated_at = CURRENT_TIMESTAMP WHERE novel_id = ? AND chapter_number = ?",
                (chapter.title, chapter.content, word_count, chapter.novel_id, ch_num)
            )
            results.append(f"正文第{ch_num}章已更新")
        else:
            execute_query(
                "INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count) VALUES (?, ?, ?, ?, ?, ?)",
                (chapter_id, chapter.novel_id, ch_num, chapter.title, chapter.content, word_count)
            )
            results.append(f"正文第{ch_num}章已创建")
    
    if not results:
        ch_num = chapter.chapter_number or 1
        outline_id = str(uuid4())
        execute_query(
            "INSERT INTO chapter_outlines (id, novel_id, chapter_number, title, outline) VALUES (?, ?, ?, ?, ?)",
            (outline_id, chapter.novel_id, ch_num, chapter.title, "")
        )
        results.append(f"大纲第{ch_num}章已创建（空大纲）")
    
    return {"success": True, "message": "；".join(results)}


@router.delete("/{chapter_id}")
async def delete_chapter(chapter_id: str):
    """删除章节"""
    chapter = fetch_one("SELECT * FROM chapters WHERE id = ?", (chapter_id,))
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    execute_query("DELETE FROM chapters WHERE id = ?", (chapter_id,))
    return {"success": True, "message": "章节已删除"}


@router.get("/self-check/{novel_id}/{chapter_number}")
async def get_self_check_result(novel_id: str, chapter_number: int):
    """获取章节自检结果"""
    try:
        result = fetch_one(
            "SELECT * FROM chapter_self_checks WHERE novel_id = ? AND chapter_number = ?",
            (novel_id, chapter_number)
        )
        if not result:
            return {"success": True, "has_check": False, "message": "暂无自检结果"}
        return {"success": True, "has_check": True, "data": result}
    except Exception as e:
        return {"success": True, "has_check": False, "message": f"查询失败: {str(e)}"}


@router.get("/self-checks/{novel_id}")
async def get_all_self_checks(novel_id: str):
    """获取小说所有章节的自检结果"""
    try:
        results = fetch_all(
            "SELECT * FROM chapter_self_checks WHERE novel_id = ? ORDER BY chapter_number",
            (novel_id,)
        )
        return {"success": True, "data": results}
    except Exception as e:
        return {"success": True, "data": [], "message": f"查询失败: {str(e)}"}
