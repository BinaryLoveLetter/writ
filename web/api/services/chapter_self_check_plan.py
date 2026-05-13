"""Metadata-only chapter self-check remediation plan.

本文件为兼容门面，所有实现已迁移至 check/ 子包。
"""

from llm_client import LLMClient  # noqa: F401

from web.api.services.check import *  # noqa: F401,F403
