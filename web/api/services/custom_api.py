"""
自定义API配置服务
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import os
import sys
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from litellm import completion

logger = logging.getLogger(__name__)

router = APIRouter()


class APITestRequest(BaseModel):
    """API测试请求"""
    api_key: str
    base_url: Optional[str] = None
    model: Optional[str] = None


class APITestResponse(BaseModel):
    """API测试响应"""
    success: bool
    message: str
    provider: Optional[str] = None
    available_models: Optional[List[str]] = None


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
    """获取可用模型列表"""
    try:
        # 设置环境变量
        if base_url:
            os.environ['OPENAI_BASE_URL'] = base_url
        os.environ['OPENAI_API_KEY'] = api_key
        
        # 尝试调用models端点（不同提供商可能有不同的方式）
        # 这里使用一个简单的测试调用来验证连接
        test_response = completion(
            model=f"{provider}/gpt-3.5-turbo" if provider != "custom" else "gpt-3.5-turbo",
            messages=[{"role": "user", "content": "test"}],
            api_key=api_key,
            api_base=base_url
        )
        
        # 如果成功，返回常见模型列表
        # 实际应该调用各提供商的models API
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
        # 如果失败，返回空列表
        return []


@router.post("/test-connection")
async def test_connection(request: APITestRequest):
    """测试API连接"""
    try:
        # 自动识别提供商
        provider = detect_provider(request.base_url)
        
        # 测试连接
        os.environ['OPENAI_API_KEY'] = request.api_key
        if request.base_url:
            os.environ['OPENAI_BASE_URL'] = request.base_url
        
        # 发送测试请求
        # 如果用户提供了模型名称，根据提供商格式处理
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

        if provider in ("minimax", "custom") or request.base_url:
            test_params["api_base"] = request.base_url if request.base_url else None

        response = completion(**test_params)
        
        # 获取可用模型
        available_models = await get_available_models(
            request.api_key, 
            request.base_url, 
            provider
        )
        
        return APITestResponse(
            success=True,
            message=f"✅ 连接成功！提供商: {provider}",
            provider=provider,
            available_models=available_models
        )
        
    except Exception as e:
        error_msg = str(e)
        
        # 分析错误类型
        if "authentication" in error_msg.lower() or "api key" in error_msg.lower():
            message = "❌ API密钥无效"
        elif "connection" in error_msg.lower() or "timeout" in error_msg.lower():
            message = "❌ 连接超时，请检查网络和URL"
        elif "model" in error_msg.lower():
            message = "❌ 模型不存在或不支持"
        else:
            message = f"❌ 连接失败: {error_msg[:100]}"
        
        return APITestResponse(
            success=False,
            message=message,
            provider=detect_provider(request.base_url)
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
def save_config(request: APITestRequest):
    try:
        provider = detect_provider(request.base_url) if request.base_url else "unknown"

        env_file = Path(__file__).parent.parent.parent / ".env.local"

        existing = {}
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    existing[key.strip()] = val.strip()

        if provider:
            existing["LLM_PROVIDER"] = provider
            existing["DEFAULT_PROVIDER"] = provider
        if request.api_key:
            existing["LLM_API_KEY"] = request.api_key
            existing["OPENAI_API_KEY"] = request.api_key
        if request.base_url:
            existing["LLM_BASE_URL"] = request.base_url
            existing["OPENAI_BASE_URL"] = request.base_url
        if request.model:
            existing["LLM_MODEL"] = request.model
            existing["OPENAI_MODEL"] = request.model

        with open(env_file, "w", encoding="utf-8") as f:
            for key, val in existing.items():
                f.write(f"{key}={val}\n")

        os.environ["LLM_API_KEY"] = request.api_key or ""
        os.environ["OPENAI_API_KEY"] = request.api_key or ""
        if request.base_url:
            os.environ["LLM_BASE_URL"] = request.base_url
            os.environ["OPENAI_BASE_URL"] = request.base_url
        if request.model:
            os.environ["LLM_MODEL"] = request.model
            os.environ["OPENAI_MODEL"] = request.model

        logger.info(f"API配置已保存: provider={provider}, model={request.model}")

        return {"success": True, "message": "配置已保存并即时生效", "provider": provider}

    except Exception as e:
        logger.error(f"保存配置失败: {e}")
        return {"success": False, "message": f"保存失败: {str(e)}"}
