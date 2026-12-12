from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import hmac
import os
import logging
import threading

logger = logging.getLogger(__name__)
router = APIRouter()


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()


def _env_int(value: Optional[str], default: int) -> int:
    if value is None:
        return default
    normalized = str(value).strip()
    try:
        return int(normalized)
    except (TypeError, ValueError):
        return default

_env_write_lock = threading.Lock()

_project_root = Path(__file__).parent.parent.parent.parent
CONFIG_FILE = Path(
    _env_value("WRIT_CONFIG_FILE", str(_project_root / ".env.local"))
)
if not CONFIG_FILE.is_absolute():
    CONFIG_FILE = _project_root / CONFIG_FILE

ADMIN_TOKEN = _env_value("ADMIN_TOKEN", "")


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


class ApiConfigRequest(BaseModel):
    provider: Optional[str] = "openai"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None
    monitoring_api_key: Optional[str] = None
    monitoring_model: Optional[str] = None
    monitoring_base_url: Optional[str] = None
    rate_limit_per_key: Optional[int] = None


class MultiKeyRequest(BaseModel):
    api_keys: List[str]
    rate_limit_per_key: int = 10


class SlotConfig(BaseModel):
    api_key: str
    model: Optional[str] = None
    base_url: Optional[str] = None
    provider: Optional[str] = None
    rate_limit: int = 10


class CrossProviderRequest(BaseModel):
    slots: List[SlotConfig]
    default_rate_limit: int = 10


class ProviderPreflightRequest(BaseModel):
    task_type: Optional[str] = "generation"
    timeout_seconds: Optional[float] = 20.0


def _read_env():
    config = {}
    if CONFIG_FILE.exists():
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                config[key.strip()] = val
    return config


def _write_env(config: dict, remove_keys: list = None):
    with _env_write_lock:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        existing = _read_env()
        existing.update({k: v for k, v in config.items() if v is not None})
        if remove_keys:
            for k in remove_keys:
                existing.pop(k, None)
        CONFIG_FILE.write_text(
            "\n".join(f"{key}={val}" for key, val in existing.items()) + "\n",
            encoding="utf-8"
        )
        try:
            import stat
            CONFIG_FILE.chmod(stat.S_IRUSR | stat.S_IWUSR)
        except (OSError, NotImplementedError):
            pass


@router.get("/")
def get_config():
    try:
        env = _read_env()
        provider = env.get("LLM_PROVIDER", env.get("DEFAULT_PROVIDER", "openai"))
        base_url = env.get("LLM_BASE_URL", env.get("OPENAI_BASE_URL", ""))
        model = env.get("LLM_MODEL", env.get("OPENAI_MODEL", ""))
        api_key_raw = env.get("LLM_API_KEY", env.get("OPENAI_API_KEY", ""))
        has_key = bool(api_key_raw)

        key_count = 0
        if api_key_raw:
            for sep in ['\n', ';', ',']:
                if sep in api_key_raw:
                    key_count = len([k.strip() for k in api_key_raw.split(sep) if k.strip()])
                    break
            if key_count == 0:
                key_count = 1

        monitoring_model = env.get("MONITORING_LLM_MODEL", "")
        monitoring_base_url = env.get("MONITORING_LLM_BASE_URL", "")
        rate_limit = _env_int(env.get("API_RATE_LIMIT_PER_KEY", "10"), 10)

        has_cross_provider = False
        cross_provider_slots = 0
        slots_json = env.get("MULTI_KEY_SLOTS", "")
        if slots_json:
            try:
                import json as json_lib
                slots_data = json_lib.loads(slots_json)
                if isinstance(slots_data, list) and len(slots_data) > 0:
                    has_cross_provider = True
                    cross_provider_slots = len(slots_data)
            except Exception as e:
                logger.warning(f"操作失败: {e}")

        return {
            "success": True,
            "data": {
                "provider": provider,
                "base_url": base_url,
                "model": model,
                "configured": has_key,
                "api_key_count": key_count,
                "monitoring_model": monitoring_model,
                "monitoring_base_url": monitoring_base_url,
                "rate_limit_per_key": rate_limit,
                "has_cross_provider": has_cross_provider,
                "cross_provider_slots": cross_provider_slots,
            }
        }
    except Exception as e:
        logger.error(f"读取API配置失败: {e}")
        raise HTTPException(status_code=500, detail="读取配置失败")


