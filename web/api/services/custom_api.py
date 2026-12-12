"""
自定义API配置服务
"""
import asyncio
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import List, Optional
import os
import logging
from pathlib import Path

from llm_client import LLMClient

logger = logging.getLogger(__name__)

router = APIRouter()


class APITestRequest(BaseModel):
    """API测试请求"""
    api_key: str
    base_url: Optional[str] = None
    model: Optional[str] = None


# 提供商识别规则
PROVIDER_PATTERNS = {
    "openai": ["api.openai.com"],
    "anthropic": ["api.anthropic.com"],
    "deepseek": ["api.deepseek.com"],
    "minimax": ["api.minimax.chat", "api.minimaxi.com"],
    "dashscope": ["dashscope.aliyuncs.com"],
    "siliconflow": ["api.siliconflow.cn"],
    "zhipu": ["open.bigmodel.cn"],
    "moonshot": ["api.moonshot.cn"],
}


def normalize_base_url(base_url: Optional[str], provider: str) -> Optional[str]:
    """补齐已知 OpenAI 兼容提供商遗漏的 /v1 路径。"""
    if not base_url:
        return base_url
    normalized = base_url.strip().rstrip("/")
    if provider == "deepseek" and normalized in {
        "https://api.deepseek.com",
        "http://api.deepseek.com",
    }:
        return f"{normalized}/v1"
    return normalized


def detect_provider(base_url: str) -> str:
    """根据base_url自动识别提供商"""
    if not base_url:
        return "unknown"
    
    url_lower = base_url.lower()
    for provider, patterns in PROVIDER_PATTERNS.items():
        for pattern in patterns:
            if pattern in url_lower:
                return provider
    
    return "custom"


async def get_available_models(api_key: str, base_url: Optional[str] = None, provider: str = "openai") -> List[str]:
    try:
        common_models = {
            "openai": ["gpt-4", "gpt-3.5-turbo", "gpt-4-turbo"],
            "anthropic": ["claude-3-opus-20240229", "claude-3-sonnet-20240229"],
            "deepseek": ["deepseek-chat", "deepseek-coder"],
            "minimax": ["MiniMax-M2.7", "abab6.5s-chat", "abab6-chat"],
            "dashscope": ["qwen-max", "qwen-plus"],
            "siliconflow": ["Qwen/Qwen2-7B-Instruct", "THUDM/glm-4-9b-chat"],
            "zhipu": ["glm-4", "glm-3-turbo"],
            "moonshot": ["moonshot-v1-8k", "moonshot-v1-32k"],
        }
        
        return common_models.get(provider, ["default-model"])
        
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return []


@router.post("/test-connection")
async def test_connection(request: APITestRequest):
    """测试API连接"""
    try:
        provider = detect_provider(request.base_url)
        base_url = normalize_base_url(request.base_url, provider)

        if request.model:
            if provider == "custom" or provider == "openai" or provider == "minimax":
                model_to_test = f"openai/{request.model}"
            else:
                model_to_test = f"{provider}/{request.model}"
        elif provider == "openai":
            model_to_test = "openai/gpt-3.5-turbo"
        elif provider == "custom":
            model_to_test = "openai/gpt-3.5-turbo"
        elif provider == "minimax":
            model_to_test = "openai/MiniMax-M2.7"
        else:
            default_models = {
                "anthropic": "claude-3-haiku-20240307",
                "deepseek": "deepseek-chat",
                "dashscope": "qwen-turbo",
                "siliconflow": "Qwen/Qwen2-7B-Instruct",
                "zhipu": "glm-3-turbo",
                "moonshot": "moonshot-v1-8k",
            }
            default_model = default_models.get(provider, "gpt-3.5-turbo")
            model_to_test = f"{provider}/{default_model}"

        test_params = {
            "model": model_to_test,
            "messages": [{"role": "user", "content": "Hello"}],
            "max_tokens": 10,
            "api_key": request.api_key,
        }

        if provider in ("minimax", "custom") or base_url:
            test_params["api_base"] = base_url if base_url else None

        llm = LLMClient(
            api_key=request.api_key,
            model=model_to_test,
            base_url=base_url,
            allow_aios_delegate=False,
        )
        response = await llm.async_generate_text(
            prompt="Hello",
            max_tokens=10
        )
        
        # 获取可用模型
        available_models = await get_available_models(
            request.api_key,
            base_url,
            provider
        )
        
        return {
            "success": True,
            "data": {
                "message": f"✅ 连接成功！提供商: {provider}",
                "provider": provider,
                "available_models": available_models
            }
        }
        
    except Exception as e:
        error_msg = str(e)
        
        if "authentication" in error_msg.lower() or "api key" in error_msg.lower():
            message = "API密钥无效"
        elif "connection" in error_msg.lower() or "timeout" in error_msg.lower():
            message = "连接超时，请检查网络和URL"
        elif "model" in error_msg.lower():
            message = "模型不存在或不支持"
        else:
            message = "连接失败，请检查API配置"
        
        raise HTTPException(
            status_code=502,
            detail={"message": message, "provider": detect_provider(request.base_url)}
        )


@router.get("/providers")
async def list_providers():
    """列出支持的提供商"""
    providers = [
        {"id": "openai", "name": "OpenAI", "url": "https://api.openai.com/v1"},
        {"id": "anthropic", "name": "Anthropic Claude", "url": "https://api.anthropic.com"},
        {"id": "deepseek", "name": "DeepSeek", "url": "https://api.deepseek.com/v1"},
        {"id": "minimax", "name": "MiniMax", "url": "https://api.minimaxi.com/v1"},
        {"id": "dashscope", "name": "阿里云通义千问", "url": "https://dashscope.aliyuncs.com/api/v1"},
        {"id": "siliconflow", "name": "SiliconFlow", "url": "https://api.siliconflow.cn/v1"},
        {"id": "zhipu", "name": "智谱AI", "url": "https://open.bigmodel.cn/api/paas/v4"},
        {"id": "moonshot", "name": "月之暗面", "url": "https://api.moonshot.cn/v1"},
        {"id": "custom", "name": "自定义 (OpenAI兼容)", "url": ""},
    ]
    return {"success": True, "data": providers}


@router.post("/save-config")
def save_config(body: APITestRequest, request: Request):
    from web.api.routes.api_config import _verify_admin
    _verify_admin(request)
    try:
        provider = detect_provider(body.base_url) if body.base_url else "unknown"
        base_url = normalize_base_url(body.base_url, provider)

        from web.api.routes.api_config import _write_env

        updates = {}
        if provider:
            updates["LLM_PROVIDER"] = provider
            updates["DEFAULT_PROVIDER"] = provider
        if body.api_key:
            updates["LLM_API_KEY"] = body.api_key
            updates["OPENAI_API_KEY"] = body.api_key
        if base_url:
            updates["LLM_BASE_URL"] = base_url
            updates["OPENAI_BASE_URL"] = base_url
        if body.model:
            updates["LLM_MODEL"] = body.model
            updates["OPENAI_MODEL"] = body.model

        _write_env(updates, remove_keys=["MULTI_KEY_SLOTS"])

        try:
            from llm_client import reset_router
            reset_router()
        except Exception as e:
            logger.warning(f"操作失败: {e}")

        logger.info(f"API配置已保存: provider={provider}, model={body.model}")

        return {"success": True, "data": {"message": "配置已保存并即时生效", "provider": provider}}

    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")
