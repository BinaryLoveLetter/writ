"""
Anti-Slop免疫系统 - 借鉴autonovel的双免疫机制

词级检测：AI痕迹词密度、Show-don't-Tell违规、对话标签重复
结构级检测：句子均匀度（已在_rule_based_audit中实现）

设计原则：
- 机械检查（正则）快速拦截，无需LLM调用
- 分类统计，给出具体修改建议
- 与_rule_based_audit互补，不重复检测
"""

import re
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

SLOP_WORDS_ZH = {
    "filler": {
        "words": ["不禁", "竟然", "居然", "赫然", "陡然", "蓦然", "骤然", "猛然", "霍然", "顿然"],
        "label": "填充词",
        "threshold": 3.0,
        "advice": "用更具体的动作或状态描写替代"
    },
    "emotion_tell": {
        "words": ["感到一阵", "心中一紧", "心中一动", "不由得", "忍不住", "情不自禁",
                  "心头一震", "心头一颤", "心中暗道", "心中大骇", "心中一凛"],
        "label": "情感直述",
        "threshold": 2.0,
        "advice": "通过角色的外在行为展示内心感受，而非直接陈述"
    },
    "action_cliche": {
        "words": ["嘴角微微上扬", "嘴角勾起", "眼中闪过一丝", "深吸一口气",
                  "缓缓开口", "轻声说道", "微微颔首", "眉头微蹙", "目光如炬",
                  "身形一闪", "凌空而立", "负手而立"],
        "label": "动作陈词",
        "threshold": 2.0,
        "advice": "用更独特、更符合角色性格的动作描写替代"
    },
    "transition_lazy": {
        "words": ["与此同时", "话分两头", "且说", "再说", "却说", "按下不表",
                  "花开两朵", "各表一枝"],
        "label": "懒惰过渡",
        "threshold": 1.5,
        "advice": "用场景内的自然过渡替代，如角色的移动、视角的切换"
    },
    "description_vague": {
        "words": ["某种", "一种难以言喻的", "说不出的", "莫名的", "无以名状的",
                  "无法形容的", "不可名状的"],
        "label": "模糊描写",
        "threshold": 1.5,
        "advice": "用具体的感官描写替代模糊形容"
    }
}

SLOP_PATTERNS = [
    {
        "regex": r"[他她它](?:感到|觉得|心想|暗想)(.{2,8})",
        "name": "show_dont_tell_feeling",
        "label": "Show-don't-Tell：情感直述",
        "threshold": 3,
        "advice": "通过角色的表情、动作、语言展示情感，而非直接告诉读者"
    },
    {
        "regex": r"[他她它]很(.{1,4})[的地得]",
        "name": "show_dont_tell_adjective",
        "label": "Show-don't-Tell：形容词堆砌",
        "threshold": 3,
        "advice": "用具体行为展示角色状态，而非用形容词概括"
    },
    {
        "regex": r"(.{2,6})(?:说道|道)[，。]",
        "name": "dialogue_tag_repetition",
        "label": "对话标签重复",
        "threshold": 5,
        "advice": "用动作替代'说道'，或省略对话标签（上下文清晰时）"
    },
    {
        "regex": r"(?:突然|忽然|猛地|霎时|刹那间)",
        "name": "sudden_event_abuse",
        "label": "突发事件滥用",
        "threshold": 3,
        "advice": "减少突然事件的使用频率，用铺垫和伏笔制造紧张感"
    }
]

