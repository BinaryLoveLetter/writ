import asyncio
import logging

logger = logging.getLogger(__name__)

EDITOR_SYSTEM_PROMPT = """你是一个专业的小说编辑（Editor Agent）。
你的任务是根据Critic Agent发现的问题，生成精确的局部修改。

核心原则：
1. 只修改有问题的部分，不要改动无关内容
2. 修改后的文本必须与上下文自然衔接
3. 保持原文的写作风格和语气
4. 每个修改必须精确到原文中的具体片段

输出格式为JSON数组，每个元素包含：
- search_text: 原文中需要查找的片段（必须精确，20-60字）
- replace_text: 替换后的新文本
- reason: 修改原因

注意：search_text必须是原文中的精确片段，确保能唯一匹配。"""


class EditorAgent:

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = EDITOR_SYSTEM_PROMPT
        self.temperature = 0.5

    async def generate_patches(self, content: str, issues: list) -> list:
        from web.api.services.novel_generator import TextPatch

        if not issues:
            return []

        critical = [i for i in issues if getattr(i, 'severity', '') == 'critical']
        target_issues = critical if critical else issues[:5]

        issue_descriptions = []
        for idx, issue in enumerate(target_issues):
            desc = getattr(issue, 'description', str(issue))
            evidence = getattr(issue, 'evidence', '')
            suggestion = getattr(issue, 'suggestion', '')
            issue_descriptions.append(f"{idx + 1}. [{getattr(issue, 'severity', 'info')}] {desc}\n   原文证据：{evidence}\n   建议：{suggestion}")

        if not self.llm:
            return self._fallback_patches(content, target_issues)

        prompt = f"""基于以下问题列表，生成SEARCH/REPLACE格式的修改。

## 原文

{content[:2000]}

## 问题列表

{chr(10).join(issue_descriptions)}

请输出JSON数组，每个元素包含 search_text、replace_text、reason。"""

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=800,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict):
                result = result.get('patches', result.get('edits', []))
            if not isinstance(result, list):
                return []

            patches = []
            for item in result[:5]:
                if isinstance(item, dict) and item.get('search_text'):
                    patches.append(TextPatch(
                        search_text=item['search_text'],
                        replace_text=item.get('replace_text', item['search_text']),
                        reason=item.get('reason', '')
                    ))
            return patches
        except Exception as e:
            logger.warning(f"Editor Agent Patch生成失败: {e}")
            return self._fallback_patches(content, target_issues)

    def _fallback_patches(self, content: str, issues: list) -> list:
        from web.api.services.novel_generator import TextPatch
        patches = []
        for issue in issues[:3]:
            evidence = getattr(issue, 'evidence', '')
            suggestion = getattr(issue, 'suggestion', '')
            if evidence and len(evidence) > 5:
                clean_evidence = evidence.replace('...', '').strip()[:80]
                if clean_evidence in content:
                    patches.append(TextPatch(
                        search_text=clean_evidence,
                        replace_text=suggestion if suggestion else clean_evidence,
                        reason=getattr(issue, 'description', '')
                    ))
        return patches
