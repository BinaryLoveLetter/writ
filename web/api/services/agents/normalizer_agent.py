import logging
import re

logger = logging.getLogger(__name__)


class NormalizerAgent:
    """Normalizer Agent — 调整字数/节奏/段落长度，使章节符合发布标准"""

    def __init__(self, llm_client=None):
        self.llm = llm_client
        self.temperature = 0.6

    async def normalize(self, content: str, target_length: int = 3000,
                        rhythm_type: str = "transition") -> dict:
        issues = []
        current_length = len(content)

        # 1. 字数检查
        if current_length < target_length * 0.8:
            issues.append({
                "type": "word_count_short",
                "severity": "warning",
                "current": current_length,
                "target": target_length,
                "message": f"字数不足：{current_length}/{target_length}"
            })
        elif current_length > target_length * 1.5:
            issues.append({
                "type": "word_count_long",
                "severity": "info",
                "current": current_length,
                "target": target_length,
                "message": f"字数偏多：{current_length}/{target_length}"
            })

        # 2. 段落长度均匀度检查
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        if paragraphs:
            para_lengths = [len(p) for p in paragraphs]
            avg_len = sum(para_lengths) / len(para_lengths)
            variance = sum((l - avg_len) ** 2 for l in para_lengths) / len(para_lengths)
            cv = (variance ** 0.5) / max(avg_len, 1)

            if cv < 0.25:
                issues.append({
                    "type": "paragraph_uniformity",
                    "severity": "warning",
                    "cv": round(cv, 2),
                    "message": f"段落长度过于均匀（变异系数{cv:.2f}），缺乏人类写作节奏感"
                })

            long_paras = [i for i, l in enumerate(para_lengths) if l > 400]
            if long_paras:
                issues.append({
                    "type": "paragraph_too_long",
                    "severity": "info",
                    "count": len(long_paras),
                    "indices": long_paras[:5],
                    "message": f"有{len(long_paras)}个段落超过400字，建议拆分"
                })

        # 3. 对话密度检查
        dialogue_lines = re.findall(r'[""「」『』].*?[""「」『』]', content)
        dialogue_ratio = len(dialogue_lines) / max(len(content) / 100, 1)
        if dialogue_ratio < 0.05 and rhythm_type not in ('climax',):
            issues.append({
                "type": "dialogue_sparse",
                "severity": "info",
                "ratio": round(dialogue_ratio, 2),
                "message": f"对话密度偏低（{dialogue_ratio:.2f}次/百字），建议增加对话"
            })
        elif dialogue_ratio > 0.3:
            issues.append({
                "type": "dialogue_dense",
                "severity": "info",
                "ratio": round(dialogue_ratio, 2),
                "message": f"对话密度偏高（{dialogue_ratio:.2f}次/百字），建议增加描写"
            })

        # 4. 自动修复段落均匀度
        fixed_content = self._fix_paragraph_uniformity(content, paragraphs)

        # 5. 自动拆分过长段落
        fixed_content = self._split_long_paragraphs(fixed_content)

        was_fixed = fixed_content != content

        return {
            "issues": issues,
            "original_length": current_length,
            "fixed_length": len(fixed_content),
            "was_fixed": was_fixed,
            "fixed_content": fixed_content if was_fixed else None
        }

    def _fix_paragraph_uniformity(self, content: str, paragraphs: list) -> str:
        if len(paragraphs) < 4:
            return content

        para_lengths = [len(p) for p in paragraphs]
        avg_len = sum(para_lengths) / len(para_lengths)
        variance = sum((l - avg_len) ** 2 for l in para_lengths) / len(para_lengths)
        cv = (variance ** 0.5) / max(avg_len, 1)

        if cv >= 0.25:
            return content

        result_paragraphs = list(paragraphs)
        for i, para in enumerate(result_paragraphs):
            if len(para) > avg_len * 1.3 and len(para) > 150:
                sentences = re.split(r'([。！？])', para)
                if len(sentences) > 4:
                    mid = len(sentences) // 2
                    first = ''.join(sentences[:mid + 1]).strip()
                    second = ''.join(sentences[mid + 1:]).strip()
                    if first and second:
                        result_paragraphs[i] = first + '\n\n' + second

        return '\n\n'.join(result_paragraphs)

    def _split_long_paragraphs(self, content: str) -> str:
        paragraphs = content.split('\n\n')
        result = []
        for para in paragraphs:
            para = para.strip()
            if len(para) > 500:
                sentences = re.split(r'([。！？])', para)
                chunks = []
                current_chunk = ""
                for i in range(0, len(sentences) - 1, 2):
                    sentence = sentences[i] + (sentences[i + 1] if i + 1 < len(sentences) else '')
                    if len(current_chunk) + len(sentence) > 300:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = sentence
                    else:
                        current_chunk += sentence
                if current_chunk:
                    chunks.append(current_chunk.strip())
                if chunks:
                    result.append('\n\n'.join(chunks))
                else:
                    result.append(para)
            else:
                result.append(para)
        return '\n\n'.join(result)