GENRE_SLOP_OVERRIDES = {
    "玄幻": {
        "extra_banned": ["量子", "纳米", "芯片", "程序", "代码", "数据库", "网络", "系统提示"],
        "extra_cliche": ["天赋异禀", "骨骼惊奇", "万中无一", "前无古人"]
    },
    "仙侠": {
        "extra_banned": ["量子", "纳米", "芯片", "程序", "代码", "数据库", "网络", "系统提示"],
        "extra_cliche": ["仙风道骨", "飘然若仙", "超凡脱俗", "出尘绝艳"]
    },
    "都市": {
        "extra_banned": ["灵气", "丹田", "修为", "境界", "功法", "法宝", "元婴", "渡劫"],
        "extra_cliche": ["霸道总裁", "灰姑娘", "命中注定", "一见钟情"]
    },
    "悬疑": {
        "extra_banned": ["丹田", "修为", "境界", "功法", "法宝"],
        "extra_cliche": ["真相大白", "出乎意料", "不可思议", "细思极恐"]
    },
    "科幻": {
        "extra_banned": ["丹田", "修为", "灵气", "渡劫", "飞升"],
        "extra_cliche": ["拯救世界", "人类命运", "文明冲突", "宇宙终极"]
    }
}


class AntiSlopChecker:
    """Anti-Slop免疫系统检查器"""

    def __init__(self, genre: str = "", custom_banned_words: List[str] = None):
        self.genre = genre
        self.custom_banned = custom_banned_words or []
        self.slop_words = dict(SLOP_WORDS_ZH)
        self.slop_patterns = list(SLOP_PATTERNS)

        genre_overrides = GENRE_SLOP_OVERRIDES.get(genre, {})
        if genre_overrides:
            extra_banned = genre_overrides.get("extra_banned", [])
            if extra_banned:
                self.slop_words["genre_banned"] = {
                    "words": extra_banned,
                    "label": f"{genre}题材禁忌词",
                    "threshold": 0.5,
                    "advice": f"该词汇不属于{genre}题材，请替换"
                }
            extra_cliche = genre_overrides.get("extra_cliche", [])
            if extra_cliche:
                self.slop_words["genre_cliche"] = {
                    "words": extra_cliche,
                    "label": f"{genre}题材陈词",
                    "threshold": 1.0,
                    "advice": f"该表达在{genre}题材中过于常见，请用更独特的方式表达"
                }

    def check(self, content: str) -> List[Dict]:
        issues = []

        for category, config in self.slop_words.items():
            words = config["words"]
            threshold = config["threshold"]
            label = config["label"]
            advice = config["advice"]

            found = [w for w in words if w in content]
            if not found:
                continue

            count = sum(content.count(w) for w in found)
            density = count / max(len(content) / 100, 1)

            if density > threshold:
                issues.append({
                    "type": f"slop_{category}",
                    "severity": "warning",
                    "description": f"AI痕迹密度过高（{label}）：{density:.1f}次/百字",
                    "evidence": f"发现：{'、'.join(found[:5])}（共{count}次）",
                    "suggestion": advice
                })

        for pattern_config in self.slop_patterns:
            regex = pattern_config["regex"]
            name = pattern_config["name"]
            label = pattern_config["label"]
            threshold = pattern_config["threshold"]
            advice = pattern_config["advice"]

            try:
                matches = re.findall(regex, content)
                if len(matches) > threshold:
                    sample = str(matches[0]) if matches else ""
                    issues.append({
                        "type": f"slop_{name}",
                        "severity": "info",
                        "description": f"{label}：出现{len(matches)}次（阈值{threshold}）",
                        "evidence": f"示例：{sample[:30]}" if sample else "",
                        "suggestion": advice
                    })
            except re.error:
                pass

        for word in self.custom_banned:
            if word and word in content:
                issues.append({
                    "type": "banned_word",
                    "severity": "warning",
                    "description": f"禁用词出现：{word}",
                    "evidence": word,
                    "suggestion": f"请替换'{word}'"
                })

        return issues

    def get_slop_score(self, content: str) -> float:
        issues = self.check(content)
        if not issues:
            return 0.0

        penalty = 0.0
        for issue in issues:
            if issue["severity"] == "warning":
                penalty += 3.0
            elif issue["severity"] == "info":
                penalty += 1.0

        return min(penalty, 30.0)
