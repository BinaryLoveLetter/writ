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
    
    def __init__(self, provider: str = None, api_key: str = None, model: str = None,
                 base_url: str = None, temperature: float = None, max_tokens: int = None):
        """初始化LLM客户端"""
        self.config = config
        self.api_key = api_key or config.llm_api_key
        self.model = model or config.get_litellm_model()
        self.temperature = temperature if temperature is not None else config.llm_temperature
        self.max_tokens = max_tokens or config.llm_max_tokens
        
        import os
        self._env_keys_to_set = {}
        if self.api_key:
            self._env_keys_to_set['OPENAI_API_KEY'] = self.api_key
        
        self.base_url = base_url or config.llm_base_url
        if self.base_url:
            self._env_keys_to_set['OPENAI_BASE_URL'] = self.base_url
    
    def _apply_env(self):
        import os
        for k, v in self._env_keys_to_set.items():
            os.environ[k] = v

    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        if self.base_url:
            params["api_base"] = self.base_url

        self._apply_env()
        last_error = None
        for attempt in range(retry_count):
            try:
                logger.info(f"调用LLM [{self.model}] (尝试 {attempt + 1}/{retry_count})")
                response = completion(**params)
                content = response.choices[0].message.content
                logger.info(f"LLM调用成功，消耗token: {response.usage.total_tokens}")
                return content
            except Exception as e:
                last_error = e
                logger.warning(f"LLM调用失败 (尝试 {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    wait_time = 2 ** attempt
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        logger.error(f"LLM调用最终失败: {last_error}")
        raise last_error
    
    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        retry_count: int = 3,
        max_tokens: int = None
    ) -> Dict[str, Any]:
        """
        生成JSON格式数据
        
        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            retry_count: 重试次数
            max_tokens: 最大token数（默认使用配置值，但JSON生成至少8000）
        
        Returns:
            解析后的JSON字典
        """
        # 在prompt中强调输出JSON格式
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"
        
        effective_max_tokens = max_tokens or max(self.max_tokens, 8000)
        
        response_text = self.generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count,
            max_tokens=effective_max_tokens
        )
        
        # 尝试解析JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            try:
                import re
                json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', response_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group(1)
                    try:
                        return json.loads(json_str)
                    except json.JSONDecodeError:
                        pass

                for opener, closer in [('[', ']'), ('{', '}')]:
                    start = response_text.find(opener)
                    if start != -1:
                        end = response_text.rfind(closer)
                        if end != -1 and end > start:
                            json_str = response_text[start:end + 1]
                            try:
                                return json.loads(json_str)
                            except json.JSONDecodeError:
                                pass

                        end = len(response_text)
                        while end > start:
                            json_str = response_text[start:end]
                            try:
                                return json.loads(json_str)
                            except json.JSONDecodeError:
                                last_comma = json_str.rfind(',')
                                if last_comma == -1:
                                    break
                                if opener == '[':
                                    json_str = json_str[:last_comma] + ']'
                                else:
                                    json_str = json_str[:last_comma] + '}'
                                try:
                                    return json.loads(json_str)
                                except json.JSONDecodeError:
                                    end = last_comma
                                    continue
                            break

                raise ValueError("无法提取有效JSON")
            except ValueError:
                raise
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


_router_instance = None

def get_router() -> "LLMRouter":
    global _router_instance
    if _router_instance is None:
        _router_instance = LLMRouter()
    return _router_instance


class LLMRouter:
    """
    写作/监控双模型路由器
    
    借鉴xuanji-write的写作/监控双API路由方案：
    - 写作任务（章节正文、Patch生成）使用贵模型
    - 监控任务（伏笔追踪、质量检查、情感分析等）使用便宜模型
    - 不配置监控模型时自动fallback到写作模型
    """

    TASK_WRITING = "writing"
    TASK_MONITORING = "monitoring"

    TASK_MODEL_MAP = {
        "chapter_generation": "writing",
        "patch_generation": "writing",
        "editor_agent": "writing",
        "foreshadow_tracking": "monitoring",
        "hook_detection": "monitoring",
        "hook_resolution": "monitoring",
        "quality_check": "monitoring",
        "emotional_analysis": "monitoring",
        "timeline_extraction": "monitoring",
        "event_relation_extraction": "monitoring",
        "self_check": "monitoring",
        "critic_evaluation": "monitoring",
        "verifier_check": "monitoring",
        "reader_simulation": "monitoring",
        "speech_sample_extraction": "monitoring",
        "plot_repetition_check": "monitoring",
        "context_hygiene": "monitoring",
        "consistency_check": "monitoring",
    }

    def __init__(self, writing_client: LLMClient = None, monitoring_client: LLMClient = None):
        self.writing_client = writing_client or LLMClient()
        self.monitoring_client = monitoring_client or self._create_monitoring_client()
        self._cost_tracker = {"writing": 0, "monitoring": 0}

    def _create_monitoring_client(self) -> LLMClient:
        cfg = config
        if not cfg.monitoring_llm_model:
            return self.writing_client

        try:
            provider = cfg.monitoring_llm_provider or cfg.llm_provider
            api_key = cfg.monitoring_llm_api_key or cfg.llm_api_key
            base_url = cfg.monitoring_llm_base_url or cfg.llm_base_url

            if base_url:
                model = cfg.monitoring_llm_model
            elif provider:
                model = f"{provider}/{cfg.monitoring_llm_model}"
            else:
                model = cfg.monitoring_llm_model

            client = LLMClient(
                provider=provider,
                api_key=api_key,
                model=model,
                base_url=base_url,
                temperature=0.3,
                max_tokens=2000
            )
            logger.info(f"监控模型已配置: {model}")
            return client
        except Exception as e:
            logger.warning(f"监控模型创建失败，fallback到写作模型: {e}")
            return self.writing_client

    def get_client(self, task_type: str) -> LLMClient:
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        return self.monitoring_client if model_type == "monitoring" else self.writing_client

    def generate_text(self, task_type: str, prompt: str, **kwargs) -> str:
        client = self.get_client(task_type)
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        self._cost_tracker[model_type] += 1
        return client.generate_text(prompt=prompt, **kwargs)

    def generate_json(self, task_type: str, prompt: str, **kwargs) -> Dict[str, Any]:
        client = self.get_client(task_type)
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        self._cost_tracker[model_type] += 1
        return client.generate_json(prompt=prompt, **kwargs)

    def get_cost_report(self) -> Dict:
        total = self._cost_tracker["writing"] + self._cost_tracker["monitoring"]
        return {
            "writing_calls": self._cost_tracker["writing"],
            "monitoring_calls": self._cost_tracker["monitoring"],
            "total_calls": total,
            "monitoring_ratio": self._cost_tracker["monitoring"] / max(total, 1),
            "writing_model": self.writing_client.model,
            "monitoring_model": self.monitoring_client.model,
            "is_dual_model": self.monitoring_client is not self.writing_client
        }


def get_llm_router() -> LLMRouter:
    """获取LLM路由器实例"""
    return LLMRouter()
