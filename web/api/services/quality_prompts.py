"""
高质量网文生成Prompt模板体系 v2.0

架构升级（基于Prompt Assembly Architecture + Behavior Institutionalization + Verification Agent）：

1. Prompt管道架构：
   - 稳定前缀（STATIC_PREFIX）：系统约束+创作要求，跨章节不变，可被API缓存
   - 缓存边界标记（CACHE_BOUNDARY）：明确分隔，让API层和调试工具统一切分
   - 动态区（DYNAMIC_ZONE）：章节大纲/角色/前文/题材规则，每章变化

2. 行为制度化：
   - 每条规则从"模糊建议"升级为"可执行策略"
   - 格式：RULE <id> WHEN <触发条件> DO <具体行为> AVOID <反面示例>
   - 违反后果明确：自动重试 / 降级标记 / 人工审查

3. 验证代理：
   - 自检从"关键词统计"升级为"证据驱动判定"
   - 每项检查必须引用原文证据（行号+引用片段）
   - 判定格式：PASS / FAIL / PARTIAL + 证据 + 修改建议

本文件为兼容门面，所有实现已迁移至 prompts/ 子包。
"""

from web.api.services.prompts import *  # noqa: F401,F403
