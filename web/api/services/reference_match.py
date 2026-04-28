"""
智能参考匹配服务
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from web.database import fetch_all, fetch_one, execute_query

router = APIRouter()


class SmartSearchRequest(BaseModel):
    """智能搜索请求"""
    query: str
    plot_types: Optional[List[str]] = []
    tags: Optional[List[str]] = []
    limit: int = 10


class SearchResult(BaseModel):
    """搜索结果"""
    id: str
    title: str
    author: str
    summary: str
    plot_types: str
    tags: str
    rating: float
    relevance_score: float


@router.post("/smart-search")
async def smart_search(request: SmartSearchRequest):
    """智能搜索参考小说"""
    try:
        # 从数据库获取所有参考
        all_references = fetch_all('SELECT * FROM "references"')
        
        if not all_references:
            return {"success": True, "data": [], "message": "暂无参考数据"}
        
        # 计算相关度分数
        results = []
        query_lower = request.query.lower()
        
        for ref in all_references:
            score = 0.0
            
            # 标题匹配
            if query_lower in ref['title'].lower():
                score += 0.4
            
            # 摘要匹配
            if ref['summary'] and query_lower in ref['summary'].lower():
                score += 0.3
            
            # 剧情类型匹配
            if request.plot_types and ref['plot_types']:
                ref_types = ref['plot_types'].split(',')
                matching_types = [t for t in request.plot_types if t in ref_types]
                score += len(matching_types) * 0.1
            
            # 标签匹配
            if request.tags and ref['tags']:
                ref_tags = ref['tags'].split(',')
                matching_tags = [t for t in request.tags if t in ref_tags]
                score += len(matching_tags) * 0.05
            
            # 只返回相关度>0的结果
            if score > 0:
                results.append({
                    **ref,
                    'relevance_score': min(score, 1.0)
                })
        
        # 按相关度排序
        results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # 限制返回数量
        results = results[:request.limit]
        
        return {
            "success": True,
            "data": results,
            "total": len(results),
            "message": f"找到 {len(results)} 个相关参考"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.get("/popular")
async def get_popular_references(limit: int = 10):
    """获取热门参考"""
    try:
        references = fetch_all(
            'SELECT * FROM "references" ORDER BY view_count DESC LIMIT ?',
            (limit,)
        )
        
        return {
            "success": True,
            "data": references,
            "message": "获取成功"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/by-type/{plot_type}")
async def get_by_type(plot_type: str, limit: int = 10):
    """按类型获取参考"""
    try:
        references = fetch_all(
            'SELECT * FROM "references" WHERE plot_types LIKE ? LIMIT ?',
            (f'%{plot_type}%', limit)
        )
        
        return {
            "success": True,
            "data": references,
            "message": "获取成功"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/add-reference")
async def add_reference(
    title: str,
    author: str = "",
    plot_types: str = "",
    tags: str = "",
    summary: str = "",
    key_plots: str = ""
):
    """添加参考小说"""
    try:
        import uuid
        ref_id = str(uuid.uuid4())
        
        execute_query(
            '''INSERT INTO "references" 
               (id, title, author, plot_types, tags, summary, key_plots) 
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (ref_id, title, author, plot_types, tags, summary, key_plots)
        )
        
        return {
            "success": True,
            "reference_id": ref_id,
            "message": "参考添加成功"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.put("/increment-view/{ref_id}")
async def increment_view(ref_id: str):
    """增加浏览次数"""
    try:
        execute_query(
            'UPDATE "references" SET view_count = view_count + 1 WHERE id = ?',
            (ref_id,)
        )
        
        return {"success": True, "message": "浏览计数已更新"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")
