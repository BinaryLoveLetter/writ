"""
数据库管理API - 支持备份、恢复、导入、导出
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
import os
import hmac
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()

from web.database import (
    backup_database,
    restore_database,
    list_backups,
    delete_backup,
    export_database,
    import_database,
    get_database_info,
    get_backup_strategy,
    DB_DIR
)
from web.api.services.auto_backup import scheduler

router = APIRouter()

ADMIN_TOKEN = _env_value("ADMIN_TOKEN", "")
_ADMIN_MODE = bool(ADMIN_TOKEN)
if not ADMIN_TOKEN:
    logger.warning("ADMIN_TOKEN is not set; database management is local-development only")


def _verify_admin(request: Request):
    if not ADMIN_TOKEN and not _env_value("AUTH_TOKEN", ""):
        client = getattr(request, "client", None)
        client_host = getattr(client, "host", "") if client else ""
        if client_host in {"127.0.0.1", "::1"}:
            return
        raise HTTPException(status_code=403, detail="管理员令牌未配置")
    auth = request.headers.get("Authorization", "").strip()
    if auth.startswith("Bearer "):
        token = auth[7:]
    elif auth.startswith("Token "):
        token = auth[6:]
    else:
        token = ""
    if not hmac.compare_digest(token.strip(), ADMIN_TOKEN):
        raise HTTPException(status_code=403, detail="需要管理员权限")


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
def get_db_info(request: Request):
    """获取数据库信息"""
    _verify_admin(request)
    try:
        info = get_database_info()
        return {"success": True, "data": info}
    except Exception as e:
        raise HTTPException(status_code=500, detail="获取数据库信息失败")


@router.get("/backup-strategy")
def get_db_backup_strategy(request: Request):
    """获取备份策略和恢复保护信息。"""
    _verify_admin(request)
    try:
        return {"success": True, "data": get_backup_strategy()}
    except Exception as e:
        raise HTTPException(status_code=500, detail="获取备份策略失败")


@router.post("/backup")
def create_backup(request: Request, backup_req: BackupRequest = None):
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
                    "backup_name": backup_path.name
                }
            }
        else:
            raise HTTPException(status_code=500, detail="备份失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail="备份失败")


@router.get("/backups")
async def list_db_backups(request: Request):
    """列出所有备份"""
    _verify_admin(request)
    try:
        backups = list_backups()
        return {"success": True, "data": backups}
    except Exception as e:
        raise HTTPException(status_code=500, detail="获取备份列表失败")


@router.post("/restore")
def restore_from_backup(http_request: Request, request: RestoreRequest):
    _verify_admin(http_request)
    """从备份恢复数据库"""
    if ".." in request.backup_name or "/" in request.backup_name or "\\" in request.backup_name:
        raise HTTPException(status_code=400, detail="非法的备份文件名")
    try:
        # 构建完整的备份文件路径
        from web.database import BACKUP_DIR
        backup_path = BACKUP_DIR / request.backup_name
        
        result = restore_database(backup_path, return_details=True)
        success = bool(result.get("success")) if isinstance(result, dict) else bool(result)
        
        if success:
            return {
                "success": True,
                "data": {
                    "message": f"数据库已从 {request.backup_name} 恢复",
                    "backup_name": request.backup_name,
                    "pre_restore_backup": result.get("pre_restore_backup") if isinstance(result, dict) else None,
                    "restore_protection": True,
                    "source_integrity": result.get("source_integrity") if isinstance(result, dict) else None,
                }
            }
        else:
            raise HTTPException(status_code=500, detail="恢复失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail="恢复失败")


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
        raise HTTPException(status_code=500, detail="删除备份失败")


@router.post("/export")
def export_db(http_request: Request, request: ExportRequest = None):
    _verify_admin(http_request)
    """导出数据库"""
    try:
        target_path = request.target_path if request else None

        if target_path:
            resolved = Path(target_path).resolve()
            try:
                resolved.relative_to(DB_DIR.resolve())
            except ValueError:
                raise HTTPException(status_code=400, detail="导出路径必须在数据目录内")
            exported_path = export_database(resolved)
        else:
            exported_path = export_database(DB_DIR)
        
        return {
            "success": True,
            "data": {
                "message": "导出成功",
                "export_path": str(exported_path)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="导出失败")


@router.post("/import")
def import_db(http_request: Request, request: ImportRequest):
    _verify_admin(http_request)
    """导入数据库"""
    resolved = Path(request.source_path).resolve()
    try:
        resolved.relative_to(DB_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="导入路径必须在数据目录内")
    try:
        success = import_database(str(resolved))
        
        if success:
            return {
                "success": True,
                "data": {"message": f"数据库已从 {request.source_path} 导入"}
            }
        else:
            raise HTTPException(status_code=500, detail="导入失败")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail="导入失败")


@router.get("/auto-backup/settings")
async def get_auto_backup_settings(request: Request):
    """获取自动备份设置"""
    _verify_admin(request)
    return {
        "success": True,
        "data": scheduler.settings
    }


@router.post("/auto-backup/settings")
async def update_auto_backup_settings(http_request: Request, request: AutoBackupSettings):
    _verify_admin(http_request)
    """更新自动备份设置"""
    try:
        settings_dict = request.model_dump()
        scheduler.update_settings(settings_dict)
        
        return {
            "success": True,
            "data": {
                "message": "自动备份设置已更新",
                "settings": scheduler.settings
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="更新设置失败")


@router.post("/auto-backup/trigger")
def trigger_auto_backup(http_request: Request):
    _verify_admin(http_request)
    """手动触发一次自动备份"""
    try:
        scheduler._perform_backup()
        return {
            "success": True,
            "data": {"message": "自动备份已触发"}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail="触发备份失败")
