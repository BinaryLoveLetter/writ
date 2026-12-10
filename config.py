"""
配置管理模块
加载和管理LLM API配置，支持多提供商切换
"""
import os
from pathlib import Path
from typing import Optional
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings
import logging

_PROJECT_ROOT = Path(__file__).parent.resolve()
_ENV_FILE = Path(os.environ.get("WRIT_CONFIG_FILE") or (_PROJECT_ROOT / ".env.local"))
if not _ENV_FILE.is_absolute():
    _ENV_FILE = _PROJECT_ROOT / _ENV_FILE
_logger = logging.getLogger(__name__)


class Config(BaseSettings):
    """系统配置类"""

    model_config = ConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    llm_provider: str = Field(default="openai", description="LLM提供商")
    llm_api_key: str = Field(default="", description="API密钥")
    llm_model: str = Field(default="gpt-4", description="模型名称")
    llm_base_url: Optional[str] = Field(default=None, description="自定义API基础URL")
    llm_temperature: float = Field(default=0.8, ge=0.0, le=1.0, description="温度参数")
    llm_max_tokens: int = Field(default=4000, gt=0, description="最大token数")

    monitoring_llm_provider: str = Field(default="", description="监控LLM提供商（留空则使用写作模型）")
    monitoring_llm_api_key: str = Field(default="", description="监控API密钥（留空则使用写作模型密钥）")
    monitoring_llm_model: str = Field(default="", description="监控模型名称（留空则使用写作模型）")
    monitoring_llm_base_url: Optional[str] = Field(default=None, description="监控API基础URL")
    api_rate_limit_per_key: int = Field(default=10, ge=1, le=100, description="每个API Key每分钟请求限制")

    base_dir: Path = Field(default=_PROJECT_ROOT, description="项目根目录")
    data_dir: Path = Field(default=_PROJECT_ROOT / "data", description="数据目录")
    prompts_dir: Path = Field(default=_PROJECT_ROOT / "prompts", description="Prompt模板目录")
    output_dir: Path = Field(default=_PROJECT_ROOT / "output", description="输出目录")
    logs_dir: Path = Field(default=_PROJECT_ROOT / "logs", description="日志目录")

    default_chapter_count: int = Field(default=50, ge=10, le=200, description="默认章节数")
    min_chapter_words: int = Field(default=3000, description="每章最小字数")
    max_chapter_words: int = Field(default=5000, description="每章最大字数")
    
    def validate_config(self) -> bool:
        """验证配置是否有效"""
        api_key = (self.llm_api_key or "").strip()
        monitoring_api_key = (self.monitoring_llm_api_key or "").strip()
        if api_key != self.llm_api_key:
            self.llm_api_key = api_key
        if monitoring_api_key != self.monitoring_llm_api_key:
            self.monitoring_llm_api_key = monitoring_api_key
        if self.llm_base_url:
            self.llm_base_url = self.llm_base_url.strip()
        if self.monitoring_llm_base_url:
            self.monitoring_llm_base_url = self.monitoring_llm_base_url.strip()

        if not self.llm_api_key or self.llm_api_key == "your_api_key_here":
            raise ValueError(
                "未配置API密钥！请复制 .env.example 为 .env.local 并填入您的API密钥。"
            )
        
        key_provider_hints = [
            ("sk-cp-", "minimax"),
            ("sk-ant-", "anthropic"),
            ("sk-proj-", "openai"),
            ("sk-", "openai"),
        ]
        for prefix, provider in key_provider_hints:
            if self.llm_api_key.startswith(prefix) and self.llm_provider != provider:
                if self.llm_base_url:
                    _logger.info(
                        f"API Key 前缀 '{prefix}' 通常对应 {provider}，"
                        f"当前 LLM_PROVIDER={self.llm_provider}，"
                        f"LLM_BASE_URL={self.llm_base_url}。"
                        f"将通过 OpenAI 兼容协议调用，如调用失败请检查 base_url 和 key 是否匹配。"
                    )
                else:
                    _logger.warning(
                        f"⚠️  API Key 前缀 '{prefix}' 通常对应 {provider}，"
                        f"但当前 LLM_PROVIDER={self.llm_provider} 且未设置 LLM_BASE_URL。"
                        f"LLM 调用可能失败！请确认 provider 和 key 是否匹配，或设置 LLM_BASE_URL。"
                    )
                break
        
        litellm_model = self.get_litellm_model()
        _logger.info(
            f"LLM 配置: provider={self.llm_provider}, model={self.llm_model}, "
            f"litellm_model={litellm_model}, "
            f"base_url={self.llm_base_url or '(默认)'}"
        )
        
        for dir_path in [self.data_dir, self.prompts_dir, self.output_dir, self.logs_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        
        return True
    
    def get_litellm_model(self) -> str:
        """获取LiteLLM格式的模型名称"""
        provider_map = {
            "openai": "gpt-4",
            "anthropic": "claude-3-opus-20240229",
            "azure": "azure/gpt-4",
            "deepseek": "deepseek/deepseek-chat",
            "qwen": "qwen/qwen-max",
            "google": "gemini/gemini-pro",
            "minimax": "minimax/MiniMax-M2",
        }
        
        if self.llm_base_url:
            return f"openai/{self.llm_model}"
        
        if self.llm_provider in provider_map:
            return f"{self.llm_provider}/{self.llm_model}"
        
        return self.llm_model
    
    def __str__(self) -> str:
        return (
            f"Config(provider={self.llm_provider}, model={self.llm_model}, "
            f"temperature={self.llm_temperature}, max_tokens={self.llm_max_tokens})"
        )


config = Config()


def init_config():
    """初始化配置，重新加载环境变量"""
    global config
    config = Config()
    
    try:
        config.validate_config()
    except ValueError as e:
        _logger.warning("配置警告: %s", e)
    
    return config


if __name__ == "__main__":
    cfg = init_config()
    print(cfg)
