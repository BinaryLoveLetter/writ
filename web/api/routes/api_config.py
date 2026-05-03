from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import os
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

_project_root = Path(__file__).parent.parent.parent
CONFIG_FILE = _project_root / ".env.local"


class ApiConfigRequest(BaseModel):
    provider: Optional[str] = "openai"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None


def _read_env():
    config = {}
    if CONFIG_FILE.exists():
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                config[key.strip()] = val.strip()
    return config


def _write_env(config: dict):
    existing = _read_env()
    existing.update({k: v for k, v in config.items() if v is not None})
    CONFIG_FILE.write_text(
        "\n".join(f"{key}={val}" for key, val in existing.items()) + "\n",
        encoding="utf-8"
    )


@router.get("/")
def get_config():
    try:
        env = _read_env()
        provider = env.get("LLM_PROVIDER", env.get("DEFAULT_PROVIDER", "openai"))
        base_url = env.get("LLM_BASE_URL", env.get("OPENAI_BASE_URL", ""))
        model = env.get("LLM_MODEL", env.get("OPENAI_MODEL", ""))
        has_key = bool(env.get("LLM_API_KEY", env.get("OPENAI_API_KEY", "")))
        return {
            "success": True,
            "data": {
                "provider": provider,
                "base_url": base_url,
                "model": model,
                "configured": has_key,
            }
        }
    except Exception as e:
        logger.error(f"读取API配置失败: {e}")
        raise HTTPException(status_code=500, detail="读取配置失败")


@router.post("/")
def save_config(req: ApiConfigRequest):
    if req.base_url and not req.base_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="API URL必须以http://或https://开头")
    try:
        updates = {}
        if req.provider:
            updates["LLM_PROVIDER"] = req.provider
            if req.provider == "openai":
                updates["DEFAULT_PROVIDER"] = "openai"
        if req.api_key:
            updates["LLM_API_KEY"] = req.api_key
            updates["OPENAI_API_KEY"] = req.api_key
        if req.base_url:
            updates["LLM_BASE_URL"] = req.base_url
            updates["OPENAI_BASE_URL"] = req.base_url
        if req.model:
            updates["LLM_MODEL"] = req.model
            updates["OPENAI_MODEL"] = req.model

        if updates:
            _write_env(updates)

        return {"success": True, "data": {"message": "配置已保存，重启后生效"}}
    except Exception as e:
        logger.error(f"保存API配置失败: {e}")
        raise HTTPException(status_code=500, detail="保存配置失败")
