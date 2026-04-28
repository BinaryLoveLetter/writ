"""
LLM客户端封装
使用LiteLLM统一接口，支持多提供商
"""
import json
import time
from typing import Optional, Dict, Any, Union
from litellm import completion
from config import config
import logging

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM客户端类"""
    
    def __init__(self):
        """初始化LLM客户端"""
        self.config = config
        self.api_key = config.llm_api_key
        self.model = config.get_litellm_model()
        self.temperature = config.llm_temperature
        self.max_tokens = config.llm_max_tokens
        
        # 设置API密钥到环境变量（LiteLLM需要）
        import os
        if self.api_key:
            os.environ['OPENAI_API_KEY'] = self.api_key
        
        # 设置API端点
        if config.llm_base_url:
            # 自定义API端点
            self.base_url = config.llm_base_url
            os.environ['OPENAI_BASE_URL'] = self.base_url
        else:
            self.base_url = None
    
    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词（可选）
            max_tokens: 最大token数
            temperature: 温度参数
            retry_count: 重试次数
        
        Returns:
            生成的文本
        """
        messages = []
        
        # 添加系统提示词
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # 添加用户提示词
        messages.append({"role": "user", "content": prompt})
        
        # 参数
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        
        # 如果有自定义base_url
        if self.base_url:
            params["api_base"] = self.base_url
        
        # 重试机制
        last_error = None
        for attempt in range(retry_count):
            try:
                logger.info(f"调用LLM (尝试 {attempt + 1}/{retry_count})")
                
                response = completion(**params)
                
                # 提取回复内容
                content = response.choices[0].message.content
                
                logger.info(f"LLM调用成功，消耗token: {response.usage.total_tokens}")
                
                return content
            
            except Exception as e:
                last_error = e
                logger.warning(f"LLM调用失败 (尝试 {attempt + 1}/{retry_count}): {e}")
                
                if attempt < retry_count - 1:
                    # 指数退避等待
                    wait_time = 2 ** attempt
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
        
        # 所有重试都失败
        logger.error(f"LLM调用最终失败: {last_error}")
        raise last_error
    
    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        retry_count: int = 3
    ) -> Dict[str, Any]:
        """
        生成JSON格式数据
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            retry_count: 重试次数
        
        Returns:
            解析后的JSON字典
        """
        # 在prompt中强调输出JSON格式
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"
        
        response_text = self.generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count
        )
        
        # 尝试解析JSON
        try:
            # 直接解析
            return json.loads(response_text)
        except json.JSONDecodeError:
            # 尝试提取JSON代码块
            try:
                import re
                json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group(1)
                    return json.loads(json_str)
                else:
                    # 尝试找到第一个{到最后一个}
                    start = response_text.find('{')
                    end = response_text.rfind('}')
                    if start != -1 and end != -1:
                        json_str = response_text[start:end+1]
                        return json.loads(json_str)
            except Exception as e:
                logger.error(f"JSON解析失败: {e}")
                logger.error(f"原始响应: {response_text[:500]}")
                raise ValueError(f"无法解析JSON响应: {e}")
        
        raise ValueError("无法解析JSON响应")
    
    def generate_with_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        callback=None
    ) -> str:
        """
        流式生成文本（带进度回调）
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            callback: 进度回调函数
        
        Returns:
            生成的文本
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,  # 启用流式输出
        }
        
        if self.base_url:
            params["api_base"] = self.base_url
        
        try:
            response_stream = completion(**params)
            
            full_content = ""
            for chunk in response_stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_content += content
                    
                    # 调用回调
                    if callback:
                        callback(content)
            
            return full_content
        
        except Exception as e:
            logger.error(f"流式LLM调用失败: {e}")
            raise e
    
    def count_tokens(self, text: str) -> int:
        """
        计算token数量（估算）
        
        Args:
            text: 文本内容
        
        Returns:
            估算的token数
        """
        # 简单估算：中文约1.5-2个token/字，英文约0.25个token/字符
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        
        estimated_tokens = int(chinese_chars * 1.7 + other_chars * 0.25)
        return estimated_tokens
    
    def test_connection(self) -> bool:
        """
        测试API连接
        
        Returns:
            是否连接成功
        """
        try:
            response = self.generate_text(
                prompt="你好，请回复'连接成功'",
                max_tokens=10
            )
            logger.info(f"API连接测试成功: {response}")
            return True
        except Exception as e:
            logger.error(f"API连接测试失败: {e}")
            return False


# 全局LLM客户端实例
llm_client = LLMClient()


def get_llm_client() -> LLMClient:
    """获取LLM客户端实例"""
    return llm_client
