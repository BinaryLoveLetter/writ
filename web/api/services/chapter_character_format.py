"""Character formatting helpers for chapter prompts."""

from __future__ import annotations

from typing import Any


def format_character_info(character: dict[str, Any]) -> str:
    parts = [f"- {character.get('name', '未知')}"]

    # 纪实模式性别（男女对半采样支撑，gender 非空才输出，网文角色为空不影响）
    if character.get("gender"):
        parts.append(f"  性别：{character['gender']}")

    if character.get("personality"):
        parts.append(f"  性格：{character['personality']}")
    if character.get("description"):
        parts.append(f"  描述：{character['description']}")

    goal_parts = []
    if character.get("surface_goal"):
        goal_parts.append(f"表层目标：{character['surface_goal']}")
    if character.get("stage_goal"):
        goal_parts.append(f"阶段目标：{character['stage_goal']}")
    if character.get("deep_obsession"):
        goal_parts.append(f"深层执念：{character['deep_obsession']}")
    if goal_parts:
        parts.append("  【目标层】" + " | ".join(goal_parts))

    if character.get("arc_type"):
        parts.append(f"  成长弧线：{character['arc_type']}")

    speech_parts = []
    if character.get("speech_habits"):
        speech_parts.append(f"口头禅/语癖：{character['speech_habits']}")
    if character.get("speech_examples"):
        speech_parts.append(f"示例台词：{character['speech_examples']}")
    if speech_parts:
        parts.append("  【语言标记】" + " | ".join(speech_parts))

    power_parts = []
    if character.get("power_level"):
        power_parts.append(f"当前实力：{character['power_level']}")
    if character.get("power_ceiling"):
        power_parts.append(f"天花板：{character['power_ceiling']}")
    if character.get("power_cost"):
        power_parts.append(f"代价：{character['power_cost']}")
    if power_parts:
        parts.append("  【战力体系】" + " | ".join(power_parts))

    return "\n".join(parts)
