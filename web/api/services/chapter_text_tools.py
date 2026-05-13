"""Text-level helpers for chapter audit and patch application."""

from __future__ import annotations

import logging
from typing import Any

from web.api.services.novel_generator import PatchResult, QualityIssue, TextPatch

logger = logging.getLogger(__name__)


def _extract_evidence(content: str, keyword: str, context_radius: int = 50) -> str:
    if not keyword or not content:
        return ""
    idx = content.find(keyword)
    if idx < 0:
        return ""
    start = max(0, idx - context_radius)
    end = min(len(content), idx + len(keyword) + context_radius)
    evidence = content[start:end].replace("\n", " ").strip()
    if start > 0:
        evidence = "..." + evidence
    if end < len(content):
        evidence = evidence + "..."
    return evidence


def _check_timeline_consistency(content: str, truth_files: dict, chapter_number: int) -> list[QualityIssue]:
    issues = []
    character_matrix = truth_files.get("character_matrix", {})
    characters = character_matrix.get("characters", [])

    mentioned_with_location = []
    for ch in characters:
        name = ch.get("name", "")
        if not name or name not in content:
            continue
        timeline = ch.get("location_timeline", [])
        if timeline:
            recent = [t for t in timeline if abs(t.get("chapter", 0) - chapter_number) <= 3]
            if recent:
                last_loc = recent[-1].get("location", "")
                last_ch = recent[-1].get("chapter", 0)
                mentioned_with_location.append({
                    "name": name,
                    "last_location": last_loc,
                    "last_chapter": last_ch,
                })

    for i, a in enumerate(mentioned_with_location):
        for b in mentioned_with_location[i + 1:]:
            if not a["last_location"] or not b["last_location"]:
                continue
            if a["last_location"] == b["last_location"]:
                continue
            distance_keywords = [
                "千里之外",
                "万里之遥",
                "天涯海角",
                "遥不可及",
                "隔了",
                "距离",
                "之远",
                "山川相隔",
            ]
            both_in_content = a["name"] in content and b["name"] in content
            if both_in_content:
                interaction_patterns = [
                    f'{a["name"]}对{b["name"]}',
                    f'{b["name"]}对{a["name"]}',
                    f'{a["name"]}和{b["name"]}',
                    f'{b["name"]}和{a["name"]}',
                ]
                has_interaction = any(p in content for p in interaction_patterns)
                if has_interaction:
                    loc_a_far = any(kw in a["last_location"] for kw in distance_keywords)
                    loc_b_far = any(kw in b["last_location"] for kw in distance_keywords)
                    if not (loc_a_far or loc_b_far):
                        if a["last_location"] != b["last_location"] and a["last_chapter"] >= chapter_number - 1:
                            evidence = _extract_evidence(content, a["name"], 50)
                            issues.append(QualityIssue(
                                category="timeline",
                                subcategory="location_contradiction",
                                severity="warning",
                                description=(
                                    f"位置矛盾：{a['name']}在{a['last_location']}，"
                                    f"{b['name']}在{b['last_location']}，但本章有互动"
                                ),
                                evidence=evidence,
                                suggestion=f"确认{a['name']}和{b['name']}是否已移动到同一地点",
                            ))

    subplot_board = truth_files.get("subplot_board", {})
    event_relations = subplot_board.get("event_relations", [])
    if len(event_relations) >= 3:
        before_graph = {}
        for rel in event_relations:
            rel_type = rel.get("relation_type", "")
            if rel_type in ("BEFORE", "AFTER"):
                f = rel.get("from_event", "")
                t = rel.get("to_event", "")
                if f and t:
                    if rel_type == "AFTER":
                        f, t = t, f
                    if f not in before_graph:
                        before_graph[f] = set()
                    before_graph[f].add(t)

        def has_path(graph, start, end, visited=None):
            if visited is None:
                visited = set()
            if start == end:
                return True
            if start in visited:
                return False
            visited.add(start)
            for neighbor in graph.get(start, set()):
                if has_path(graph, neighbor, end, visited):
                    return True
            return False

        for event_a in before_graph:
            for event_b in before_graph.get(event_a, set()):
                if has_path(before_graph, event_b, event_a):
                    issues.append(QualityIssue(
                        category="timeline",
                        subcategory="event_order_contradiction",
                        severity="warning",
                        description=f"事件顺序矛盾：{event_a}应在{event_b}之前，但也存在反向路径",
                        evidence=f"{event_a} → {event_b} (BEFORE)，但{event_b}也能到达{event_a}",
                        suggestion="检查事件的时间顺序是否一致",
                    ))
                    break
            else:
                continue
            break

    time_expressions = {
        "三天后": 3,
        "五天后": 5,
        "七天后": 7,
        "十天后": 10,
        "半月后": 15,
        "一个月后": 30,
        "半年后": 180,
        "一年后": 365,
        "翌日": 1,
        "次日": 1,
        "第二天": 1,
        "数日后": 4,
        "数月后": 90,
        "片刻后": 0,
        "不久后": 1,
        "转眼间": 0,
    }
    for expr, days in time_expressions.items():
        if expr in content:
            idx = content.find(expr)
            context_fragment = content[max(0, idx - 30):idx + len(expr) + 30]
            if days > 7:
                issues.append(QualityIssue(
                    category="timeline",
                    subcategory="time_span",
                    severity="info",
                    description=f"时间跨度较大：{expr}（约{days}天），请确认与前后文时间线一致",
                    evidence=context_fragment,
                    suggestion=f"验证{expr}的时间跨度是否与剧情节奏匹配",
                ))
            break

    return issues


