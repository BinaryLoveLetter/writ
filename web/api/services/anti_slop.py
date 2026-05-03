"""
Anti-Slop免疫系统 v2 - 上下文自适应版本

核心改进：
- 情绪感知：根据章节节奏类型和段落情绪强度动态调整检测阈值
- 参考学习：从参考库的真实作品中提取上下文写作模式
- 智能替代：不只标记问题，还给出基于上下文的替代建议

设计原则：
- 高潮场景允许更强的情感表达（"心中一震"在绝境中是自然的）
- 日常场景对AI痕迹更敏感（"心中一紧"在喝茶时是AI的）
- 从真实作品中学习"什么时候用什么表达是合理的"
"""

import re
import logging
from typing import List, Dict, Optional
from web.database import fetch_all, fetch_one

logger = logging.getLogger(__name__)

SLOP_WORDS_ZH = {
    "filler": {
        "words": ["不禁", "竟然", "居然", "赫然", "陡然", "蓦然", "骤然", "猛然", "霍然", "顿然"],
        "label": "填充词",
        "base_threshold": 3.0,
        "advice": "用更具体的动作或状态描写替代"
    },
    "emotion_tell": {
        "words": ["感到一阵", "心中一紧", "心中一动", "不由得", "忍不住", "情不自禁",
                  "心头一震", "心头一颤", "心中暗道", "心中大骇", "心中一凛"],
        "label": "情感直述",
        "base_threshold": 2.0,
        "advice": "通过角色的外在行为展示内心感受，而非直接陈述"
    },
    "action_cliche": {
        "words": ["嘴角微微上扬", "嘴角勾起", "眼中闪过一丝", "深吸一口气",
                  "缓缓开口", "轻声说道", "微微颔首", "眉头微蹙", "目光如炬",
                  "身形一闪", "凌空而立", "负手而立"],
        "label": "动作陈词",
        "base_threshold": 2.0,
        "advice": "用更独特、更符合角色性格的动作描写替代"
    },
    "transition_lazy": {
        "words": ["与此同时", "话分两头", "且说", "再说", "却说", "按下不表",
                  "花开两朵", "各表一枝"],
        "label": "懒惰过渡",
        "base_threshold": 1.5,
        "advice": "用场景内的自然过渡替代，如角色的移动、视角的切换"
    },
    "description_vague": {
        "words": ["某种", "一种难以言喻的", "说不出的", "莫名的", "无以名状的",
                  "无法形容的", "不可名状的"],
        "label": "模糊描写",
        "base_threshold": 1.5,
        "advice": "用具体的感官描写替代模糊形容"
    }
}

