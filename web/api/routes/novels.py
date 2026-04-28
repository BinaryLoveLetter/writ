"""
小说管理API路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from uuid import uuid4
from datetime import datetime

from web.database import execute_query, fetch_one, fetch_all

router = APIRouter()


class NovelCreate(BaseModel):
    """创建小说请求"""
    title: str
    author: Optional[str] = ""
    genre: Optional[str] = "urban"


class NovelUpdate(BaseModel):
    """更新小说请求"""
    title: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    status: Optional[str] = None


@router.get("/")
async def list_novels():
    """获取小说列表"""
    novels = fetch_all("SELECT * FROM novels ORDER BY created_at DESC")
    return {"success": True, "data": novels}


@router.get("/{novel_id}")
async def get_novel(novel_id: str):
    """获取单个小说详情"""
    novel = fetch_one("SELECT * FROM novels WHERE id = ?", (novel_id,))
    if not novel:
        raise HTTPException(status_code=404, detail="小说不存在")
    return {"success": True, "data": novel}


@router.post("/")
async def create_novel(novel: NovelCreate):
    """创建新小说"""
    novel_id = str(uuid4())
    execute_query(
        "INSERT INTO novels (id, title, author, genre) VALUES (?, ?, ?, ?)",
        (novel_id, novel.title, novel.author, novel.genre)
    )
    return {"success": True, "message": "小说创建成功", "novel_id": novel_id}


@router.put("/{novel_id}")
async def update_novel(novel_id: str, novel: NovelUpdate):
    """更新小说信息"""
    updates = []
    params = []
    
    if novel.title is not None:
        updates.append("title = ?")
        params.append(novel.title)
    if novel.author is not None:
        updates.append("author = ?")
        params.append(novel.author)
    if novel.genre is not None:
        updates.append("genre = ?")
        params.append(novel.genre)
    if novel.status is not None:
        updates.append("status = ?")
        params.append(novel.status)
    
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(novel_id)
    
    query = f"UPDATE novels SET {', '.join(updates)} WHERE id = ?"
    execute_query(query, tuple(params))
    
    return {"success": True, "message": "小说更新成功"}


@router.delete("/{novel_id}")
async def delete_novel(novel_id: str):
    """删除小说"""
    execute_query("DELETE FROM novels WHERE id = ?", (novel_id,))
    return {"success": True, "message": "小说已删除"}