@router.post("/")
def save_config(request: Request, req: ApiConfigRequest):
    _verify_admin(request)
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
        if req.monitoring_api_key:
            updates["MONITORING_LLM_API_KEY"] = req.monitoring_api_key
        if req.monitoring_model:
            updates["MONITORING_LLM_MODEL"] = req.monitoring_model
        if req.monitoring_base_url:
            updates["MONITORING_LLM_BASE_URL"] = req.monitoring_base_url
        if req.rate_limit_per_key:
            updates["API_RATE_LIMIT_PER_KEY"] = str(req.rate_limit_per_key)

        if updates:
            _write_env(updates)

        from llm_client import reset_router
        reset_router()

        return {"success": True, "data": {"message": "配置已保存并生效"}}
    except Exception as e:
        logger.error(f"保存API配置失败: {e}")
        raise HTTPException(status_code=500, detail="保存配置失败")


@router.post("/multi-key")
def save_multi_key_config(request: Request, req: MultiKeyRequest):
    """保存多API Key配置（同提供商）"""
    _verify_admin(request)
    if not req.api_keys:
        raise HTTPException(status_code=400, detail="至少需要一个API Key")

    try:
        combined_key = ",".join(k.strip() for k in req.api_keys if k.strip())

        updates = {
            "LLM_API_KEY": combined_key,
            "OPENAI_API_KEY": combined_key,
            "API_RATE_LIMIT_PER_KEY": str(req.rate_limit_per_key),
        }
        _write_env(updates, remove_keys=["MULTI_KEY_SLOTS"])

        from llm_client import reset_router
        reset_router()

        key_count = len([k for k in req.api_keys if k.strip()])
        total_throughput = key_count * req.rate_limit_per_key

        logger.info(
            f"多API Key配置已更新: {key_count}个Key, "
            f"每Key {req.rate_limit_per_key}次/分钟, "
            f"总吞吐 {total_throughput}次/分钟"
        )

        return {
            "success": True,
            "data": {
                "message": f"已配置 {key_count} 个API Key并行，总吞吐 {total_throughput} 次/分钟",
                "key_count": key_count,
                "rate_limit_per_key": req.rate_limit_per_key,
                "total_throughput_per_min": total_throughput,
            }
        }
    except Exception as e:
        logger.error(f"保存多Key配置失败: {e}")
        raise HTTPException(status_code=500, detail="保存配置失败")