SLOP_PATTERNS = [
    {
        "regex": r"[他她它](?:感到|觉得|心想|暗想)(.{2,8})",
        "name": "show_dont_tell_feeling",
        "label": "Show-don't-Tell：情感直述",
        "base_threshold": 3,
        "advice": "通过角色的表情、动作、语言展示情感，而非直接告诉读者"
    },
    {
        "regex": r"[他她它]很(.{1,4})[的地得]",
        "name": "show_dont_tell_adjective",
        "label": "Show-don't-Tell：形容词堆砌",
        "base_threshold": 3,
        "advice": "用具体行为展示角色状态，而非用形容词概括"
    },
    {
        "regex": r"(.{2,6})(?:说道|道)[，。]",
        "name": "dialogue_tag_repetition",
        "label": "对话标签重复",
        "base_threshold": 5,
        "advice": "用动作替代'说道'，或省略对话标签（上下文清晰时）"
    },
    {
        "regex": r"(?:突然|忽然|猛地|霎时|刹那间)",
        "name": "sudden_event_abuse",
        "label": "突发事件滥用",
        "base_threshold": 3,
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

RHYTHM_THRESHOLD_MULTIPLIERS = {
    "opening": {
        "filler": 0.7,
        "emotion_tell": 0.6,
        "action_cliche": 0.7,
        "transition_lazy": 0.8,
        "description_vague": 0.8,
        "show_dont_tell_feeling": 0.7,
        "show_dont_tell_adjective": 0.8,
        "dialogue_tag_repetition": 0.8,
        "sudden_event_abuse": 1.2,
    },
    "transition": {
        "filler": 0.8,
        "emotion_tell": 0.8,
        "action_cliche": 0.8,
        "transition_lazy": 0.9,
        "description_vague": 0.9,
        "show_dont_tell_feeling": 0.8,
        "show_dont_tell_adjective": 0.9,
        "dialogue_tag_repetition": 0.9,
        "sudden_event_abuse": 1.0,
    },
    "climax": {
        "filler": 1.5,
        "emotion_tell": 1.8,
        "action_cliche": 1.3,
        "transition_lazy": 0.6,
        "description_vague": 0.6,
        "show_dont_tell_feeling": 1.5,
        "show_dont_tell_adjective": 1.2,
        "dialogue_tag_repetition": 1.2,
        "sudden_event_abuse": 1.8,
    },
    "revelation": {
        "filler": 0.9,
        "emotion_tell": 1.0,
        "action_cliche": 0.9,
        "transition_lazy": 0.7,
        "description_vague": 0.7,
        "show_dont_tell_feeling": 0.9,
        "show_dont_tell_adjective": 0.9,
        "dialogue_tag_repetition": 0.9,
        "sudden_event_abuse": 1.0,
    },
    "cooldown": {
        "filler": 0.7,
        "emotion_tell": 0.6,
        "action_cliche": 0.7,
        "transition_lazy": 1.0,
        "description_vague": 0.8,
        "show_dont_tell_feeling": 0.6,
        "show_dont_tell_adjective": 0.7,
        "dialogue_tag_repetition": 0.8,
        "sudden_event_abuse": 0.7,
    }
}

EMOTION_INTENSITY_KEYWORDS = {
    "high": ["绝境", "崩溃", "爆发", "怒吼", "嘶吼", "惨叫", "狂笑", "绝望",
             "拼命", "疯狂", "颤抖", "崩溃", "撕裂", "粉碎", "毁灭", "死亡",
             "鲜血", "杀", "战", "败", "亡", "碎", "裂"],
    "medium": ["紧张", "警惕", "犹豫", "焦虑", "不安", "愤怒", "激动", "惊讶",
               "震惊", "恐惧", "期待", "决心", "坚定", "挣扎", "对抗"],
    "low": ["平静", "微笑", "闲聊", "漫步", "品茶", "沉思", "回忆", "温暖",
            "安宁", "舒适", "惬意", "悠然", "淡然", "从容"]
}

EMOTION_ALTERNATIVES = {
    "emotion_tell": {
        "心中一紧": {
            "climax": ["喉咙像被扼住", "后脊发凉", "血液仿佛凝固"],
            "revelation": ["瞳孔骤缩", "手指不自觉攥紧", "呼吸一滞"],
            "transition": ["手心微微发潮", "脚步顿了一拍", "声音低了半分"],
            "cooldown": ["眉心微微发紧", "端茶的手停了一瞬", "目光移向窗外"],
            "opening": ["指尖微微发凉", "后背绷紧", "话到嘴边咽了回去"]
        },
        "心中一震": {
            "climax": ["如遭雷击", "浑身一僵", "脑中轰然炸开"],
            "revelation": ["瞳孔猛地收缩", "手上的东西差点脱落", "整个人定在原地"],
            "transition": ["动作一滞", "眉头跳了跳", "手里的动作停了"],
            "cooldown": ["愣了一瞬", "茶杯在手中转了半圈", "目光微微一凝"],
            "opening": ["脚步一顿", "呼吸停了半拍", "手不自觉握紧"]
        },
        "深吸一口气": {
            "climax": ["咬碎了牙关", "攥紧拳头直到指节发白", "将翻涌的血气硬压下去"],
            "revelation": ["闭了闭眼", "喉结滚动了一下", "将到嘴边的话咽回"],
            "transition": ["活动了一下发僵的肩膀", "揉了揉眉心", "站起身走了两步"],
            "cooldown": ["仰头望了望天", "慢慢松开攥紧的手", "长长地吐出一口气"],
            "opening": ["挺直了脊背", "目光扫过四周", "将翻涌的情绪压回眼底"]
        },
        "嘴角微微上扬": {
            "climax": ["露出一个危险的弧度", "笑意不达眼底", "嘴角扯出一抹冷意"],
            "revelation": ["似笑非笑", "眼底闪过一丝玩味", "唇角微不可察地动了动"],
            "transition": ["挑了挑眉", "偏了偏头", "嘴角动了动没说话"],
            "cooldown": ["难得地弯了弯嘴角", "眉眼间柔和了几分", "笑意从眼底漫出来"],
            "opening": ["没接话，只是嘴角动了动", "似是而非地笑了笑", "眼底有一瞬的暖意"]
        },
        "眼中闪过一丝": {
            "climax": ["眼底燃起", "目光骤然凌厉", "眸中杀意毕露"],
            "revelation": ["目光微变", "眼底暗流涌动", "眸光一沉"],
            "transition": ["眼神微动", "目光掠过", "眸光一闪"],
            "cooldown": ["眼底有一瞬的波动", "目光柔和了片刻", "眸中掠过一丝暖色"],
            "opening": ["眸色微深", "目光落在远处", "眼底暗了暗"]
        }
    },
    "action_cliche": {
        "缓缓开口": {
            "climax": ["声音沙哑", "从牙缝里挤出几个字", "嗓音像被砂纸磨过"],
            "default": ["顿了顿才说", "沉默片刻后道", "过了好一会儿才出声"]
        },
        "微微颔首": {
            "climax": ["重重一点头", "果断地点头", "咬着牙点了头"],
            "default": ["应了一声", "点了下头", "嗯了一声"]
        }
    },
    "filler": {
        "不禁": {
            "climax": ["再也控制不住", "终于", "再也按捺不住"],
            "default": ["下意识", "自然而然地", "顺势"]
        },
        "竟然": {
            "climax": ["万万没想", "做梦也没想到", "怎么也没料到"],
            "default": ["没想到", "出乎意料", "谁承想"]
        }
    }
}


class AntiSlopChecker:
    """Anti-Slop免疫系统检查器 v2 - 上下文自适应"""

    _ref_alternatives_cache = {}

    def __init__(self, genre: str = "", custom_banned_words: List[str] = None,
                 rhythm_type: str = "transition", reference_ids: List[str] = None):
        self.genre = genre
        self.custom_banned = custom_banned_words or []
        self.slop_words = dict(SLOP_WORDS_ZH)
        self.slop_patterns = list(SLOP_PATTERNS)
        self.rhythm_type = rhythm_type
        self.reference_ids = reference_ids or []
        self._emotion_cache = {}
        self._load_ref_alternatives()

        genre_overrides = GENRE_SLOP_OVERRIDES.get(genre, {})
        if genre_overrides:
            extra_banned = genre_overrides.get("extra_banned", [])
            if extra_banned:
                self.slop_words["genre_banned"] = {
                    "words": extra_banned,
                    "label": f"{genre}题材禁忌词",
                    "base_threshold": 0.5,
                    "advice": f"该词汇不属于{genre}题材，请替换"
                }
            extra_cliche = genre_overrides.get("extra_cliche", [])
            if extra_cliche:
                self.slop_words["genre_cliche"] = {
                    "words": extra_cliche,
                    "label": f"{genre}题材陈词",
                    "base_threshold": 1.0,
                    "advice": f"该表达在{genre}题材中过于常见，请用更独特的方式表达"
                }

    def _detect_emotion_intensity(self, content: str) -> str:
        if content in self._emotion_cache:
            return self._emotion_cache[content]

        scores = {"high": 0, "medium": 0, "low": 0}
        for intensity, keywords in EMOTION_INTENSITY_KEYWORDS.items():
            for kw in keywords:
                count = content.count(kw)
                if count > 0:
                    scores[intensity] += count

        total = sum(scores.values())
        if total == 0:
            result = "medium"
        elif scores["high"] > scores["low"] * 2:
            result = "high"
        elif scores["low"] > scores["high"] * 2:
            result = "low"
        else:
            result = "medium"

        self._emotion_cache[content] = result
        return result

    def _get_adaptive_threshold(self, category: str, base_threshold: float,
                                 emotion_intensity: str = None) -> float:
        rhythm_mult = RHYTHM_THRESHOLD_MULTIPLIERS.get(self.rhythm_type, {}).get(category, 1.0)

        if emotion_intensity is None:
            emotion_intensity = "medium"

        emotion_mult = 1.0
        if category in ("emotion_tell", "show_dont_tell_feeling", "sudden_event_abuse"):
            if emotion_intensity == "high":
                emotion_mult = 1.5
            elif emotion_intensity == "low":
                emotion_mult = 0.6
        elif category in ("action_cliche", "description_vague"):
            if emotion_intensity == "high":
                emotion_mult = 1.2
            elif emotion_intensity == "low":
                emotion_mult = 0.8

        return base_threshold * rhythm_mult * emotion_mult

    def _load_ref_alternatives(self):
        """从参考作品的段落中学习替代词"""
        if not self.reference_ids:
            return

        cache_key = ",".join(sorted(self.reference_ids))
        if cache_key in AntiSlopChecker._ref_alternatives_cache:
            self._ref_alternatives = AntiSlopChecker._ref_alternatives_cache[cache_key]
            return

        self._ref_alternatives = {}
        all_slop_words = set()
        for cat_config in SLOP_WORDS_ZH.values():
            all_slop_words.update(cat_config["words"])

        for ref_id in self.reference_ids[:3]:
            try:
                passages = fetch_all(
                    "SELECT passage_text FROM reference_passages WHERE reference_id = ? LIMIT 20",
                    (ref_id,)
                )
                for p in passages:
                    text = p.get('passage_text', '')
                    if not text:
                        continue
                    for slop_word in all_slop_words:
                        if slop_word in text:
                            idx = text.find(slop_word)
                            start = max(0, idx - 30)
                            end = min(len(text), idx + len(slop_word) + 30)
                            context_snippet = text[start:end].replace('\n', ' ')
                            if slop_word not in self._ref_alternatives:
                                self._ref_alternatives[slop_word] = []
                            self._ref_alternatives[slop_word].append(context_snippet)
            except Exception:
                pass

        AntiSlopChecker._ref_alternatives_cache[cache_key] = self._ref_alternatives

    def _get_alternative(self, category: str, word: str) -> Optional[List[str]]:
        cat_alternatives = EMOTION_ALTERNATIVES.get(category, {})
        word_alternatives = cat_alternatives.get(word, {})
        if not word_alternatives:
            default = word_alternatives.get("default")
            if default:
                return default
            return None

        rhythm_key = self.rhythm_type
        if rhythm_key in word_alternatives:
            return word_alternatives[rhythm_key]

        if "default" in word_alternatives:
            return word_alternatives["default"]

        first_val = next(iter(word_alternatives.values()))
        return first_val

    def check(self, content: str, context: Dict = None) -> List[Dict]:
        issues = []
        emotion_intensity = self._detect_emotion_intensity(content)

        for category, config in self.slop_words.items():
            words = config["words"]
            base_threshold = config.get("base_threshold", config.get("threshold", 2.0))
            label = config["label"]
            advice = config["advice"]

            adaptive_threshold = self._get_adaptive_threshold(category, base_threshold, emotion_intensity)

            found = [w for w in words if w in content]
            if not found:
                continue

            count = sum(content.count(w) for w in found)
            density = count / max(len(content) / 100, 1)

            if density > adaptive_threshold:
                alternatives = {}
                for w in found[:3]:
                    alt = self._get_alternative(category, w)
                    if alt:
                        alternatives[w] = alt

                alt_text = ""
                if alternatives:
                    alt_parts = [f"'{w}'→{'/'.join(alts[:2])}" for w, alts in alternatives.items()]
                    alt_text = f" 替代建议：{'；'.join(alt_parts)}"

                issues.append({
                    "type": f"slop_{category}",
                    "severity": "warning",
                    "description": f"AI痕迹密度过高（{label}）：{density:.1f}次/百字（自适应阈值{adaptive_threshold:.1f}，节奏={self.rhythm_type}，情绪={emotion_intensity}）",
                    "evidence": f"发现：{'、'.join(found[:5])}（共{count}次）",
                    "suggestion": advice + alt_text
                })

        for pattern_config in self.slop_patterns:
            regex = pattern_config["regex"]
            name = pattern_config["name"]
            label = pattern_config["label"]
            base_threshold = pattern_config.get("base_threshold", pattern_config.get("threshold", 3))
            advice = pattern_config["advice"]

            adaptive_threshold = self._get_adaptive_threshold(name, float(base_threshold), emotion_intensity)

            try:
                matches = re.findall(regex, content)
                if len(matches) > adaptive_threshold:
                    sample = str(matches[0]) if matches else ""
                    issues.append({
                        "type": f"slop_{name}",
                        "severity": "info",
                        "description": f"{label}：出现{len(matches)}次（自适应阈值{adaptive_threshold:.1f}，节奏={self.rhythm_type}，情绪={emotion_intensity}）",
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

    def get_slop_score(self, content: str, context: Dict = None) -> float:
        issues = self.check(content, context)
        if not issues:
            return 0.0

        penalty = 0.0
        for issue in issues:
            if issue["severity"] == "warning":
                penalty += 3.0
            elif issue["severity"] == "info":
                penalty += 1.0

        return min(penalty, 30.0)

    def get_emotion_aware_replacements(self, content: str) -> Dict[str, List[str]]:
        replacements = {}
        for category, cat_alts in EMOTION_ALTERNATIVES.items():
            for word, rhythm_alts in cat_alts.items():
                if word in content:
                    alts = self._get_alternative(category, word)
                    if alts:
                        replacements[word] = alts
        return replacements
