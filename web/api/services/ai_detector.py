"""
AI检测与反检测模块

统一封装主流AI检测API（GPTZero/ZeroGPT/Originality），
提供反检测改写管线，让生成内容通过AI检测。

改写策略4层：
1. 句式变体 — 主被动转换、长句拆短、短句合并
2. 口语化注入 — 语气词、省略主语、断句
3. 不完美模拟 — 重复用词、轻微跑题、人类写作节奏
4. 人类习惯注入 — 段落长度不均、对话标签省略、思维跳跃
"""

import re
import json
import logging
import asyncio
import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class DetectionResult:
    is_ai: bool = False
    ai_probability: float = 0.0
    provider: str = ""
    details: Dict = field(default_factory=dict)
    raw_response: Dict = field(default_factory=dict)


class AIDetector:
    """统一AI检测接口"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.gptzero_api_key = self.config.get("gptzero_api_key", "")
        self.zerogpt_api_key = self.config.get("zerogpt_api_key", "")
        self.originality_api_key = self.config.get("originality_api_key", "")

    async def detect(self, text: str, provider: str = "auto") -> DetectionResult:
        if provider == "auto":
            provider = self._pick_provider()
        if not provider:
            return DetectionResult(is_ai=False, ai_probability=0.0, provider="none")

        try:
            if provider == "gptzero":
                return await self._detect_gptzero(text)
            elif provider == "zerogpt":
                return await self._detect_zerogpt(text)
            elif provider == "originality":
                return await self._detect_originality(text)
            elif provider == "local":
                return self._detect_local(text)
        except Exception as e:
            logger.warning(f"AI检测失败({provider}): {e}")

        return DetectionResult(is_ai=False, ai_probability=0.0, provider=provider)

    def _pick_provider(self) -> str:
        if self.gptzero_api_key:
            return "gptzero"
        if self.zerogpt_api_key:
            return "zerogpt"
        if self.originality_api_key:
            return "originality"
        return "local"

    async def _detect_gptzero(self, text: str) -> DetectionResult:
        import aiohttp
        url = "https://api.gptzero.me/v2/predict/text"
        headers = {
            "x-api-key": self.gptzero_api_key,
            "Content-Type": "application/json"
        }
        payload = {"document": text}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                data = await resp.json()
                documents = data.get("documents", [{}])
                if documents:
                    doc = documents[0]
                    ai_prob = 1.0 - doc.get("average_generated_prob", 0.0)
                    return DetectionResult(
                        is_ai=ai_prob > 0.5,
                        ai_probability=ai_prob,
                        provider="gptzero",
                        details={
                            "completely_generated_prob": doc.get("completely_generated_prob", 0),
                            "average_generated_prob": doc.get("average_generated_prob", 0),
                            "sentences": doc.get("sentences", [])
                        },
                        raw_response=data
                    )
        return DetectionResult(provider="gptzero")

    async def _detect_zerogpt(self, text: str) -> DetectionResult:
        import aiohttp
        url = "https://api.zerogpt.com/api/detect/detectText"
        headers = {"Content-Type": "application/json"}
        payload = {"input_text": text}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                data = await resp.json()
                ai_prob = data.get("data", {}).get("isAI", 0) / 100.0 if isinstance(data.get("data", {}).get("isAI"), (int, float)) else 0.0
                return DetectionResult(
                    is_ai=ai_prob > 0.5,
                    ai_probability=ai_prob,
                    provider="zerogpt",
                    details=data.get("data", {}),
                    raw_response=data
                )
        return DetectionResult(provider="zerogpt")

    async def _detect_originality(self, text: str) -> DetectionResult:
        import aiohttp
        url = "https://api.originality.ai/api/v1/scan/ai"
        headers = {
            "X-OAI-API-KEY": self.originality_api_key,
            "Content-Type": "application/json"
        }
        payload = {"content": text, "aiModel": "general"}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                data = await resp.json()
                ai_prob = data.get("score", {}).get("ai", 0.0)
                return DetectionResult(
                    is_ai=ai_prob > 0.5,
                    ai_probability=ai_prob,
                    provider="originality",
                    details=data.get("score", {}),
                    raw_response=data
                )
        return DetectionResult(provider="originality")

    def _detect_local(self, text: str) -> DetectionResult:
        """本地启发式AI检测（无需API Key时的降级方案）"""
        ai_indicators = 0
        total_checks = 0

        filler_words = ["不禁", "竟然", "居然", "赫然", "陡然", "蓦然", "骤然", "猛然"]
        emotion_tells = ["心中一紧", "心中一动", "心头一震", "不由得", "忍不住", "情不自禁"]
        action_cliches = ["嘴角微微上扬", "嘴角勾起", "深吸一口气", "缓缓开口", "微微颔首"]
        ai_patterns = [
            (r"[他她它](?:感到|觉得|心想|暗想)", "show_dont_tell"),
            (r"(?:突然|忽然|猛地|霎时|刹那间)", "sudden_event"),
            (r"与此同时|话分两头", "lazy_transition"),
        ]

        char_count = max(len(text), 1)

        filler_count = sum(text.count(w) for w in filler_words)
        filler_density = filler_count / (char_count / 100)
        total_checks += 1
        if filler_density > 1.5:
            ai_indicators += 1

        emotion_count = sum(text.count(w) for w in emotion_tells)
        emotion_density = emotion_count / (char_count / 100)
        total_checks += 1
        if emotion_density > 1.0:
            ai_indicators += 1

        cliche_count = sum(text.count(w) for w in action_cliches)
        cliche_density = cliche_count / (char_count / 100)
        total_checks += 1
        if cliche_density > 1.0:
            ai_indicators += 1

        for pattern, _ in ai_patterns:
            matches = re.findall(pattern, text)
            total_checks += 1
            if len(matches) > 3:
                ai_indicators += 1

        sentences = re.split(r'[。！？\n]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        if sentences:
            lengths = [len(s) for s in sentences]
            avg_len = sum(lengths) / len(lengths)
            variance = sum((l - avg_len) ** 2 for l in lengths) / len(lengths)
            cv = (variance ** 0.5) / max(avg_len, 1)
            total_checks += 1
            if cv < 0.3:
                ai_indicators += 1

        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if paragraphs and len(paragraphs) > 3:
            para_lengths = [len(p) for p in paragraphs]
            avg_para = sum(para_lengths) / len(para_lengths)
            para_var = sum((l - avg_para) ** 2 for l in para_lengths) / len(para_lengths)
            para_cv = (para_var ** 0.5) / max(avg_para, 1)
            total_checks += 1
            if para_cv < 0.25:
                ai_indicators += 1

        ai_prob = ai_indicators / max(total_checks, 1)
        return DetectionResult(
            is_ai=ai_prob > 0.5,
            ai_probability=ai_prob,
            provider="local",
            details={
                "filler_density": round(filler_density, 2),
                "emotion_density": round(emotion_density, 2),
                "cliche_density": round(cliche_density, 2),
                "ai_indicators": ai_indicators,
                "total_checks": total_checks
            }
        )


class AntiDetectionRewriter:
    """反检测改写管线 — 4层策略"""

    def __init__(self, llm_router=None):
        self.llm_router = llm_router

    async def rewrite(self, text: str, detection_result: DetectionResult = None,
                      target_ai_prob: float = 0.3) -> Tuple[str, bool]:
        current_text = text
        improved = False

        current_prob = detection_result.ai_probability if detection_result else 0.8

        if current_prob <= target_ai_prob:
            return current_text, False

        current_text = self._layer1_sentence_variety(current_text)
        current_text = self._layer2_colloquial_injection(current_text)
        current_text = self._layer3_imperfection_simulation(current_text)
        current_text = self._layer4_human_habits(current_text)

        if self.llm_router and current_prob > 0.6:
            try:
                current_text = await self._llm_deep_rewrite(current_text)
            except Exception as e:
                logger.warning(f"LLM深度改写失败: {e}")

        return current_text, True

    def _layer1_sentence_variety(self, text: str) -> str:
        """第1层：句式变体"""
        replacements = [
            (r"他(感到|觉得)([^，。！？]{2,8})", r"那股\2攫住了他"),
            (r"她(感到|觉得)([^，。！？]{2,8})", r"那股\2攫住了她"),
            (r"他(心想|暗想)[：:]([^，。！？]{2,15})", r"\2——他在心里盘算"),
            (r"她(心想|暗想)[：:]([^，。！？]{2,15})", r"\2——她在心里盘算"),
            (r"([^，。]{4,10})与此同时，", r"\1这当口，"),
            (r"([^。！？]{15,30})，([^。！？]{15,30})，([^。！？]{15,30})",
             lambda m: f"{m.group(1)}，\n{m.group(2)}——{m.group(3)}"),
        ]

        result = text
        for pattern, repl in replacements:
            if isinstance(repl, str):
                result = re.sub(pattern, repl, result, count=2)
            else:
                result = re.sub(pattern, repl, result, count=1)

        return result

    def _layer2_colloquial_injection(self, text: str) -> str:
        """第2层：口语化注入"""
        colloquial_replacements = {
            "不禁": ["下意识", "手比脑子快", "没多想就"],
            "竟然": ["没想到", "谁承想", "居然还真"],
            "居然": ["没想到", "还真就", "也是没料到"],
            "赫然": ["一看——", "定睛一瞧", "仔细一看"],
            "深吸一口气": ["长出了一口气", "胸口起伏了一下", "缓了缓神"],
            "缓缓开口": ["顿了顿才说", "沉默片刻道", "过了好一会儿才出声"],
            "微微颔首": ["点了下头", "嗯了一声", "应了声好"],
            "嘴角微微上扬": ["挑了挑眉", "嘴角动了动", "眼底有一瞬的暖意"],
            "心中一紧": ["手心发紧", "后背绷直了", "话到嘴边咽了回去"],
            "心中一震": ["整个人僵住了", "脑子里嗡的一声", "手上的动作顿住"],
        }

        result = text
        for original, alternatives in colloquial_replacements.items():
            if original in result:
                alt = random.choice(alternatives)
                result = result.replace(original, alt, 1)

        return result

    def _layer3_imperfection_simulation(self, text: str) -> str:
        """第3层：不完美模拟 — 模拟人类写作的'不完美'"""
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if len(paragraphs) < 3:
            return text

        result_paragraphs = []
        for i, para in enumerate(paragraphs):
            if i > 0 and i % 4 == 0 and len(para) > 100:
                sentences = re.split(r'([。！？])', para)
                if len(sentences) > 4:
                    mid = len(sentences) // 2
                    insertions = [
                        "窗外的风不知什么时候停了。",
                        "远处传来一声犬吠。",
                        "他下意识摸了摸腰间的佩刀。",
                        "空气里弥漫着一股说不出的味道。",
                    ]
                    insert = random.choice(insertions)
                    sentences.insert(mid, insert)
                    para = ''.join(sentences)

            result_paragraphs.append(para)

        return '\n\n'.join(result_paragraphs)

    def _layer4_human_habits(self, text: str) -> str:
        """第4层：人类习惯注入 — 段落长度不均、对话标签省略"""
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if len(paragraphs) < 4:
            return text

        result = []
        for i, para in enumerate(paragraphs):
            dialogue_matches = re.findall(r'[""「」『』](.+?)[""「」『』](?:[，。]\s*(?:他|她|它)(?:说道|道|问|笑道|冷声道))', para)
            if dialogue_matches and random.random() < 0.3:
                para = re.sub(
                    r'([""「」『』].+?[""「」『』])([，。]\s*(?:他|她|它)(?:说道|道|问|笑道|冷声道))',
                    r'\1',
                    para,
                    count=1
                )

            if len(para) > 200 and random.random() < 0.25:
                sentences = re.split(r'([。！？])', para)
                split_point = len(sentences) // 2
                if split_point > 0 and split_point < len(sentences) - 1:
                    first_half = ''.join(sentences[:split_point + 1]).strip()
                    second_half = ''.join(sentences[split_point + 1:]).strip()
                    if first_half and second_half:
                        result.append(first_half)
                        result.append(second_half)
                        continue

            result.append(para)

        return '\n\n'.join(result)

    async def _llm_deep_rewrite(self, text: str) -> str:
        """LLM深度改写 — 当AI痕迹过重时使用"""
        client = self.llm_router.get_client("writing")
        loop = asyncio.get_running_loop()

        prompt = f"""你是一个专业的中文小说编辑。以下文本被AI检测工具标记为"AI生成"，需要改写为更像人类作者写的风格。

改写规则：
1. 保持剧情和人物完全不变
2. 打破AI写作的规律性：段落长度要有变化（有的1-2句，有的5-8句）
3. 对话标签要多样化：有时省略，有时用动作替代"说道"
4. 避免以下AI高频词：心中一紧/一震/一动、嘴角微微上扬、深吸一口气、不禁、竟然
5. 增加感官细节：视觉之外的触觉、嗅觉、温度感
6. 偶尔让句子"不完美"：口语化、断句、思维跳跃
7. 保持原有的叙事节奏和情绪走向

原文：
{text[:3000]}

请改写以上文本："""

        rewritten = await loop.run_in_executor(
            None,
            lambda: client.generate_text(
                prompt=prompt,
                max_tokens=len(text) + 500,
                temperature=0.9
            )
        )

        if rewritten and len(rewritten.strip()) > len(text) * 0.5:
            return rewritten.strip()
        return text
