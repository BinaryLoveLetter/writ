"""
LLM客户端封装
使用LiteLLM统一接口，支持多提供商、多API Key并行
"""
import json
import os
import time
import threading
import urllib.error
import urllib.request
from typing import Optional, Dict, Any, Union, List
from litellm import completion, acompletion
import logging
import config as _config_module

logger = logging.getLogger(__name__)


def _env_int(value: Optional[str], default: int) -> int:
    if value is None:
        return default
    normalized = str(value).strip()
    try:
        return int(normalized)
    except (TypeError, ValueError):
        return default


def _parse_multi_keys(key_str: str) -> List[str]:
    """解析多 API Key 字符串，支持逗号、换行、分号分隔"""
    if not key_str:
        return []
    keys = []
    for sep in ['\n', ';', ',']:
        if sep in key_str:
            keys = [k.strip() for k in key_str.split(sep) if k.strip()]
            break
    if not keys:
        keys = [key_str.strip()]
    return [k for k in keys if k and k != 'your_api_key_here']


def _aios_mimo_delegate_config() -> Optional[Dict[str, str]]:
    """读取 AIOS 统一 LLM MiMo 委派配置；只返回内存值，不写入日志或文件。"""
    api_key = os.environ.get("AIOS_LLM_MIMO_API_KEY") or os.environ.get("AIOS_LLM_API_KEY") or ""
    base_url = os.environ.get("AIOS_LLM_MIMO_BASE_URL") or os.environ.get("AIOS_LLM_BASE_URL") or ""
    model = os.environ.get("AIOS_LLM_MIMO_MODEL") or os.environ.get("AIOS_LLM_MODEL_NAME") or ""
    provider = (os.environ.get("AIOS_LLM_PROVIDER") or "").strip().lower()
    if provider not in {"", "mimo"} and not os.environ.get("AIOS_LLM_MIMO_API_KEY"):
        return None
    if not api_key.strip() or not base_url.strip() or not model.strip():
        return None
    return {
        "api_key": api_key.strip(),
        "base_url": base_url.strip(),
        "model": model.strip(),
    }


def _combined_prompt(prompt: str, system_prompt: Optional[str]) -> str:
    if not system_prompt:
        return prompt
    return f"{system_prompt}\n\n{prompt}"


def _aios_mimo_model(model: str) -> str:
    normalized = model.strip()
    aliases = {
        "mimo-2.5pro": "mimo-v2.5-pro",
        "mimo-2.5-pro": "mimo-v2.5-pro",
        "mimo-v2.5pro": "mimo-v2.5-pro",
        "mimo-v2.5-pro": "mimo-v2.5-pro",
    }
    return aliases.get(normalized, normalized)


def _join_openai_compatible_url(base_url: str) -> str:
    normalized_base = base_url.rstrip("/")
    normalized_path = "/v1/chat/completions"
    if normalized_base.endswith(normalized_path):
        return normalized_base
    if normalized_base.endswith("/v1"):
        normalized_path = "/chat/completions"
    return normalized_base + normalized_path


async def _aios_mimo_async_generate_text(
    *,
    delegate: Dict[str, str],
    prompt: str,
    system_prompt: Optional[str],
    max_tokens: int,
    temperature: float,
    timeout_seconds: float,
) -> str:
    import asyncio

    return await asyncio.to_thread(
        _aios_mimo_generate_text_sync,
        delegate=delegate,
        prompt=prompt,
        system_prompt=system_prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        timeout_seconds=timeout_seconds,
    )


