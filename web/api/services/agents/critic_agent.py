import asyncio
import logging

logger = logging.getLogger(__name__)

CRITIC_SYSTEM_PROMPT = """你是一个严格的小说质量评审专家（Critic Agent）。
你的任务是评估章节初稿，发现所有一致性问题、逻辑漏洞和质量缺陷。

评估维度：
1. 角色化矛盾：记忆矛盾、知识冲突、实力波动、性格偏移
2. 事实细节矛盾：资源矛盾、设定冲突
3. 情节线矛盾：伏笔遗忘、副线断裂
4. 时间线矛盾：事件顺序、位置矛盾
5. 世界规则矛盾：规则违反、体系矛盾

对每个发现的问题，你必须：
- 精确定位问题所在的原文片段
- 说明问题类型和严重程度
- 给出具体的修复建议

输出格式为JSON数组，每个元素包含：
- category: 问题大类
- subcategory: 问题子类
- severity: critical/warning/info
- description: 问题描述
- evidence: 原文证据片段
- suggestion: 修复建议"""


class CriticAgent:

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = CRITIC_SYSTEM_PROMPT
        self.temperature = 0.3

    async def evaluate(self, content: str, context: dict) -> list:
        from web.api.services.novel_generator import QualityIssue

        truth_files = context.get('truth_files', {})
        chapter_number = context.get('chapter_number', 1)
        genre_profile = context.get('genre_profile', {})

        truth_summary = self._summarize_truth_files(truth_files)
        genre_name = genre_profile.get('name', '通用')
        style_guide = genre_profile.get('style_guide', '')

        prompt = f"""请评估以下章节的质量，发现所有一致性问题。

## 章节内容（第{chapter_number}章）

{content[:2000]}

## 相关设定

{truth_summary}

## 题材要求

题材：{genre_name}
文风：{style_guide}

请输出JSON数组，列出所有发现的问题。"""

        if not self.llm:
            return self._rule_based_evaluate(content, truth_files, chapter_number)

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=1000,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict):
                result = result.get('issues', result.get('problems', []))
            if not isinstance(result, list):
                return []

            issues = []
            for item in result[:10]:
                if not isinstance(item, dict):
                    continue
                issues.append(QualityIssue(
                    category=item.get('category', 'characterization'),
                    subcategory=item.get('subcategory', 'unknown'),
                    severity=item.get('severity', 'info'),
                    description=item.get('description', ''),
                    evidence=item.get('evidence', ''),
                    suggestion=item.get('suggestion', '')
                ))
            return issues
        except Exception as e:
            logger.warning(f"Critic Agent AI评估失败: {e}")
            return self._rule_based_evaluate(content, truth_files, chapter_number)

    def _rule_based_evaluate(self, content: str, truth_files: dict, chapter_number: int) -> list:
        from web.api.services.novel_generator import QualityIssue
        issues = []

        character_matrix = truth_files.get('character_matrix', {})
        for ch in character_matrix.get('characters', []):
            name = ch.get('name', '')
            knowledge = ch.get('knowledge_boundary', [])
            if name and knowledge and name in content:
                for k in knowledge:
                    if k and k in content:
                        issues.append(QualityIssue(
                            category="characterization",
                            subcategory="knowledge_conflict",
                            severity="warning",
                            description=f"{name}可能不应知道「{k}」",
                            evidence=k,
                            suggestion=f"检查{name}是否通过合理途径获知此信息"
                        ))

        resource_ledger = truth_files.get('resource_ledger', {})
        for it in resource_ledger.get('items', []):
            if it.get('status') == '已消耗':
                item_name = it.get('name', '')
                if item_name and len(item_name) >= 3:
                    use_patterns = [f'拿出{item_name[:3]}', f'取出{item_name[:3]}', f'使用{item_name[:3]}']
                    if any(p in content for p in use_patterns):
                        issues.append(QualityIssue(
                            category="factual",
                            subcategory="resource_contradiction",
                            severity="critical",
                            description=f"使用了已消耗物品「{item_name}」",
                            evidence=item_name,
                            suggestion=f"移除对{item_name}的使用"
                        ))

        return issues

    def _summarize_truth_files(self, truth_files: dict) -> str:
        parts = []
        cm = truth_files.get('character_matrix', {})
        chars = cm.get('characters', [])
        if chars:
            char_lines = []
            for c in chars[:5]:
                name = c.get('name', '')
                loc = c.get('location', '')
                power = c.get('current_power', '')
                char_lines.append(f"- {name}: 位置={loc}, 实力={power}")
            parts.append("角色状态：\n" + '\n'.join(char_lines))

        ph = truth_files.get('pending_hooks', {})
        active = [h for h in ph.get('hooks', []) if h.get('status') in ('planted', 'active')]
        if active:
            hook_lines = [f"- [{h.get('urgency', '')}] {h.get('description', '')[:20]}" for h in active[:5]]
            parts.append("活跃伏笔：\n" + '\n'.join(hook_lines))

        ws = truth_files.get('world_state', {})
        rules = ws.get('core_rules', [])
        if rules:
            parts.append("世界规则：" + '；'.join(rules[:3]))

        return '\n\n'.join(parts) if parts else "无设定信息"
