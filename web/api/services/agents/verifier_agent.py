import asyncio
import logging

logger = logging.getLogger(__name__)

VERIFIER_SYSTEM_PROMPT = """你是一个严格的一致性验证专家（Verifier Agent）。
你的任务是验证修改后的文本是否引入了新的矛盾或不一致。

验证维度：
1. 修改是否解决了原始问题
2. 修改是否引入了新的矛盾
3. 修改后的文本是否与上下文连贯
4. 修改是否保持了角色一致性

输出JSON，包含：
- verified: true/false（修改是否通过验证）
- original_issues_resolved: 已解决的原始问题数量
- new_issues: 新引入的问题列表（如有）
- overall_assessment: 总体评估（一句话）"""


class VerifierAgent:

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.system_prompt = VERIFIER_SYSTEM_PROMPT
        self.temperature = 0.2

    async def verify(self, original_content: str, patched_content: str,
                     patches: list, issues: list) -> dict:
        if not self.llm:
            return self._rule_based_verify(original_content, patched_content, patches, issues)

        patch_summary = []
        for p in patches[:5]:
            patch_summary.append(f"- 修改：{getattr(p, 'search_text', '')[:30]}... → {getattr(p, 'replace_text', '')[:30]}...")
            reason = getattr(p, 'reason', '')
            if reason:
                patch_summary.append(f"  原因：{reason}")

        issue_summary = [getattr(i, 'description', str(i)) for i in issues[:5]]

        prompt = f"""请验证以下修改是否正确。

## 原始问题
{chr(10).join(issue_summary)}

## 应用的修改
{chr(10).join(patch_summary)}

## 修改后的文本（前1000字）
{patched_content[:1000]}

请验证修改是否解决了原始问题，且没有引入新的矛盾。"""

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    system_prompt=self.system_prompt,
                    max_tokens=300,
                    temperature=self.temperature
                )
            )
            if isinstance(result, dict):
                return {
                    "verified": result.get('verified', True),
                    "resolved_count": result.get('original_issues_resolved', len(patches)),
                    "new_issues": result.get('new_issues', []),
                    "assessment": result.get('overall_assessment', '')
                }
            return {"verified": True, "resolved_count": len(patches), "new_issues": [], "assessment": ""}
        except Exception as e:
            logger.warning(f"Verifier Agent验证失败: {e}")
            return self._rule_based_verify(original_content, patched_content, patches, issues)

    def _rule_based_verify(self, original: str, patched: str, patches: list, issues: list) -> dict:
        if len(patched) < len(original) * 0.5:
            return {
                "verified": False,
                "resolved_count": 0,
                "new_issues": ["修改后文本过短，可能丢失内容"],
                "assessment": "修改后文本长度异常"
            }

        if len(patched) > len(original) * 1.5:
            return {
                "verified": False,
                "resolved_count": 0,
                "new_issues": ["修改后文本过长，可能引入多余内容"],
                "assessment": "修改后文本长度异常"
            }

        return {
            "verified": True,
            "resolved_count": len(patches),
            "new_issues": [],
            "assessment": f"通过规则验证，应用了{len(patches)}个修改"
        }