def _fuzzy_find(text: str, search: str, threshold: float = 0.75) -> int:
    if not search or not text:
        return -1
    exact = text.find(search)
    if exact >= 0:
        return exact
    search_len = len(search)
    if search_len < 4:
        return -1
    best_pos = -1
    best_score = 0.0
    step = max(1, search_len // 4)
    for i in range(0, len(text) - search_len + 1, step):
        window = text[i:i + search_len]
        matches = sum(1 for a, b in zip(window, search) if a == b)
        score = matches / search_len
        if score > best_score:
            best_score = score
            best_pos = i
    if best_score >= threshold:
        return best_pos
    return -1


def apply_patches(content: str, patches: list[TextPatch | dict[str, Any]]) -> PatchResult:
    applied = []
    failed = []
    result = content
    for patch in patches:
        if isinstance(patch, dict):
            patch = TextPatch(**patch)
        search_text = patch.search_text
        replace_text = patch.replace_text
        if not search_text:
            failed.append(patch)
            continue
        pos = result.find(search_text)
        if pos >= 0:
            result = result[:pos] + replace_text + result[pos + len(search_text):]
            applied.append(patch)
            continue
        fuzzy_pos = _fuzzy_find(result, search_text)
        if fuzzy_pos >= 0:
            fuzzy_len = len(search_text)
            result = result[:fuzzy_pos] + replace_text + result[fuzzy_pos + fuzzy_len:]
            applied.append(patch)
            continue
        failed.append(patch)
    diff_lines = []
    for p in applied:
        diff_lines.append(f"- {p.search_text[:30]}... → + {p.replace_text[:30]}...")
    diff_summary = "\n".join(diff_lines) if diff_lines else "无修改"
    return PatchResult(
        original_content=content,
        patched_content=result,
        applied_patches=applied,
        failed_patches=failed,
        diff_summary=diff_summary,
    )


async def generate_search_replace_patches(content: str, issues: list, llm_client=None) -> list[TextPatch]:
    if not issues:
        return []
    critical_issues = [i for i in issues if getattr(i, "severity", "") == "critical"]
    if not critical_issues:
        critical_issues = issues[:3]
    issue_descriptions = []
    for i, issue in enumerate(critical_issues[:5]):
        desc = getattr(issue, "description", str(issue))
        evidence = getattr(issue, "evidence", "")
        suggestion = getattr(issue, "suggestion", "")
        issue_descriptions.append(f"{i + 1}. 问题：{desc}\n   原文证据：{evidence}\n   建议：{suggestion}")

    if not llm_client:
        patches = []
        for issue in critical_issues[:3]:
            evidence = getattr(issue, "evidence", "")
            suggestion = getattr(issue, "suggestion", "")
            if evidence and len(evidence) > 5:
                patches.append(TextPatch(
                    search_text=evidence.replace("...", "").strip()[:80],
                    replace_text=suggestion if suggestion else evidence,
                    reason=getattr(issue, "description", ""),
                ))
        return patches

    prompt = f"""基于以下问题列表，生成SEARCH/REPLACE格式的修改指令。
对每个问题，找到原文中需要修改的片段，给出替换后的文本。

问题列表：
{chr(10).join(issue_descriptions)}

原文（前1500字）：
{content[:1500]}

请输出JSON数组，每个元素包含：
- search_text: 原文中需要查找的片段（尽量精确，20-60字）
- replace_text: 替换后的新文本
- reason: 修改原因

只输出JSON数组，不要其他内容。"""

    try:
        result = await llm_client.async_generate_json(prompt, max_tokens=800, temperature=0.3)
        if isinstance(result, dict):
            result = result.get("patches", result.get("edits", []))
        if not isinstance(result, list):
            return []
        patches = []
        for item in result[:5]:
            if isinstance(item, dict) and item.get("search_text"):
                patches.append(TextPatch(
                    search_text=item["search_text"],
                    replace_text=item.get("replace_text", item["search_text"]),
                    reason=item.get("reason", ""),
                ))
        return patches
    except Exception as e:
        logger.warning(f"操作失败: {e}")
        return []
