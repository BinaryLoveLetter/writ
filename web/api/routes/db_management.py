"""
数据库管理API - 支持备份、恢复、导入、导出
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from web.database import (
    backup_database,
    restore_database,
    list_backups,
    delete_backup,
    export_database,
    import_database,
    get_database_info
)
from web.api.services.auto_backup import scheduler

router = APIRouter()

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")


def _verify_admin(request: Request):
    if not ADMIN_TOKEN:
        return
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "") if auth.startswith("Bearer ") else ""
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="未授权访问")


class BackupRequest(BaseModel):
    """备份请求"""
    backup_name: Optional[str] = None


class RestoreRequest(BaseModel):
    """恢复请求"""
    backup_name: str


class ImportRequest(BaseModel):
    """导入请求"""
    source_path: str


class ExportRequest(BaseModel):
    """导出请求"""
    target_path: Optional[str] = None


class AutoBackupSettings(BaseModel):
    """自动备份设置"""
    enabled: bool = False
    frequency: str = "daily"  # daily/weekly/monthly
    time: str = "02:00"
    retention_days: int = 30


@router.get("/info")
async def get_db_info():
    """获取数据库信息"""
    try:
        info = get_database_info()
        return {"success": True, "data": info}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据库信息失败: {str(e)}")


@router.post("/backup")
async def create_backup(request: Request, backup_req: BackupRequest = None):
    """创建数据库备份"""
    _verify_admin(request)
    try:
        backup_name = backup_req.backup_name if backup_req else None
        backup_path = backup_database(backup_name)
        
        if backup_path:
            return {
                "success": True,
                "data": {
                    "message": "备份成功",
                    "backup_path": str(backup_path),
                    "backup_name": backup_path.name
                }
            }
        else:
            raise HTTPException(status_code=500, detail="备份失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"备份失败: {str(e)}")


@router.get("/backups")
async def list_db_backups():
    """列出所有备份"""
    try:
        backups = list_backups()
        return {"success": True, "data": backups}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取备份列表失败: {str(e)}")


@router.post("/restore")
async def restore_from_backup(http_request: Request, request: RestoreRequest):
    _verify_admin(http_request)
    """从备份恢复数据库"""
    if ".." in request.backup_name or "/" in request.backup_name or "\\" in request.backup_name:
        raise HTTPException(status_code=400, detail="非法的备份文件名")
    try:
        # 构建完整的备份文件路径
        from web.database import BACKUP_DIR
        backup_path = BACKUP_DIR / request.backup_name
        
        success = restore_database(backup_path)
        
        if success:
            return {
                "success": True,
                "data": {"message": f"数据库已从 {request.backup_name} 恢复"}
            }
        else:
            raise HTTPException(status_code=500, detail="恢复失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"恢复失败: {str(e)}")


@router.delete("/backup/{backup_name}")
async def remove_backup(http_request: Request, backup_name: str):
    _verify_admin(http_request)
    """删除指定备份"""
    if ".." in backup_name or "/" in backup_name or "\\" in backup_name:
        raise HTTPException(status_code=400, detail="非法的备份文件名")
    try:
        success = delete_backup(backup_name)
        
        if success:
            return {
                "success": True,
                "data": {"message": f"备份 {backup_name} 已删除"}
            }
        else:
            raise HTTPException(status_code=404, detail="备份文件不存在")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除备份失败: {str(e)}")


@router.post("/export")
async def export_db(http_request: Request, request: ExportRequest = None):
    _verify_admin(http_request)
    """导出数据库"""
    try:
        target_path = request.target_path if request else None
        
        if target_path:
            exported_path = export_database(target_path)
        else:
            # 默认导出到当前目录
            exported_path = export_database(Path("."))
        
        return {
            "success": True,
            "data": {
                "message": "导出成功",
                "export_path": str(exported_path)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


@router.post("/import")
async def import_db(http_request: Request, request: ImportRequest):
    _verify_admin(http_request)
    """导入数据库"""
    if ".." in request.source_path:
        raise HTTPException(status_code=400, detail="非法的源路径")
    try:
        success = import_database(request.source_path)
        
        if success:
            return {
                "success": True,
                "data": {"message": f"数据库已从 {request.source_path} 导入"}
            }
        else:
            raise HTTPException(status_code=500, detail="导入失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")


@router.get("/auto-backup/settings")
async def get_auto_backup_settings():
    """获取自动备份设置"""
    return {
        "success": True,
        "data": scheduler.settings
    }


@router.post("/auto-backup/settings")
async def update_auto_backup_settings(request: AutoBackupSettings):
    """更新自动备份设置"""
    try:
        settings_dict = request.dict()
        scheduler.update_settings(settings_dict)
        
        return {
            "success": True,
            "data": {
                "message": "自动备份设置已更新",
                "settings": scheduler.settings
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新设置失败: {str(e)}")


@router.post("/auto-backup/trigger")
async def trigger_auto_backup():
    """手动触发一次自动备份"""
    try:
        scheduler._perform_backup()
        return {
            "success": True,
            "data": {"message": "自动备份已触发"}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"触发备份失败: {str(e)}")
