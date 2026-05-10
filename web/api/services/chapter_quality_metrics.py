"""Deterministic quality metric helpers for chapter generation."""

from __future__ import annotations

from typing import Any


def calc_coherence(content: str, context: dict[str, Any]) -> float:
    """
    真实计算连贯性分数

    检查维度：
    1. 段落间过渡词使用
    2. 前文关键词回引率
    3. 场景连续性
    4. 对话/叙述比例
    """
    score = 70.0

    paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
    if len(paragraphs) < 2:
        return 50.0

    transition_words = [
        "然而",
        "但是",
        "不过",
        "可是",
        "因此",
        "所以",
        "于是",
        "接着",
        "随后",
        "然后",
        "这时",
        "此刻",
        "与此同时",
        "就在这时",
        "话分两头",
    ]
    transition_count = sum(
        1 for p in paragraphs[1:]
        if any(tw in p[:20] for tw in transition_words)
    )
    transition_ratio = transition_count / max(len(paragraphs) - 1, 1)
    if 0.1 <= transition_ratio <= 0.5:
        score += 10
    elif transition_ratio > 0.5:
        score -= 5

    prev_summary = context.get("previous_summary", "")
    if prev_summary and len(prev_summary) > 20:
        def char_bigrams(text):
            return set(
                text[i:i + 2]
                for i in range(len(text) - 1)
                if not text[i].isspace() and not text[i + 1].isspace()
            )

        prev_bigrams = char_bigrams(prev_summary)
        content_bigrams = char_bigrams(content)
        overlap = prev_bigrams & content_bigrams
        overlap_ratio = len(overlap) / max(len(prev_bigrams), 1)
        if overlap_ratio > 0.02:
            score += min(15, overlap_ratio * 100)
        else:
            score -= 10

    dialogue_lines = [p for p in paragraphs if '"' in p or "“" in p or "「" in p]
    dialogue_ratio = len(dialogue_lines) / max(len(paragraphs), 1)
    if 0.15 <= dialogue_ratio <= 0.6:
        score += 5
    elif dialogue_ratio > 0.7:
        score -= 5

    outline = context.get("outline", {})
    if outline and outline.get("outline"):
        outline_text = outline["outline"]
        outline_bigrams = {
            outline_text[i:i + 2]
            for i in range(len(outline_text) - 1)
            if not outline_text[i].isspace()
        }
        content_bigrams_set = {
            content[i:i + 2]
            for i in range(len(content) - 1)
            if not content[i].isspace()
        }
        outline_overlap = outline_bigrams & content_bigrams_set
        if len(outline_bigrams) > 0 and len(outline_overlap) / len(outline_bigrams) > 0.05:
            score += 5

    return min(100, max(0, score))


def calc_consistency(content: str, context: dict[str, Any]) -> float:
    """
    真实计算一致性分数

    检查维度：
    1. 角色名是否出现且行为匹配
    2. 角色语言标记是否一致
    3. 世界观术语一致性
    4. 实力一致性（对比 character_matrix）
    5. 资源一致性（对比 resource_ledger）
    """
    score = 70.0

    truth_files = context.get("truth_files", {})
    character_matrix = truth_files.get("character_matrix", {})
    characters = character_matrix.get("characters", [])
    if not characters:
        characters = context.get("characters", [])
    if not characters:
        return 75.0

    mentioned_chars = []
    for ch in characters:
        name = ch.get("name", "")
        if name and name in content:
            mentioned_chars.append(ch)

    if mentioned_chars:
        score += min(15, len(mentioned_chars) * 5)
    else:
        score -= 10

    for ch in mentioned_chars:
        speech_habits = ch.get("speech_habits", "")
        if speech_habits:
            habit_words = [w.strip() for w in speech_habits.replace("，", ",").split(",") if w.strip()]
            has_habit = any(h in content for h in habit_words if len(h) >= 2)
            if has_habit:
                score += 3
            else:
                score -= 2

        personality = ch.get("personality", "")
        if personality:
            negative_traits = ["冷酷", "沉默", "寡言", "冷漠"]
            positive_traits = ["热情", "开朗", "活泼", "乐观"]
            has_negative = any(t in personality for t in negative_traits)
            has_positive = any(t in personality for t in positive_traits)

            char_dialogues = []
            for line in content.split("\n"):
                if ch.get("name", "") in line and ('"' in line or "“" in line):
                    char_dialogues.append(line)

            if char_dialogues:
                if has_negative:
                    exclamations = sum(1 for d in char_dialogues if "！" in d or "!" in d)
                    if exclamations > len(char_dialogues) * 0.5:
                        score -= 3
                if has_positive:
                    exclamations = sum(1 for d in char_dialogues if "！" in d or "!" in d)
                    if exclamations < len(char_dialogues) * 0.2:
                        score -= 2

        power = ch.get("current_power", "")
        name = ch.get("name", "")
        if name and power and name in content:
            downgrade_words = ["跌落", "倒退", "退化", "失去修为", "修为尽废"]
            if any(w in content for w in downgrade_words):
                score -= 5

    novel = context.get("novel", {})
    genre = novel.get("genre", "")
    if genre:
        genre_keywords = {
            "玄幻": ["修炼", "灵气", "功法", "境界", "丹药"],
            "都市": ["公司", "总裁", "合同", "会议", "项目"],
            "仙侠": ["飞剑", "道法", "仙器", "渡劫", "灵根"],
            "科幻": ["量子", "星舰", "AI", "基因", "虫洞"],
        }
        keywords = genre_keywords.get(genre, [])
        if keywords:
            keyword_hits = sum(1 for k in keywords if k in content)
            if keyword_hits > 0:
                score += min(10, keyword_hits * 3)

    resource_ledger = truth_files.get("resource_ledger", {})
    consumed = [it for it in resource_ledger.get("items", []) if it.get("status") == "已消耗"]
    for it in consumed:
        item_name = it.get("name", "")
        if item_name and len(item_name) >= 3:
            use_patterns = [f"拿出{item_name[:3]}", f"取出{item_name[:3]}", f"使用{item_name[:3]}"]
            if any(p in content for p in use_patterns):
                score -= 10

    return min(100, max(0, score))
