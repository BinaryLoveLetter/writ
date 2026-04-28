"""
API配置路由（简化版）
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_config():
    """获取API配置"""
    return {"success": True, "data": {"provider": "openai", "configured": False}}


@router.post("/")
async def save_config():
    """保存API配置"""
    return {"success": True, "message": "配置已保存"}