@router.post("/cross-provider")
def save_cross_provider_config(request: Request, req: CrossProviderRequest):
    """保存跨提供商多Key配置"""
    _verify_admin(request)
    if not req.slots:
        raise HTTPException(status_code=400, detail="至少需要一个Key配置")

    try:
        import json as json_lib

        slot_configs = []
        for s in req.slots:
            if not s.api_key or not s.api_key.strip():
                continue
            slot_configs.append({
                "api_key": s.api_key.strip(),
                "model": s.model or "",
                "base_url": s.base_url or "",
                "provider": s.provider or "",
                "rate_limit": s.rate_limit or req.default_rate_limit,
            })

        if not slot_configs:
            raise HTTPException(status_code=400, detail="至少需要一个有效的API Key")

        slots_json = json_lib.dumps(slot_configs, ensure_ascii=False)

        updates = {
            "MULTI_KEY_SLOTS": slots_json,
            "LLM_API_KEY": slot_configs[0]["api_key"],
            "OPENAI_API_KEY": slot_configs[0]["api_key"],
        }
        if slot_configs[0].get("base_url"):
            updates["LLM_BASE_URL"] = slot_configs[0]["base_url"]
        if slot_configs[0].get("model"):
            updates["LLM_MODEL"] = slot_configs[0]["model"]
        if slot_configs[0].get("provider"):
            updates["LLM_PROVIDER"] = slot_configs[0]["provider"]

        _write_env(updates)

        from llm_client import reset_router
        reset_router()

        providers = set()
        total_throughput = 0
        for s in slot_configs:
            p = s.get("provider") or s.get("base_url", "").split("//")[-1].split("/")[0] or "default"
            providers.add(p)
            total_throughput += s.get("rate_limit", req.default_rate_limit)

        logger.info(
            f"跨提供商配置已更新: {len(slot_configs)}个Key, "
            f"提供商: {', '.join(providers)}, "
            f"总吞吐 {total_throughput}次/分钟"
        )

        return {
            "success": True,
            "data": {
                "message": f"已配置 {len(slot_configs)} 个Key（{len(providers)}个提供商），总吞吐 {total_throughput} 次/分钟",
                "key_count": len(slot_configs),
                "provider_count": len(providers),
                "providers": list(providers),
                "total_throughput_per_min": total_throughput,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存跨提供商配置失败: {e}")
        raise HTTPException(status_code=500, detail="保存配置失败")


@router.get("/parallel-info")
def get_parallel_info():
    """获取当前多Key并行状态"""
    try:
        from llm_client import get_router
        router_instance = get_router()
        info = router_instance.get_parallel_info()

        cost_report = router_instance.get_cost_report()

        return {
            "success": True,
            "data": {
                **info,
                "cost_report": cost_report,
            }
        }
    except Exception as e:
        logger.error(f"获取并行信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取并行信息失败")


@router.post("/preflight")
async def run_provider_preflight(request: Request, req: ProviderPreflightRequest):
    """执行生成前 provider/API 最小可用性预检。"""
    _verify_admin(request)
    timeout_seconds = req.timeout_seconds or 20.0
    if timeout_seconds < 3 or timeout_seconds > 120:
        raise HTTPException(status_code=400, detail="timeout_seconds 必须在 3 到 120 秒之间")
    task_type = (req.task_type or "generation").strip() or "generation"
    try:
        from web.api.services.provider_preflight import run_provider_preflight as run_preflight
        result = await run_preflight(
            task_type=task_type,
            timeout_seconds=timeout_seconds,
        )
        return {"success": result.get("success", False), "data": result}
    except Exception as e:
        logger.error(f"Provider 预检执行失败: {e}")
        raise HTTPException(status_code=500, detail="Provider 预检执行失败")


@router.get("/providers")
def get_providers():
    """获取支持的API提供商列表"""
    providers = [
        {
            "id": "openai",
            "name": "OpenAI",
            "url": "https://api.openai.com/v1",
            "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "deepseek",
            "name": "DeepSeek",
            "url": "https://api.deepseek.com/v1",
            "models": ["deepseek-chat", "deepseek-reasoner"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "qwen",
            "name": "通义千问",
            "url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "models": ["qwen-max", "qwen-plus", "qwen-turbo"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "anthropic",
            "name": "Anthropic",
            "url": "https://api.anthropic.com",
            "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
            "default_rate_limit": 5,
            "supports_multi_key": True,
        },
        {
            "id": "minimax",
            "name": "MiniMax",
            "url": "https://api.minimaxi.com/v1",
            "models": ["MiniMax-M2.7", "abab6.5s-chat"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "siliconflow",
            "name": "SiliconFlow",
            "url": "https://api.siliconflow.cn/v1",
            "models": ["Qwen/Qwen2.5-72B-Instruct", "THUDM/glm-4-9b-chat"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "zhipu",
            "name": "智谱AI",
            "url": "https://open.bigmodel.cn/api/paas/v4",
            "models": ["glm-4", "glm-4-flash", "glm-3-turbo"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "moonshot",
            "name": "月之暗面",
            "url": "https://api.moonshot.cn/v1",
            "models": ["moonshot-v1-8k", "moonshot-v1-32k"],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
        {
            "id": "custom",
            "name": "自定义 (OpenAI兼容)",
            "url": "",
            "models": [],
            "default_rate_limit": 10,
            "supports_multi_key": True,
        },
    ]
    return {"success": True, "data": providers}
