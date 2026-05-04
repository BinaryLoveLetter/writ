"""
配置管理模块
加载和管理LLM API配置，支持多提供商切换
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """系统配置类"""
    
    # LLM配置
    llm_provider: str = Field(default="openai", description="LLM提供商")
    llm_api_key: str = Field(default="", description="API密钥")
    llm_model: str = Field(default="gpt-4", description="模型名称")
    llm_base_url: Optional[str] = Field(default=None, description="自定义API基础URL")
    llm_temperature: float = Field(default=0.8, ge=0.0, le=1.0, description="温度参数")
    llm_max_tokens: int = Field(default=4000, gt=0, description="最大token数")

    # 监控模型配置（高频低精度任务使用便宜模型，节省成本）
    monitoring_llm_provider: str = Field(default="", description="监控LLM提供商（留空则使用写作模型）")
    monitoring_llm_api_key: str = Field(default="", description="监控API密钥（留空则使用写作模型密钥）")
    monitoring_llm_model: str = Field(default="", description="监控模型名称（留空则使用写作模型）")
    monitoring_llm_base_url: Optional[str] = Field(default=None, description="监控API基础URL")
    api_rate_limit_per_key: int = Field(default=10, ge=1, le=100, description="每个API Key每分钟请求限制")
    
    # 项目路径配置（使用相对路径）
    base_dir: Path = Field(default=Path(__file__).parent, description="项目根目录")
    data_dir: Path = Field(default=Path(__file__).parent / "data", description="数据目录")
    prompts_dir: Path = Field(default=Path(__file__).parent / "prompts", description="Prompt模板目录")
    output_dir: Path = Field(default=Path(__file__).parent / "output", description="输出目录")
    logs_dir: Path = Field(default=Path(__file__).parent / "logs", description="日志目录")
    
    # 小说配置
    default_chapter_count: int = Field(default=50, ge=10, le=200, description="默认章节数")
    min_chapter_words: int = Field(default=3000, description="每章最小字数")
    max_chapter_words: int = Field(default=5000, description="每章最大字数")
    
    class Config:
        env_file = ".env.local"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # 忽略额外字段
    
    def validate_config(self) -> bool:
        """验证配置是否有效"""
        if not self.llm_api_key or self.llm_api_key == "your_api_key_here":
            raise ValueError(
                "未配置API密钥！请复制 .env.example 为 .env.local 并填入您的API密钥。"
            )
        
        # 确保目录存在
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
            "minimax": "minimax/abab6.5-chat",
        }
        
        if self.llm_base_url:
            # 自定义API端点
            return f"openai/{self.llm_model}"
        
        # 使用提供商前缀
        if self.llm_provider in provider_map:
            return f"{self.llm_provider}/{self.llm_model}"
        
        return self.llm_model
    
    def __str__(self) -> str:
        return (
            f"Config(provider={self.llm_provider}, model={self.llm_model}, "
            f"temperature={self.llm_temperature}, max_tokens={self.llm_max_tokens})"
        )


# 全局配置实例
config = Config()


def init_config():
    """初始化配置，加载环境变量"""
    env_file = Path(__file__).parent / ".env.local"
    if env_file.exists():
        load_dotenv(env_file, override=True)
    
    # 重新创建配置实例以加载环境变量
    global config
    config = Config()
    
    try:
        config.validate_config()
    except ValueError as e:
        print(f"⚠️  配置警告: {e}")
    
    return config


if __name__ == "__main__":
    # 测试配置加载
    cfg = init_config()
    print(cfg)
