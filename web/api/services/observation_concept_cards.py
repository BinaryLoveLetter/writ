"""观察录概念卡与来源卡工具。"""

from __future__ import annotations

import json
from typing import Any


DEFAULT_OBSERVATION_CONCEPT_CARDS: list[dict[str, Any]] = [
    {
        "concept_name": "同伴排斥",
        "plain_explanation": "个体被小群体拒绝、忽视或排除在共同活动之外。",
        "applies_to_volumes": [1, 2],
        "misuse_warnings": "不要把孩子写成天生恶意；重点写规则、模仿和安全感争夺。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
    {
        "concept_name": "社会比较",
        "plain_explanation": "人通过和他人比较来判断自己的位置、价值和安全程度。",
        "applies_to_volumes": [1, 2, 3, 4],
        "misuse_warnings": "不要写成所有人都虚荣；比较也可能来自生存压力。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
    {
        "concept_name": "依恋与安全感",
        "plain_explanation": "人在亲密关系中对稳定回应、被留下和被选择的需要。",
        "applies_to_volumes": [1, 2, 5],
        "misuse_warnings": "不要用概念诊断人物，不给人物贴病理标签。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
    {
        "concept_name": "角色期待",
        "plain_explanation": "家庭、学校、职场或亲密关系对一个人应如何表现的默认要求。",
        "applies_to_volumes": [3, 4, 6],
        "misuse_warnings": "不要把角色期待写成单向压迫；要写互相默认和默认落空。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
    {
        "concept_name": "补偿心理",
        "plain_explanation": "成年后用消费、选择权、掌控感或关系优势弥补早年缺失。",
        "applies_to_volumes": [5, 6],
        "misuse_warnings": "不要把补偿都写成堕落；补偿也可能是自救、修复和重新排序。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
    {
        "concept_name": "生命回顾",
        "plain_explanation": "人在晚年重新整理一生选择、关系和遗憾的过程。",
        "applies_to_volumes": [7],
        "misuse_warnings": "不要把晚年写成统一的释然或悔恨；终局也有迟钝、空白和不愿回看。",
        "source_notes": "默认写作概念卡，未绑定具体论文来源。",
        "source_refs": [],
        "allow_explicit_mention": False,
    },
]


def normalize_concept_cards(value: Any) -> list[dict[str, Any]]:
    """把前端、配置或上下文传入的概念卡整理成列表。"""
    if not value:
        return []
    if isinstance(value, str):
        try:
            loaded = json.loads(value)
        except json.JSONDecodeError:
            return []
        return normalize_concept_cards(loaded)
    if isinstance(value, dict):
        if isinstance(value.get("cards"), list):
            value = value["cards"]
        else:
            value = [value]
    if not isinstance(value, list):
        return []

    cards: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        name = _clean(item.get("concept_name") or item.get("name"), 60)
        if not name:
            continue
        cards.append(
            {
                "concept_name": name,
                "plain_explanation": _clean(item.get("plain_explanation") or item.get("explanation"), 240),
                "applies_to_volumes": _normalize_volume_numbers(item.get("applies_to_volumes")),
                "misuse_warnings": _clean(item.get("misuse_warnings") or item.get("warning"), 180),
                "source_notes": _clean(item.get("source_notes") or item.get("source_note"), 180),
                "source_refs": _normalize_source_refs(item.get("source_refs") or item.get("sources")),
                "allow_explicit_mention": bool(item.get("allow_explicit_mention")),
            }
        )
    return cards


def default_concept_cards_for_volume(volume_number: int | str | None = None) -> list[dict[str, Any]]:
    """返回适合当前卷的默认概念卡；无卷号时返回全部默认卡。"""
    volume = _to_int(volume_number)
    cards = normalize_concept_cards(DEFAULT_OBSERVATION_CONCEPT_CARDS)
    if volume <= 0:
        return cards
    matched = [card for card in cards if volume in card.get("applies_to_volumes", [])]
    return matched or cards


def format_concept_cards_for_prompt(
    cards: Any,
    *,
    volume_number: int | str | None = None,
    max_cards: int = 5,
    include_default_when_empty: bool = False,
) -> str:
    """格式化为 prompt 块。"""
    normalized = normalize_concept_cards(cards)
    using_default = False
    if not normalized and include_default_when_empty:
        normalized = default_concept_cards_for_volume(volume_number)
        using_default = True
    if not normalized:
        return ""

    lines = [
        "## 观察录概念卡与来源边界",
        "这些概念只作为后台理解和误用提醒，正文优先写场景、动作、关系和沉默。",
        "没有明确来源支撑时，禁止写“研究表明”“数据证明”“心理学证明”等断言。",
    ]
    if using_default:
        lines.append("当前使用默认写作概念卡：未绑定具体论文来源，不得在正文中明说学术依据。")

    for card in normalized[:max_cards]:
        source_refs = card.get("source_refs") or []
        source_text = "；".join(source_refs[:3]) if source_refs else card.get("source_notes") or "未提供来源"
        explicit = "可在正文中明说" if card.get("allow_explicit_mention") and source_refs else "仅作后台约束"
        volumes = card.get("applies_to_volumes") or []
        volume_text = "、".join(str(v) for v in volumes) if volumes else "未限定"
        lines.extend(
            [
                f"- 概念：{card['concept_name']}",
                f"  通俗解释：{card.get('plain_explanation') or '未提供'}",
                f"  适用卷：{volume_text}",
                f"  误用提醒：{card.get('misuse_warnings') or '不得替人物下诊断'}",
                f"  来源边界：{source_text}；{explicit}",
            ]
        )
    return "\n".join(lines) + "\n"


def has_source_backing(value: Any) -> bool:
    """判断概念卡是否有可作为正文断言支撑的来源。"""
    for card in normalize_concept_cards(value):
        refs = [ref for ref in card.get("source_refs", []) if _is_concrete_source(ref)]
        if refs:
            return True
        note = str(card.get("source_notes") or "").strip()
        if note and not _is_placeholder_source(note):
            return True
    return False


def _clean(value: Any, limit: int) -> str:
    text = str(value or "").strip()
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "..."


def _normalize_volume_numbers(value: Any) -> list[int]:
    if value is None:
        return []
    if isinstance(value, (int, str)):
        value = [value]
    if not isinstance(value, list):
        return []
    numbers: list[int] = []
    for item in value:
        number = _to_int(item)
        if number > 0 and number not in numbers:
            numbers.append(number)
    return numbers


def _normalize_source_refs(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    refs = [_clean(item, 180) for item in value]
    return [ref for ref in refs if ref]


def _to_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _is_placeholder_source(value: str) -> bool:
    lowered = value.lower()
    placeholders = ("默认", "未绑定", "未提供", "待补充", "写作概念卡", "用户提供")
    return any(token in lowered for token in placeholders)


def _is_concrete_source(value: str) -> bool:
    return bool(value.strip()) and not _is_placeholder_source(value)