def _aios_mimo_generate_text_sync(
    *,
    delegate: Dict[str, str],
    prompt: str,
    system_prompt: Optional[str],
    max_tokens: int,
    temperature: float,
    timeout_seconds: float,
) -> str:
    payload = {
        "model": _aios_mimo_model(delegate["model"]),
        "messages": [{"role": "user", "content": _combined_prompt(prompt, system_prompt)}],
        "temperature": temperature,
        "stream": False,
        "max_completion_tokens": max_tokens,
        "thinking": {"type": "disabled"},
    }
    request = urllib.request.Request(
        _join_openai_compatible_url(delegate["base_url"]),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "api-key": delegate["api_key"],
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:  # nosec B310
            raw = response.read(2 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"AIOS MiMo provider HTTP error: {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("AIOS MiMo provider network error") from exc
    if len(raw) > 2 * 1024 * 1024:
        raise RuntimeError("AIOS MiMo provider response too large")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("AIOS MiMo provider response invalid") from exc
    choices = data.get("choices") if isinstance(data, dict) else None
    first = choices[0] if isinstance(choices, list) and choices else None
    message = first.get("message") if isinstance(first, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("AIOS MiMo provider response missing text")
    return content


class LLMClient:
    """LLM客户端类"""

    def __init__(self, provider: str = None, api_key: str = None, model: str = None,
                 base_url: str = None, temperature: float = None, max_tokens: int = None,
                 allow_aios_delegate: bool = True):
        _cfg = _config_module.config
        self.api_key = api_key or _cfg.llm_api_key
        self.model = model or _cfg.get_litellm_model()
        self.temperature = temperature if temperature is not None else _cfg.llm_temperature
        self.max_tokens = max_tokens or _cfg.llm_max_tokens
        self.base_url = base_url or _cfg.llm_base_url
        has_explicit_provider_config = any(
            value is not None for value in (api_key, model, base_url)
        )
        self.allow_aios_delegate = (
            allow_aios_delegate and not has_explicit_provider_config
        )

    DEFAULT_TIMEOUT = 120

    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3,
        timeout: Optional[float] = None,
        **kwargs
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
            "api_key": self.api_key,
            "timeout": timeout or self.DEFAULT_TIMEOUT,
        }
        if self.base_url:
            params["api_base"] = self.base_url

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
        max_tokens: int = None,
        **kwargs
    ) -> Dict[str, Any]:
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"

        effective_max_tokens = max_tokens or max(self.max_tokens, 8000)

        response_text = self.generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count,
            max_tokens=effective_max_tokens,
            **kwargs
        )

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

    def generate_with_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        callback=None
    ) -> str:
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        params = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
            "api_key": self.api_key,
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

                    if callback:
                        callback(content)

            return full_content

        except Exception as e:
            logger.error(f"流式LLM调用失败: {e}")
            raise e

    def count_tokens(self, text: str) -> int:
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        estimated_tokens = int(chinese_chars * 1.7 + other_chars * 0.25)
        return estimated_tokens

    async def async_generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3,
        timeout: Optional[float] = None,
        **kwargs
    ) -> str:
        aios_delegate = (
            _aios_mimo_delegate_config()
            if getattr(self, "allow_aios_delegate", True)
            else None
        )
        if aios_delegate:
            try:
                return await _aios_mimo_async_generate_text(
                    delegate=aios_delegate,
                    prompt=prompt,
                    system_prompt=system_prompt,
                    max_tokens=max_tokens or self.max_tokens,
                    temperature=temperature if temperature is not None else self.temperature,
                    timeout_seconds=timeout or self.DEFAULT_TIMEOUT,
                )
            except Exception as e:
                logger.error(f"AIOS MiMo 委派调用失败: {e}")
                raise

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "api_key": self.api_key,
            "timeout": timeout or self.DEFAULT_TIMEOUT,
        }
        if self.base_url:
            params["api_base"] = self.base_url

        last_error = None
        for attempt in range(retry_count):
            try:
                logger.info(f"异步调用LLM [{self.model}] (尝试 {attempt + 1}/{retry_count})")
                response = await acompletion(**params)
                content = response.choices[0].message.content
                usage = getattr(response, "usage", None)
                total_tokens = getattr(usage, "total_tokens", None) if usage else None
                logger.info(f"LLM异步调用成功，消耗token: {total_tokens or 0}")
                return content
            except Exception as e:
                last_error = e
                logger.warning(f"LLM异步调用失败 (尝试 {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    import asyncio
                    wait_time = 2 ** attempt
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)

        logger.error(f"LLM异步调用最终失败: {last_error}")
        raise last_error

    async def async_generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        retry_count: int = 3,
        max_tokens: int = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"

        effective_max_tokens = max_tokens or max(self.max_tokens, 8000)

        response_text = await self.async_generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count,
            max_tokens=effective_max_tokens,
            temperature=temperature,
            **kwargs
        )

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

    def test_connection(self) -> bool:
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


