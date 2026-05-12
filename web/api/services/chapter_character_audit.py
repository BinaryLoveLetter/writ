"""M118：人物一致性审计 — 生成后自动发现人物跑偏"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

PERSONALITY_TRAIT_GROUPS = {
    "冷酷型": ["冷酷", "冷漠", "无情", "铁血", "冰冷", "淡漠"],
    "热情型": ["热情", "开朗", "活泼", "豪爽", "乐观", "阳光"],
    "沉默型": ["沉默", "寡言", "沉默寡言", "内敛", "不善言辞"],
    "温柔型": ["温柔", "体贴", "善良", "温婉", "柔和"],
    "阴险型": ["阴险", "狡诈", "阴鸷", "城府", "诡计多端"],
    "冲动型": ["冲动", "暴躁", "鲁莽", "急性", "莽撞"],
    "谨慎型": ["谨慎", "小心", "谨慎小心", "周密", "三思"],
    "高傲型": ["高傲", "孤傲", "傲慢", "自负", "目中无人"],
}

PERSONALITY_ACTION_MAP = {
    "冷酷型": {
        "forbidden": ["热情", "温柔", "亲切", "和蔼", "笑容满面", "热泪盈眶", "感动不已"],
        "expected": ["冷笑", "漠然", "冷声", "冰冷", "淡漠"],
    },
    "沉默型": {
        "forbidden": ["滔滔不绝", "侃侃而谈", "说个不停", "话多", "健谈"],
        "expected": ["简短", "默默", "一言不发", "只说了"],
    },
    "冲动型": {
        "forbidden": ["冷静分析", "沉着", "从容不迫", "再三考虑", "深思熟虑"],
        "expected": ["冲", "怒", "暴", "猛然"],
    },
    "谨慎型": {
        "forbidden": ["不假思索", "毫不犹豫", "冲动", "莽撞", "鲁莽"],
        "expected": ["思索", "考虑", "谨慎", "小心", "犹豫"],
    },
    "高傲型": {
        "forbidden": ["卑微", "哀求", "跪求", "卑躬屈膝", "低三下四"],
        "expected": ["傲然", "不屑", "俯视", "睥睨"],
    },
}

RELATIONSHIP_REVERSAL_KEYWORDS = {
    "背叛": ["背叛", "出卖", "投敌", "倒戈", "叛变"],
    "反目": ["反目成仇", "翻脸", "决裂", "敌对", "为敌"],
    "和解": ["化解", "和解", "冰释前嫌", "握手言和"],
}

POWER_JUMP_KEYWORDS = {
    "大突破": ["突破", "晋升", "进阶", "觉醒", "蜕变", "顿悟"],
    "连跳": ["连破", "连升", "暴涨", "飙升", "突飞猛进"],
    "跌落": ["跌落", "倒退", "退化", "修为尽废", "功力尽失"],
}

TITLE_PATTERNS = ["前辈", "师叔", "师伯", "师尊", "师父", "师兄", "师弟", "师姐", "师妹",
                  "大人", "殿下", "陛下", "少主", "掌门", "宗主", "长老", "阁主"]

def _find_personality_type(personality: str) -> str | None:
    if not personality:
        return None
    for ptype, traits in PERSONALITY_TRAIT_GROUPS.items():
        for trait in traits:
            if trait in personality:
                return ptype
    return None


def _extract_character_data(context: dict[str, Any]) -> list[dict[str, Any]]:
    truth_files = context.get("truth_files", {})
    character_matrix = truth_files.get("character_matrix", {})
    chars = character_matrix.get("characters", [])
    if not chars:
        chars = context.get("characters", [])
    return chars


def _audit_dead_characters(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """死亡/失踪人物行动检测"""
    issues = []

    dead_chars = []
    for c in characters:
        status = c.get("status", "")
        if status in ("死亡", "dead", "已死亡", "阵亡", "陨落", "失踪", "missing"):
            name = c.get("name", "")
            if name and len(name) >= 2:
                dead_chars.append((name, status))

    for name, status in dead_chars:
        if name not in content:
            continue
        action_patterns = [
            f"{name}说", f"{name}道", f"{name}笑", f"{name}点头",
            f"{name}站起", f"{name}走", f"{name}挥", f"{name}握",
            f"{name}出手", f"{name}施展", f"{name}拔", f"{name}冲",
        ]
        for p in action_patterns:
            if p in content:
                status_label = "死亡" if status != "失踪" else "失踪"
                issues.append({
                    "type": "dead_character_active",
                    "severity": "critical",
                    "description": f"已{status_label}角色'{name}'出现主动行为",
                    "evidence": p,
                    "suggestion": f"移除{name}的主动行为，或通过回忆/幻觉等方式处理",
                })
                break

    return issues


def _audit_name_confusion(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """称呼混乱检测"""
    issues = []

    char_names = []
    for c in characters:
        name = c.get("name", "")
        if name and len(name) >= 2:
            char_names.append((name, c.get("role", "")))

    if len(char_names) < 3:
        return issues

    for title in TITLE_PATTERNS:
        if title not in content:
            continue
        idx = content.find(title)
        ctx = content[max(0, idx - 30):idx + len(title) + 30]

        surname = title[0]
        if len(title) >= 2:
            full_title = title
            for name, role in char_names:
                if name.endswith(full_title) and name != full_title:
                    if name in ctx:
                        break
                if name.startswith(surname) and name != title:
                    if f"{surname}{title[1:]}" in ctx:
                        issues.append({
                            "type": "name_title_confusion",
                            "severity": "warning",
                            "description": f"称呼'{title}'可能与角色'{name}'混淆",
                            "evidence": ctx.strip()[:60],
                            "suggestion": f"确认'{title}'称呼的对象与'{name}'不冲突",
                        })
                        break

    mentioned = []
    for name, _ in char_names:
        if name in content:
            mentioned.append(name)

    surname_map = {}
    for name in mentioned:
        if len(name) >= 2:
            s = name[0]
            if s not in surname_map:
                surname_map[s] = []
            surname_map[s].append(name)

    for s, names in surname_map.items():
        if len(names) >= 2:
            for i, n1 in enumerate(names):
                for n2 in names[i + 1:]:
                    if n1 in content and n2 in content:
                        idx1 = content.find(n1)
                        idx2 = content.find(n2)
                        if abs(idx1 - idx2) < 100:
                            issues.append({
                                "type": "similar_name_proximity",
                                "severity": "warning",
                                "description": f"同姓角色'{n1}'和'{n2}'在相近位置出现，容易混淆",
                                "evidence": content[max(0, min(idx1, idx2) - 15):max(idx1, idx2) + 20],
                                "suggestion": f"确保'{n1}'和'{n2}'上下文能清晰区分",
                            })

    return issues


def _audit_relationship_reversal(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """关系反转无铺垫检测"""
    issues = []

    for c in characters:
        name = c.get("name", "")
        relationships = c.get("relationships", "")
        if not name or name not in content or not relationships:
            continue

        rel_pairs = []
        for rel in relationships.replace("；", ";").split(";"):
            rel = rel.strip()
            if ":" in rel:
                target, rel_type = rel.split(":", 1)
                rel_pairs.append((target.strip(), rel_type.strip()))

        for reversal_type, keywords in RELATIONSHIP_REVERSAL_KEYWORDS.items():
            for kw in keywords:
                if kw not in content:
                    continue
                idx = content.find(kw)
                near = content[max(0, idx - 80):idx + len(kw) + 80]
                if name not in near:
                    continue

                for target, rel_type in rel_pairs:
                    if target not in near:
                        continue
                    ally_types = ["盟友", "朋友", "好友", "兄弟", "同门", "师徒", "恋人", "挚友"]
                    if rel_type in ally_types and reversal_type in ("背叛", "反目"):
                        issues.append({
                            "type": "relationship_reversal_no_foreshadowing",
                            "severity": "warning",
                            "description": f"'{name}'与'{target}'的关系从'{rel_type}'突变为'{reversal_type}'，缺少铺垫",
                            "evidence": near.strip()[:80],
                            "suggestion": f"为'{name}'与'{target}'的关系变化增加过渡描写或埋下伏笔",
                        })

                    enemy_types = ["敌人", "仇人", "死敌", "对手"]
                    if rel_type in enemy_types and reversal_type == "和解":
                        issues.append({
                            "type": "relationship_reversal_no_foreshadowing",
                            "severity": "warning",
                            "description": f"'{name}'与'{target}'的关系从'{rel_type}'突变为'{reversal_type}'，缺少铺垫",
                            "evidence": near.strip()[:80],
                            "suggestion": f"为'{name}'与'{target}'的和解增加合理的动机和铺垫",
                        })

    return issues


def _audit_ability_jump(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """能力突然跳级检测"""
    issues = []

    for c in characters:
        name = c.get("name", "")
        power_level = c.get("power_level", "")
        power_ceiling = c.get("power_ceiling", "")
        if not name or name not in content:
            continue

        for jump_type, keywords in POWER_JUMP_KEYWORDS.items():
            for kw in keywords:
                if kw not in content:
                    continue
                idx = content.find(kw)
                near = content[max(0, idx - 100):idx + len(kw) + 100]
                if name not in near:
                    continue

                if jump_type == "大突破":
                    if power_level and power_ceiling:
                        issues.append({
                            "type": "ability_sudden_jump",
                            "severity": "warning",
                            "description": f"'{name}'出现'{kw}'，当前设定实力'{power_level}'，上限'{power_ceiling}'",
                            "evidence": near.strip()[:80],
                            "suggestion": f"确认'{name}'的突破在实力设定范围内，或为此突破提供足够的剧情铺垫",
                        })

                if jump_type == "连跳":
                    issues.append({
                        "type": "ability_multi_jump",
                        "severity": "critical",
                        "description": f"'{name}'出现连续跳级'{kw}'，可能存在实力膨胀",
                        "evidence": near.strip()[:80],
                        "suggestion": f"避免'{name}'实力连跳，每次突破应有合理的修炼过程和代价",
                    })

                if jump_type == "跌落" and power_level:
                    issues.append({
                        "type": "ability_sudden_loss",
                        "severity": "warning",
                        "description": f"'{name}'实力突然'{kw}'，当前设定'{power_level}'",
                        "evidence": near.strip()[:80],
                        "suggestion": f"确认'{name}'的实力跌落有合理的剧情解释，并非单纯的剧情需要",
                    })

    return issues


def _audit_personality_mutation(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """性格突变检测"""
    issues = []

    for c in characters:
        name = c.get("name", "")
        personality = c.get("personality", "")
        if not name or name not in content or not personality:
            continue

        ptype = _find_personality_type(personality)
        if not ptype or ptype not in PERSONALITY_ACTION_MAP:
            continue

        action_map = PERSONALITY_ACTION_MAP[ptype]

        char_lines = []
        for line in content.split("\n"):
            if name in line:
                char_lines.append(line)

        if not char_lines:
            continue

        violation_count = 0
        violation_evidence = []
        for word in action_map["forbidden"]:
            for line in char_lines:
                if word in line:
                    violation_count += 1
                    violation_evidence.append(line.strip()[:60])
                    if violation_count >= 3:
                        break
            if violation_count >= 3:
                break

        expected_count = 0
        for word in action_map["expected"]:
            for line in char_lines:
                if word in line:
                    expected_count += 1

        severity = "warning"
        if violation_count >= 2 and expected_count == 0:
            severity = "critical"

        if violation_count >= 2:
            ptype_label = ptype.replace("型", "")
            issues.append({
                "type": "personality_mutation",
                "severity": severity,
                "description": f"'{name}'性格疑似突变：设定为'{ptype_label}'，但出现{violation_count}处与性格不符的行为",
                "evidence": violation_evidence[0] if violation_evidence else "",
                "suggestion": f"调整'{name}'的行为使其符合'{ptype_label}'性格，或为性格变化提供合理的转折事件",
            })

    return issues


def _audit_dynamic_state_conflict(content: str, characters: list[dict[str, Any]], context: dict[str, Any]) -> list[dict[str, Any]]:
    """动态状态与内容冲突检测（M117衔接）"""
    issues = []

    dynamic_states = context.get("character_dynamic_states", {})
    if not dynamic_states:
        return issues

    for c in characters:
        name = c.get("name", "")
        if not name or name not in content:
            continue

        state = dynamic_states.get(name, {})
        if not state:
            continue

        prev_status = state.get("ability_status", "")
        if prev_status == "受伤":
            recovery_words = ["恢复", "痊愈", "康复", "完全恢复"]
            for rw in recovery_words:
                if rw in content:
                    idx = content.find(rw)
                    near = content[max(0, idx - 50):idx + len(rw) + 50]
                    if name in near:
                        issues.append({
                            "type": "dynamic_state_conflict",
                            "severity": "warning",
                            "description": f"'{name}'上一章处于'受伤'状态，本章出现'{rw}'但可能恢复过快",
                            "evidence": near.strip()[:80],
                            "suggestion": f"为'{name}'的伤愈过程增加合理的时间跨度",
                        })

    return issues


def _audit_knowledge_boundary(content: str, characters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """知识边界检查：角色不应知道超出其认知范围的信息"""
    issues = []

    for c in characters:
        name = c.get("name", "")
        knowledge = c.get("knowledge_boundary", [])
        if not name or not knowledge or name not in content:
            continue

        if isinstance(knowledge, str):
            knowledge = [knowledge]

        for k in knowledge:
            if not k or k not in content:
                continue
            idx = content.find(k)
            near = content[max(0, idx - 40):idx + len(k) + 40]
            if name not in near:
                continue
            issues.append({
                "type": "knowledge_boundary_violation",
                "severity": "warning",
                "description": f"'{name}'可能不应知道「{k}」",
                "evidence": near.strip()[:80],
                "suggestion": f"检查'{name}'是否通过合理途径获知「{k}」",
            })

    return issues


def audit_character_consistency(
    content: str,
    context: dict[str, Any],
    novel_id: str = "",
) -> list[dict[str, Any]]:
    """M118：人物一致性审计主入口

    对生成章节进行七项人物一致性检查：
    1. 死亡/失踪人物行动
    2. 称呼混乱
    3. 关系反转无铺垫
    4. 能力突然跳级
    5. 性格突变
    6. 动态状态冲突（M117衔接）
    7. 知识边界违规

    返回 issue 列表，每个 issue 包含 type / severity / description / evidence / suggestion。
    severity: 'critical' → 触发 retry；'warning' → 记录 issues。
    """
    characters = _extract_character_data(context)
    if not characters:
        return []

    all_issues = []

    try:
        all_issues.extend(_audit_dead_characters(content, characters))
    except Exception as e:
        logger.warning(f"死亡角色审计失败: {e}")

    try:
        all_issues.extend(_audit_name_confusion(content, characters))
    except Exception as e:
        logger.warning(f"称呼混淆审计失败: {e}")

    try:
        all_issues.extend(_audit_relationship_reversal(content, characters))
    except Exception as e:
        logger.warning(f"关系反转审计失败: {e}")

    try:
        all_issues.extend(_audit_ability_jump(content, characters))
    except Exception as e:
        logger.warning(f"能力跳级审计失败: {e}")

    try:
        all_issues.extend(_audit_personality_mutation(content, characters))
    except Exception as e:
        logger.warning(f"性格突变审计失败: {e}")

    try:
        all_issues.extend(_audit_dynamic_state_conflict(content, characters, context))
    except Exception as e:
        logger.warning(f"动态状态冲突审计失败: {e}")

    try:
        all_issues.extend(_audit_knowledge_boundary(content, characters))
    except Exception as e:
        logger.warning(f"知识边界审计失败: {e}")

    return all_issues