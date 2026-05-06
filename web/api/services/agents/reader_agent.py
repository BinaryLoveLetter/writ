"""
读者模拟Agent - 借鉴"长篇故事生成"论文的写读者交互机制

4种读者画像模拟反馈，量化"不同读者会怎么评价这一章"：
- 追更党：追求快节奏、强爽感
- 考据党：关注设定一致性、伏笔回收
- 角色粉：关注角色塑造深度、情感弧线
- 休闲读者：追求沉浸感和代入感
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

READER_PROFILES = {
    "binge_reader": {
        "name": "追更党",
        "description": "追求快节奏、强爽感，对注水零容忍，喜欢密集的钩子和爽点",
        "focus": ["钩子密度", "爽点频率", "节奏紧凑度", "注水程度"],
        "tolerance": {"slow_pacing": "低", "info_dump": "极低", "filler": "极低", "cliffhanger": "高"},
        "catchphrase": "这章太水了，跳过",
        "temperature": 0.6
    },
    "lore_hound": {
        "name": "考据党",
        "description": "关注设定一致性、伏笔回收、世界观细节，喜欢挖掘隐藏线索",
        "focus": ["设定一致性", "伏笔回收", "时间线逻辑", "世界观细节"],
        "tolerance": {"contradiction": "极低", "plot_hole": "极低", "retcon": "低", "slow_pacing": "中"},
        "catchphrase": "这里和第3章矛盾了",
        "temperature": 0.4
    },
    "character_fan": {
        "name": "角色粉",
        "description": "关注角色塑造深度、情感弧线、CP互动，对OOC零容忍",
        "focus": ["角色一致性", "情感弧线", "对话质量", "角色互动"],
        "tolerance": {"ooc": "极低", "flat_character": "低", "rushed_arc": "低", "slow_pacing": "中"},
        "catchphrase": "我家XX不可能说出这种话",
        "temperature": 0.7
    },
    "casual_reader": {
        "name": "休闲读者",
        "description": "追求沉浸感和代入感，对文笔要求高，喜欢被故事带着走",
        "focus": ["文笔质量", "沉浸感", "情感共鸣", "画面感"],
        "tolerance": {"ai_tone": "低", "cliche": "中", "slow_pacing": "中", "info_dump": "中"},
        "catchphrase": "写得挺好看的，但总觉得哪里不对",
        "temperature": 0.8
    }
}


class ReaderAgent:

    def __init__(self, llm_client=None, profile: str = "binge_reader"):
        self.llm = llm_client
        self.profile_key = profile
        self.profile = READER_PROFILES.get(profile, READER_PROFILES["casual_reader"])

    async def simulate_reading(self, content: str, context: Dict) -> Dict:
        if not self.llm:
            return self._rule_based_simulate(content, context)

        chapter_number = context.get('chapter_number', 1)
        genre = context.get('genre_profile', {}).get('name', '') or context.get('novel', {}).get('genre', '')

        focus_list = '、'.join(self.profile['focus'])
        tolerance_items = []
        for k, v in self.profile['tolerance'].items():
            tolerance_items.append(f"{k}容忍度：{v}")
        tolerance_str = '；'.join(tolerance_items)

        prompt = f"""你是一个{self.profile['name']}类型的网文读者。
{self.profile['description']}

你最关注：{focus_list}
你的容忍度：{tolerance_str}

请阅读以下章节（第{chapter_number}章，{genre}题材），以该读者视角给出评价。

请输出JSON格式：
{{
  "score": 1-10分,
  "favorite_part": "最喜欢的部分（引用原文片段）",
  "least_favorite": "最不喜欢的部分（引用原文片段）",
  "will_continue": "是/否/犹豫",
  "concerns": ["具体问题1", "具体问题2"],
  "suggestions": ["建议1", "建议2"],
  "one_liner": "一句话评价"
}}

章节内容：
{content[:3000]}

读者评价（JSON）："""

        try:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self.llm.generate_json(
                    prompt=prompt,
                    max_tokens=500,
                    temperature=self.profile.get('temperature', 0.6)
                )
            )
            return self._normalize_response(result)
        except Exception as e:
            logger.warning(f"ReaderAgent AI模拟失败({self.profile['name']}): {e}")
            return self._rule_based_simulate(content, context)

    def _rule_based_simulate(self, content: str, context: Dict) -> Dict:
        score = 6
        concerns = []
        suggestions = []

        if self.profile_key == "binge_reader":
            hook_endings = ['？', '！', '……', '——']
            hook_count = sum(1 for h in hook_endings if h in content[-500:])
            if hook_count >= 2:
                score += 1
            else:
                concerns.append("章尾钩子不足")
                suggestions.append("增加章尾悬念")
            if len(content) > 5000:
                concerns.append("章节过长可能注水")
                score -= 1

        elif self.profile_key == "lore_hound":
            truth_files = context.get('truth_files', {})
            hooks = truth_files.get('pending_hooks', {}).get('hooks', [])
            active = [h for h in hooks if h.get('status') in ('planted', 'active')]
            if len(active) > 5:
                concerns.append(f"有{len(active)}个未回收伏笔")
                suggestions.append("推进伏笔回收")

        elif self.profile_key == "character_fan":
            dialogue_count = content.count('「') + content.count('"')
            if dialogue_count < 3:
                concerns.append("对话太少，角色互动不足")
                score -= 1

        elif self.profile_key == "casual_reader":
            ai_words = ['不禁', '竟然', '赫然', '陡然']
            ai_count = sum(1 for w in ai_words if w in content)
            if ai_count > 3:
                concerns.append("部分描写有AI感")
                score -= 1

        return {
            "profile": self.profile_key,
            "profile_name": self.profile['name'],
            "score": max(1, min(10, score)),
            "favorite_part": "",
            "least_favorite": "",
            "will_continue": "是" if score >= 6 else "犹豫",
            "concerns": concerns,
            "suggestions": suggestions,
            "one_liner": self.profile['catchphrase'] if score < 5 else ""
        }

    def _normalize_response(self, result: Dict) -> Dict:
        if not isinstance(result, dict):
            result = {}

        return {
            "profile": self.profile_key,
            "profile_name": self.profile['name'],
            "score": max(1, min(10, int(result.get('score', 5)))),
            "favorite_part": str(result.get('favorite_part', ''))[:200],
            "least_favorite": str(result.get('least_favorite', ''))[:200],
            "will_continue": str(result.get('will_continue', '犹豫')),
            "concerns": result.get('concerns', [])[:5],
            "suggestions": result.get('suggestions', [])[:5],
            "one_liner": str(result.get('one_liner', ''))[:100]
        }


async def multi_profile_review(content: str, context: Dict, llm_client=None) -> Dict:
    reviews = {}
    for profile_key in READER_PROFILES:
        agent = ReaderAgent(llm_client=llm_client, profile=profile_key)
        reviews[profile_key] = await agent.simulate_reading(content, context)

    scores = [r.get('score', 0) for r in reviews.values()]
    continue_yes = sum(1 for r in reviews.values() if r.get('will_continue') == '是')
    all_concerns = []
    for r in reviews.values():
        all_concerns.extend(r.get('concerns', []))

    concern_counts = {}
    for c in all_concerns:
        concern_counts[c] = concern_counts.get(c, 0) + 1
    top_concerns = sorted(concern_counts.items(), key=lambda x: -x[1])[:5]

    return {
        "average_score": round(sum(scores) / max(len(scores), 1), 1),
        "continue_rate": round(continue_yes / max(len(reviews), 1), 2),
        "top_concerns": [c[0] for c in top_concerns],
        "profiles": reviews
    }