class KeySlot:
    """单个API Key槽位，独立限流，支持独立提供商配置"""

    def __init__(self, api_key: str, rate_limit: int = 10,
                 model: str = None, base_url: str = None, provider: str = None):
        self.api_key = api_key
        self.rate_limit = rate_limit
        self.model = model
        self.base_url = base_url
        self.provider = provider
        self.request_times: List[float] = []
        self._lock = threading.Lock()
        self.call_count = 0
        self.error_count = 0

    @property
    def display_name(self) -> str:
        if self.provider:
            return f"{self.provider}/{self.model or '?'}"
        if self.base_url:
            host = self.base_url.split("//")[-1].split("/")[0]
            return f"{host}/{self.model or '?'}"
        return f"Key#{id(self) % 10000}"

    def acquire(self, timeout: float = 120) -> bool:
        """获取许可，超时返回False"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self._lock:
                now = time.time()
                self.request_times = [
                    t for t in self.request_times if now - t < 60
                ]
                if len(self.request_times) < self.rate_limit:
                    self.request_times.append(now)
                    self.call_count += 1
                    return True
                oldest = min(self.request_times)
                wait = 60 - (now - oldest) + 0.1
            time.sleep(min(wait, 5))
        return False

    def report_error(self):
        self.error_count += 1


class MultiKeyLLMClient:
    """
    多API Key并行客户端（支持跨提供商）

    每个Key槽位可以有独立的provider/model/base_url，
    实现真正的跨提供商并行调用。

    示例：
      - DeepSeek x2 + OpenAI x1 + Qwen x3 = 6个Key并行
      - 总吞吐 = 各Key速率限制之和

    用法与LLMClient完全兼容，可直接替换。
    """

    def __init__(self, api_keys: List[str], model: str = None,
                 base_url: str = None, temperature: float = None,
                 max_tokens: int = None, rate_limit_per_key: int = 10,
                 slot_configs: List[Dict] = None):
        """
        Args:
            api_keys: API Key列表（同提供商模式）
            model: 默认模型
            base_url: 默认base_url
            temperature: 温度
            max_tokens: 最大token
            rate_limit_per_key: 每Key速率限制
            slot_configs: 每个Key的独立配置列表，格式：
                [{"api_key": "sk-xxx", "model": "deepseek-chat", "base_url": "https://api.deepseek.com/v1", "provider": "deepseek", "rate_limit": 10}, ...]
        """
        if not api_keys and not slot_configs:
            raise ValueError("至少需要一个API Key或slot配置")

        _cfg = _config_module.config
        self.model = model or _cfg.get_litellm_model()
        self.base_url = base_url or _cfg.llm_base_url
        self.temperature = temperature if temperature is not None else _cfg.llm_temperature
        self.max_tokens = max_tokens or _cfg.llm_max_tokens
        self.rate_limit_per_key = rate_limit_per_key

        self.slots: List[KeySlot] = []

        if slot_configs:
            for sc in slot_configs:
                self.slots.append(KeySlot(
                    api_key=sc.get("api_key", ""),
                    rate_limit=sc.get("rate_limit", rate_limit_per_key),
                    model=sc.get("model"),
                    base_url=sc.get("base_url"),
                    provider=sc.get("provider")
                ))
        else:
            for key in api_keys:
                self.slots.append(KeySlot(key.strip(), rate_limit_per_key))

        self._round_robin_idx = 0
        self._rr_lock = threading.Lock()

        self._total_calls = 0
        self._total_errors = 0

        self._affinity_map: Dict[str, KeySlot] = {}
        self._affinity_lock = threading.Lock()

        providers = set()
        for s in self.slots:
            providers.add(s.display_name)
        total_throughput = sum(s.rate_limit for s in self.slots)

        logger.info(
            f"MultiKeyLLMClient 初始化: {len(self.slots)}个Key, "
            f"提供商: {', '.join(providers)}, "
            f"总吞吐 {total_throughput}次/分钟"
        )

    @property
    def api_key(self) -> str:
        return self.slots[0].api_key if self.slots else ""

    def _pick_slot(self) -> KeySlot:
        with self._rr_lock:
            idx = self._round_robin_idx
            self._round_robin_idx = (self._round_robin_idx + 1) % len(self.slots)
            return self.slots[idx]

    def _pick_fastest_slot(self) -> KeySlot:
        """选择当前最空闲的Key槽位"""
        best = None
        best_pending = float('inf')
        for slot in self.slots:
            with slot._lock:
                now = time.time()
                pending = len([t for t in slot.request_times if now - t < 60])
            if pending < best_pending:
                best_pending = pending
                best = slot
        return best or self.slots[0]

    def _pick_affinity_slot(self, affinity_key: str) -> KeySlot:
        """亲和性调度：同一affinity_key尽量使用同一个slot"""
        if not affinity_key:
            return self._pick_fastest_slot()

        with self._affinity_lock:
            preferred = self._affinity_map.get(affinity_key)
            if preferred and preferred in self.slots:
                with preferred._lock:
                    now = time.time()
                    pending = len([t for t in preferred.request_times if now - t < 60])
                if pending < preferred.rate_limit * 0.8:
                    return preferred

            best = None
            best_pending = float('inf')
            for slot in self.slots:
                with slot._lock:
                    now = time.time()
                    pending = len([t for t in slot.request_times if now - t < 60])
                if pending < best_pending:
                    best_pending = pending
                    best = slot

            if best:
                self._affinity_map[affinity_key] = best
            return best or self.slots[0]

    def _build_params_for_slot(self, slot: KeySlot, messages: list,
                                temperature: float = None,
                                max_tokens: int = None) -> dict:
        """根据slot的独立配置构建LLM调用参数"""
        model = slot.model or self.model
        base_url = slot.base_url or self.base_url

        if slot.provider and not slot.model and not base_url:
            model = f"{slot.provider}/{model}"

        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }
        if base_url:
            params["api_base"] = base_url
        return params

    def _call_with_slot(self, slot: KeySlot, params: dict, retry_count: int = 3) -> str:
        """使用指定Key槽位发起LLM调用"""
        params["api_key"] = slot.api_key

        slot_base_url = slot.base_url or self.base_url
        if slot_base_url:
            params["api_base"] = slot_base_url

        last_error = None
        for attempt in range(retry_count):
            try:
                logger.info(
                    f"调用LLM [{params.get('model', self.model)}] "
                    f"{slot.display_name} "
                    f"(尝试 {attempt + 1}/{retry_count})"
                )
                response = completion(**params)
                content = response.choices[0].message.content
                logger.info(f"LLM调用成功，消耗token: {response.usage.total_tokens}")
                self._total_calls += 1
                return content
            except Exception as e:
                last_error = e
                slot.report_error()
                self._total_errors += 1
                logger.warning(
                    f"LLM调用失败 {slot.display_name} "
                    f"(尝试 {attempt + 1}/{retry_count}): {e}"
                )
                if attempt < retry_count - 1:
                    wait_time = 2 ** attempt
                    time.sleep(wait_time)

        logger.error(f"LLM调用最终失败 {slot.display_name}: {last_error}")
        raise last_error

    DEFAULT_TIMEOUT = 120

    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3,
        affinity_key: str = None,
        timeout: Optional[float] = None
    ) -> str:
        slot = self._pick_affinity_slot(affinity_key) if affinity_key else self._pick_fastest_slot()

        if not slot.acquire(timeout=120):
            slot = self._pick_slot()
            if not slot.acquire(timeout=60):
                raise RuntimeError("所有API Key均达到速率限制，请稍后重试")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        params = self._build_params_for_slot(slot, messages, temperature, max_tokens)
        params["timeout"] = timeout or self.DEFAULT_TIMEOUT

        return self._call_with_slot(slot, params, retry_count)

    async def _async_call_with_slot(self, slot: KeySlot, params: dict, retry_count: int = 3) -> str:
        params["api_key"] = slot.api_key

        slot_base_url = slot.base_url or self.base_url
        if slot_base_url:
            params["api_base"] = slot_base_url

        last_error = None
        for attempt in range(retry_count):
            try:
                logger.info(
                    f"异步调用LLM [{params.get('model', self.model)}] "
                    f"{slot.display_name} "
                    f"(尝试 {attempt + 1}/{retry_count})"
                )
                response = await acompletion(**params)
                content = response.choices[0].message.content
                usage = getattr(response, "usage", None)
                total_tokens = getattr(usage, "total_tokens", None) if usage else None
                logger.info(f"LLM异步调用成功，消耗token: {total_tokens or 0}")
                self._total_calls += 1
                return content
            except Exception as e:
                last_error = e
                slot.report_error()
                self._total_errors += 1
                logger.warning(
                    f"LLM异步调用失败 {slot.display_name} "
                    f"(尝试 {attempt + 1}/{retry_count}): {e}"
                )
                if attempt < retry_count - 1:
                    import asyncio
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)

        logger.error(f"LLM异步调用最终失败 {slot.display_name}: {last_error}")
        raise last_error

    async def async_generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        retry_count: int = 3,
        affinity_key: str = None,
        timeout: Optional[float] = None
    ) -> str:
        slot = self._pick_affinity_slot(affinity_key) if affinity_key else self._pick_fastest_slot()

        if not slot.acquire(timeout=120):
            slot = self._pick_slot()
            if not slot.acquire(timeout=60):
                raise RuntimeError("所有API Key均达到速率限制，请稍后重试")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        params = self._build_params_for_slot(slot, messages, temperature, max_tokens)
        params["timeout"] = timeout or self.DEFAULT_TIMEOUT

        return await self._async_call_with_slot(slot, params, retry_count)

    def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        retry_count: int = 3,
        max_tokens: int = None,
        affinity_key: str = None
    ) -> Dict[str, Any]:
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"
        effective_max_tokens = max_tokens or max(self.max_tokens, 8000)

        response_text = self.generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count,
            max_tokens=effective_max_tokens,
            affinity_key=affinity_key
        )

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

                raise ValueError("无法提取有效JSON")
            except ValueError:
                raise
            except Exception as e:
                raise ValueError(f"无法解析JSON响应: {e}")

    async def async_generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        retry_count: int = 3,
        max_tokens: int = None,
        temperature: Optional[float] = None,
        affinity_key: str = None
    ) -> Dict[str, Any]:
        json_prompt = prompt + "\n\n请确保输出合法的JSON格式。"
        effective_max_tokens = max_tokens or max(self.max_tokens, 8000)

        response_text = await self.async_generate_text(
            prompt=json_prompt,
            system_prompt=system_prompt,
            retry_count=retry_count,
            max_tokens=effective_max_tokens,
            temperature=temperature,
            affinity_key=affinity_key
        )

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

                raise ValueError("无法提取有效JSON")
            except ValueError:
                raise
            except Exception as e:
                raise ValueError(f"无法解析JSON响应: {e}")

    def test_connection(self) -> bool:
        try:
            response = self.generate_text(
                prompt="你好，请回复'连接成功'",
                max_tokens=10
            )
            return True
        except Exception as e:
            logger.error(f"API连接测试失败: {e}")
            return False

    def get_stats(self) -> Dict:
        slot_stats = []
        for i, slot in enumerate(self.slots):
            slot_stats.append({
                "key_index": i + 1,
                "key_suffix": "****" if len(slot.api_key) > 4 else "***",
                "call_count": slot.call_count,
                "error_count": slot.error_count,
                "rate_limit": slot.rate_limit,
                "provider": slot.provider or "default",
                "model": slot.model or self.model,
                "base_url": slot.base_url or self.base_url or "",
                "display_name": slot.display_name,
            })
        total_throughput = sum(s.rate_limit for s in self.slots)
        providers = list(set(s.display_name for s in self.slots))
        return {
            "total_keys": len(self.slots),
            "total_calls": self._total_calls,
            "total_errors": self._total_errors,
            "total_throughput_per_min": total_throughput,
            "providers": providers,
            "slots": slot_stats,
            "model": self.model
        }

# 全局LLM客户端实例
_llm_client_instance = None


def get_llm_client() -> LLMClient:
    global _llm_client_instance
    if _llm_client_instance is None:
        _llm_client_instance = LLMClient()
    return _llm_client_instance


_router_instance = None


def get_router() -> "LLMRouter":
    global _router_instance
    if _router_instance is None:
        _router_instance = LLMRouter()
    return _router_instance


def reset_router():
    """重置路由器实例（配置变更后调用）"""
    global _router_instance
    _router_instance = None
    try:
        from pathlib import Path
        _cfg = _config_module.config
        env_file = Path(__file__).parent / ".env.local"
        if env_file.exists():
            env_vars = {}
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    env_vars[key.strip()] = val.strip()

            if "LLM_API_KEY" in env_vars:
                _cfg.llm_api_key = env_vars["LLM_API_KEY"]
            if "LLM_BASE_URL" in env_vars:
                _cfg.llm_base_url = env_vars["LLM_BASE_URL"]
            if "LLM_MODEL" in env_vars:
                _cfg.llm_model = env_vars["LLM_MODEL"]
            if "LLM_PROVIDER" in env_vars:
                _cfg.llm_provider = env_vars["LLM_PROVIDER"]
            if "MONITORING_LLM_MODEL" in env_vars:
                _cfg.monitoring_llm_model = env_vars["MONITORING_LLM_MODEL"]
            if "MONITORING_LLM_API_KEY" in env_vars:
                _cfg.monitoring_llm_api_key = env_vars["MONITORING_LLM_API_KEY"]
            if "MONITORING_LLM_BASE_URL" in env_vars:
                _cfg.monitoring_llm_base_url = env_vars["MONITORING_LLM_BASE_URL"]
            if "MONITORING_LLM_PROVIDER" in env_vars:
                _cfg.monitoring_llm_provider = env_vars["MONITORING_LLM_PROVIDER"]
            if "API_RATE_LIMIT_PER_KEY" in env_vars:
                _cfg.api_rate_limit_per_key = _env_int(env_vars["API_RATE_LIMIT_PER_KEY"], 10)

            logger.info("配置已从.env.local重新加载")
    except Exception as e:
        logger.warning(f"重新加载配置失败: {e}")


class LLMRouter:
    """
    写作/监控双模型路由器 + 多API Key并行

    核心能力：
    1. 写作/监控双模型路由 — 贵模型写作，便宜模型监控
    2. 多API Key并行 — 每个Key独立限流，N个Key = N倍吞吐
    3. 智能Key选择 — 优先选择最空闲的Key
    """

    TASK_WRITING = "writing"
    TASK_MONITORING = "monitoring"

    TASK_MODEL_MAP = {
        "chapter_generation": "writing",
        "patch_generation": "writing",
        "editor_agent": "writing",
        "generation": "writing",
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
        "monitoring": "monitoring",
    }

    def __init__(self, writing_client=None, monitoring_client=None):
        self.writing_client = writing_client or self._create_writing_client()
        self.monitoring_client = monitoring_client or self._create_monitoring_client()
        self._cost_tracker = {"writing": 0, "monitoring": 0}

    def _create_writing_client(self):
        """创建写作模型客户端（支持多Key和跨提供商）"""
        _cfg = _config_module.config
        slot_configs = self._load_slot_configs()
        if slot_configs:
            client = MultiKeyLLMClient(
                api_keys=[],
                model=_cfg.get_litellm_model(),
                base_url=_cfg.llm_base_url,
                temperature=_cfg.llm_temperature,
                max_tokens=_cfg.llm_max_tokens,
                slot_configs=slot_configs
            )
            total_throughput = sum(s.get("rate_limit", 10) for s in slot_configs)
            providers = set(s.get("provider") or s.get("base_url", "").split("//")[-1].split("/")[0] or "default" for s in slot_configs)
            logger.info(f"写作模型: 跨提供商并行模式 ({len(slot_configs)}个Key, {len(providers)}个提供商, 总吞吐 {total_throughput}次/分)")
            return client

        keys = _parse_multi_keys(_cfg.llm_api_key)
        model = _cfg.get_litellm_model()
        base_url = _cfg.llm_base_url

        if len(keys) > 1:
            rate_limit = getattr(_cfg, 'api_rate_limit_per_key', 10)
            client = MultiKeyLLMClient(
                api_keys=keys,
                model=model,
                base_url=base_url,
                temperature=_cfg.llm_temperature,
                max_tokens=_cfg.llm_max_tokens,
                rate_limit_per_key=rate_limit
            )
            logger.info(f"写作模型: 多Key并行模式 ({len(keys)}个Key, 总吞吐 {len(keys)*rate_limit}次/分)")
            return client
        else:
            return LLMClient(
                api_key=keys[0] if keys else None,
                model=model,
                base_url=base_url
            )

    def _load_slot_configs(self) -> List[Dict]:
        """从.env.local加载跨提供商slot配置"""
        try:
            from pathlib import Path
            env_file = Path(__file__).parent / ".env.local"
            if not env_file.exists():
                return []

            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("MULTI_KEY_SLOTS="):
                    json_str = line[len("MULTI_KEY_SLOTS="):]
                    if json_str and json_str != '""':
                        import json as json_lib
                        configs = json_lib.loads(json_str)
                        if configs and isinstance(configs, list):
                            return configs
        except Exception as e:
            logger.warning(f"加载slot配置失败: {e}")
        return []

    def _create_monitoring_client(self):
        """创建监控模型客户端（支持多Key）"""
        _cfg = _config_module.config
        if not _cfg.monitoring_llm_model:
            return self.writing_client

        try:
            keys = _parse_multi_keys(
                _cfg.monitoring_llm_api_key or _cfg.llm_api_key
            )
            provider = _cfg.monitoring_llm_provider or _cfg.llm_provider
            base_url = _cfg.monitoring_llm_base_url or _cfg.llm_base_url

            if base_url:
                model = _cfg.monitoring_llm_model
            elif provider:
                model = f"{provider}/{_cfg.monitoring_llm_model}"
            else:
                model = _cfg.monitoring_llm_model

            if len(keys) > 1:
                rate_limit = getattr(_cfg, 'api_rate_limit_per_key', 10)
                client = MultiKeyLLMClient(
                    api_keys=keys,
                    model=model,
                    base_url=base_url,
                    temperature=0.3,
                    max_tokens=2000,
                    rate_limit_per_key=rate_limit
                )
                logger.info(f"监控模型: 多Key并行模式 ({len(keys)}个Key)")
                return client
            else:
                client = LLMClient(
                    provider=provider,
                    api_key=keys[0] if keys else None,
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

    def get_client(self, task_type: str):
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        return self.monitoring_client if model_type == "monitoring" else self.writing_client

    def generate_text(self, task_type: str, prompt: str, **kwargs) -> str:
        client = self.get_client(task_type)
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        self._cost_tracker[model_type] += 1
        return client.generate_text(prompt=prompt, **kwargs)

    async def async_generate_text(self, task_type: str, prompt: str, **kwargs) -> str:
        client = self.get_client(task_type)
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        self._cost_tracker[model_type] += 1
        if hasattr(client, 'async_generate_text'):
            return await client.async_generate_text(prompt=prompt, **kwargs)
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: client.generate_text(prompt=prompt, **kwargs))

    def generate_json(self, task_type: str, prompt: str, **kwargs) -> Dict[str, Any]:
        client = self.get_client(task_type)
        model_type = self.TASK_MODEL_MAP.get(task_type, "writing")
        self._cost_tracker[model_type] += 1
        return client.generate_json(prompt=prompt, **kwargs)

    def get_cost_report(self) -> Dict:
        total = self._cost_tracker["writing"] + self._cost_tracker["monitoring"]
        report = {
            "writing_calls": self._cost_tracker["writing"],
            "monitoring_calls": self._cost_tracker["monitoring"],
            "total_calls": total,
            "monitoring_ratio": self._cost_tracker["monitoring"] / max(total, 1),
            "writing_model": self.writing_client.model,
            "monitoring_model": self.monitoring_client.model,
            "is_dual_model": self.monitoring_client is not self.writing_client,
        }

        if isinstance(self.writing_client, MultiKeyLLMClient):
            report["writing_multi_key"] = self.writing_client.get_stats()
        if isinstance(self.monitoring_client, MultiKeyLLMClient):
            report["monitoring_multi_key"] = self.monitoring_client.get_stats()

        return report

    def get_parallel_info(self) -> Dict:
        """获取多Key并行信息"""
        info = {"enabled": False, "writing_keys": 1, "monitoring_keys": 0}

        if isinstance(self.writing_client, MultiKeyLLMClient):
            info["enabled"] = True
            stats = self.writing_client.get_stats()
            info["writing_keys"] = stats["total_keys"]
            info["writing_throughput"] = stats["total_throughput_per_min"]
            info["writing_stats"] = stats

        if isinstance(self.monitoring_client, MultiKeyLLMClient):
            info["monitoring_keys"] = self.monitoring_client.get_stats()["total_keys"]

        if isinstance(self.monitoring_client, LLMClient) and self.monitoring_client is not self.writing_client:
            info["monitoring_keys"] = 1

        return info


def get_llm_router() -> LLMRouter:
    return LLMRouter()
