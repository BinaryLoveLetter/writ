"""稿件完整性硬审。

本模块只做本地确定性检查，不调用 LLM，也不返回正文片段。
用于拦截长篇生产中最危险的机械复读与原地打转：重复标题、
重复正文、重复段落、相邻章节高度相似、结果词缺失和短语爆发。
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Any


BLOCKER = "blocker"
WARNING = "warning"


@dataclass(frozen=True)
class ManuscriptIntegrityThresholds:
    min_content_chars: int = 80
    min_paragraph_chars: int = 24
    min_progress_check_chars: int = 240
    min_progress_signal_count: int = 2
    repeated_phrase_min_chars: int = 240
    repeated_phrase_min_count: int = 18
    repeated_phrase_min_density_per_1k: float = 8.0
    adjacent_similarity_threshold: float = 0.72
    adjacent_novelty_check_chars: int = 240
    adjacent_event_overlap_threshold: float = 0.86
    adjacent_new_event_ratio_threshold: float = 0.16
    adjacent_min_event_tokens: int = 18
    title_core_repeat_min: int = 3
    max_issues_per_type: int = 20
    ngram_size: int = 8


_WHITESPACE_RE = re.compile(r"[\s\u3000]+")
_PUNCT_RE = re.compile(r"[，。！？、；：,.!?;:\"'“”‘’（）()《》【】\[\]{}—\-…·~`]+")
_TITLE_INDEX_RE = re.compile(
    r"^\s*第?\s*[0-9零一二三四五六七八九十百千万]+\s*[章节回集卷]?\s*[:：、.\-—_\s]*"
)
_GENERIC_TITLE_CORES = {"", "章", "章节", "正文", "无题"}
_PROGRESS_SIGNAL_PATTERNS = (
    "发现",
    "得知",
    "确认",
    "证明",
    "暴露",
    "揭开",
    "解开",
    "决定",
    "选择",
    "答应",
    "拒绝",
    "交出",
    "拿到",
    "夺回",
    "失去",
    "付出",
    "换来",
    "救下",
    "杀死",
    "击败",
    "逃出",
    "抓住",
    "封住",
    "打开",
    "关闭",
    "撕开",
    "破开",
    "立案",
    "归档",
    "签下",
    "审出",
    "推翻",
    "升级",
    "突破",
    "降级",
    "受伤",
    "死亡",
    "失败",
    "胜出",
    "改变",
    "转向",
    "留下",
    "扣上",
    "锁上",
    "传来",
    "露出",
    "裂开",
    "跨出",
)
_PHRASE_STOPLIST = {
    "一个",
    "这个",
    "那个",
    "自己",
    "他们",
    "我们",
    "你们",
    "这里",
    "那里",
    "没有",
    "不是",
    "只是",
    "已经",
    "还是",
    "什么",
    "怎么",
    "因为",
    "所以",
    "然后",
    "但是",
    "然而",
}
_EVENT_TOKEN_STOPLIST = _PHRASE_STOPLIST | {
    "的人",
    "他的",
    "她的",
    "它的",
    "出来",
    "进去",
    "下来",
    "起来",
}


def audit_manuscript_integrity(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds | None = None,
) -> dict[str, Any]:
    """检查整部稿件的机械重复风险。"""

    thresholds = thresholds or ManuscriptIntegrityThresholds()
    normalized = [_normalize_chapter(chapter) for chapter in chapters]
    normalized = [chapter for chapter in normalized if chapter["chapter_number"] > 0]
    normalized.sort(key=lambda item: item["chapter_number"])

    issues: list[dict[str, Any]] = []
    issues.extend(_find_duplicate_titles(normalized, thresholds))
    issues.extend(_find_repeated_title_cores(normalized, thresholds))
    issues.extend(_find_duplicate_contents(normalized, thresholds))
    issues.extend(_find_repeated_paragraphs(normalized, thresholds))
    issues.extend(_find_adjacent_near_duplicates(normalized, thresholds))
    issues.extend(_find_low_progress_signals(normalized, thresholds))
    issues.extend(_find_repeated_phrase_bursts(normalized, thresholds))
    issues.extend(_find_adjacent_low_event_novelty(normalized, thresholds))

    blocker_count = sum(1 for issue in issues if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in issues if issue["severity"] == WARNING)
    return {
        "passed": blocker_count == 0,
        "llm_calls": False,
        "content_included": False,
        "summary": {
            "checked_chapters": len(normalized),
            "blocker_count": blocker_count,
            "warning_count": warning_count,
        },
        "issues": issues,
    }


def audit_candidate_chapter_integrity(
    existing_chapters: list[dict[str, Any]],
    candidate_chapter: dict[str, Any],
    thresholds: ManuscriptIntegrityThresholds | None = None,
) -> dict[str, Any]:
    """检查候选章节是否与已有稿件机械复读。"""

    thresholds = thresholds or ManuscriptIntegrityThresholds()
    candidate_number = _safe_int(candidate_chapter.get("chapter_number"))
    chapters = [
        dict(chapter)
        for chapter in existing_chapters
        if _safe_int(chapter.get("chapter_number")) != candidate_number
    ]
    chapters.append(dict(candidate_chapter))
    report = audit_manuscript_integrity(chapters, thresholds)
    report["issues"] = [
        issue
        for issue in report["issues"]
        if _issue_mentions_chapter(issue, candidate_number)
    ]
    blocker_count = sum(1 for issue in report["issues"] if issue["severity"] == BLOCKER)
    warning_count = sum(1 for issue in report["issues"] if issue["severity"] == WARNING)
    report["passed"] = blocker_count == 0
    report["summary"] = {
        **report["summary"],
        "blocker_count": blocker_count,
        "warning_count": warning_count,
    }
    return report


def format_integrity_feedback(issues: list[dict[str, Any]], limit: int = 5) -> str:
    """生成给重试提示使用的简短反馈，不包含正文。"""

    lines = []
    for issue in issues[:limit]:
        chapter = f"第{issue['chapter_number']}章" if issue.get("chapter_number") else "稿件"
        evidence = f"（{issue['evidence']}）" if issue.get("evidence") else ""
        lines.append(f"- {chapter}：{issue['message']}{evidence}")
    if len(issues) > limit:
        lines.append(f"- 另有 {len(issues) - limit} 个重复风险未列出。")
    return "\n".join(lines)


def _normalize_chapter(chapter: dict[str, Any]) -> dict[str, Any]:
    title = str(chapter.get("title") or "")
    content = str(chapter.get("content") or "")
    return {
        "chapter_number": _safe_int(chapter.get("chapter_number")),
        "title": title,
        "title_key": _normalize_title_key(title),
        "title_core": _normalize_title_core(title),
        "content": content,
        "content_key": _normalize_content_key(content),
        "paragraph_keys": _paragraph_keys(content),
        "progress_signal_count": _progress_signal_count(content),
        "event_tokens": _event_tokens(content),
    }


def _safe_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _normalize_title_key(title: str) -> str:
    return _PUNCT_RE.sub("", _WHITESPACE_RE.sub("", title)).strip()


def _normalize_title_core(title: str) -> str:
    core = _TITLE_INDEX_RE.sub("", title).strip()
    core = _PUNCT_RE.sub("", _WHITESPACE_RE.sub("", core)).strip()
    return "" if core in _GENERIC_TITLE_CORES else core


def _normalize_content_key(content: str) -> str:
    compact = _WHITESPACE_RE.sub("", content)
    return _PUNCT_RE.sub("", compact)


def _paragraph_keys(content: str) -> list[str]:
    paragraphs = re.split(r"(?:\r?\n){1,}", content)
    return [_normalize_content_key(paragraph) for paragraph in paragraphs]


def _find_duplicate_titles(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for chapter in chapters:
        key = chapter["title_key"]
        if key:
            groups[key].append(chapter["chapter_number"])

    issues = []
    for numbers in groups.values():
        if len(numbers) <= 1:
            continue
        issues.append(
            _issue(
                "manuscript.duplicate_title",
                BLOCKER,
                f"章节标题完全重复：第{_join_numbers(numbers)}章。",
                "修改重复标题，确保每章标题能区分本章独有事件。",
                chapter_number=numbers[1],
                evidence=f"chapters={','.join(str(n) for n in numbers[:8])}",
                related_chapters=numbers,
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_repeated_title_cores(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for chapter in chapters:
        core = chapter["title_core"]
        if len(core) >= 2:
            groups[core].append(chapter["chapter_number"])

    issues = []
    for numbers in groups.values():
        if len(numbers) < thresholds.title_core_repeat_min:
            continue
        issues.append(
            _issue(
                "manuscript.repeated_title_core",
                BLOCKER,
                f"章节标题核心词连续或多次重复：第{_join_numbers(numbers)}章。",
                "重写标题核心词，避免用同一个事件标签覆盖多章。",
                chapter_number=numbers[thresholds.title_core_repeat_min - 1],
                evidence=f"repeat_count={len(numbers)}; chapters={','.join(str(n) for n in numbers[:8])}",
                related_chapters=numbers,
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_duplicate_contents(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for chapter in chapters:
        key = chapter["content_key"]
        if len(key) >= thresholds.min_content_chars:
            groups[key].append(chapter["chapter_number"])

    issues = []
    for numbers in groups.values():
        if len(numbers) <= 1:
            continue
        issues.append(
            _issue(
                "manuscript.duplicate_content",
                BLOCKER,
                f"章节正文完全重复：第{_join_numbers(numbers)}章。",
                "废弃重复章节，从大纲重新生成或人工重写。",
                chapter_number=numbers[1],
                evidence=f"chapters={','.join(str(n) for n in numbers[:8])}; normalized_match=1.00",
                related_chapters=numbers,
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_repeated_paragraphs(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for chapter in chapters:
        seen_in_chapter: set[str] = set()
        for paragraph_key in chapter["paragraph_keys"]:
            if len(paragraph_key) < thresholds.min_paragraph_chars:
                continue
            if paragraph_key in seen_in_chapter:
                continue
            seen_in_chapter.add(paragraph_key)
            groups[paragraph_key].append(chapter["chapter_number"])

    issues = []
    for numbers in groups.values():
        unique_numbers = sorted(set(numbers))
        if len(unique_numbers) <= 1:
            continue
        issues.append(
            _issue(
                "manuscript.repeated_paragraph",
                BLOCKER,
                f"跨章节出现完全相同段落：第{_join_numbers(unique_numbers)}章。",
                "删除复用段落，改写为当前章节独有的动作、信息或结果。",
                chapter_number=unique_numbers[1],
                evidence=f"chapters={','.join(str(n) for n in unique_numbers[:8])}",
                related_chapters=unique_numbers,
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_adjacent_near_duplicates(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    issues = []
    for previous, current in zip(chapters, chapters[1:]):
        previous_key = previous["content_key"]
        current_key = current["content_key"]
        if (
            len(previous_key) < thresholds.min_content_chars
            or len(current_key) < thresholds.min_content_chars
        ):
            continue
        similarity = _ngram_jaccard(previous_key, current_key, thresholds.ngram_size)
        if similarity < thresholds.adjacent_similarity_threshold:
            continue
        issues.append(
            _issue(
                "manuscript.near_duplicate_chapter",
                BLOCKER,
                (
                    f"相邻章节正文相似度过高：第{previous['chapter_number']}章"
                    f"与第{current['chapter_number']}章相似度 {similarity:.2f}。"
                ),
                "重写后一章，必须产生新的场景、冲突、信息增量和章节结果。",
                chapter_number=current["chapter_number"],
                evidence=(
                    f"chapters={previous['chapter_number']},{current['chapter_number']}; "
                    f"similarity={similarity:.2f}; threshold={thresholds.adjacent_similarity_threshold:.2f}"
                ),
                related_chapters=[previous["chapter_number"], current["chapter_number"]],
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_low_progress_signals(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    issues = []
    for chapter in chapters:
        content_key = chapter["content_key"]
        if len(content_key) < thresholds.min_progress_check_chars:
            continue
        signal_count = int(chapter["progress_signal_count"])
        if signal_count >= thresholds.min_progress_signal_count:
            continue
        issues.append(
            _issue(
                "manuscript.low_progress_signal",
                BLOCKER,
                f"章节缺少可识别的事件结果或状态变化信号：第{chapter['chapter_number']}章。",
                "重写本章结果：明确新增发现、决定、代价、胜负、关系变化或资源变化。",
                chapter_number=chapter["chapter_number"],
                evidence=(
                    f"signals={signal_count}; required={thresholds.min_progress_signal_count}; "
                    f"chars={len(content_key)}"
                ),
                related_chapters=[chapter["chapter_number"]],
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_repeated_phrase_bursts(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    issues = []
    for chapter in chapters:
        content_key = chapter["content_key"]
        if len(content_key) < thresholds.repeated_phrase_min_chars:
            continue
        phrase = _dominant_repeated_phrase(content_key, thresholds)
        if not phrase:
            continue
        phrase_text, count = phrase
        density = count / max(len(content_key), 1) * 1000
        issues.append(
            _issue(
                "manuscript.repeated_phrase_burst",
                BLOCKER,
                f"章节存在短语爆发式重复：第{chapter['chapter_number']}章。",
                "删除机械复现的短语链，改成当前事件独有的信息和动作。",
                chapter_number=chapter["chapter_number"],
                evidence=(
                    f"phrase_len={len(phrase_text)}; count={count}; "
                    f"density_per_1k={density:.1f}"
                ),
                related_chapters=[chapter["chapter_number"]],
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _find_adjacent_low_event_novelty(
    chapters: list[dict[str, Any]],
    thresholds: ManuscriptIntegrityThresholds,
) -> list[dict[str, Any]]:
    issues = []
    for previous, current in zip(chapters, chapters[1:]):
        if (
            len(previous["content_key"]) < thresholds.adjacent_novelty_check_chars
            or len(current["content_key"]) < thresholds.adjacent_novelty_check_chars
        ):
            continue
        previous_tokens = set(previous["event_tokens"])
        current_tokens = set(current["event_tokens"])
        if len(current_tokens) < thresholds.adjacent_min_event_tokens:
            continue
        overlap = len(previous_tokens & current_tokens) / max(len(current_tokens), 1)
        new_ratio = len(current_tokens - previous_tokens) / max(len(current_tokens), 1)
        if (
            overlap < thresholds.adjacent_event_overlap_threshold
            or new_ratio > thresholds.adjacent_new_event_ratio_threshold
        ):
            continue
        if int(current["progress_signal_count"]) >= thresholds.min_progress_signal_count + 1:
            continue
        issues.append(
            _issue(
                "manuscript.low_adjacent_event_novelty",
                BLOCKER,
                (
                    f"相邻章节事件词重合过高且新增信息过少：第{previous['chapter_number']}章"
                    f"与第{current['chapter_number']}章。"
                ),
                "重写后一章，让核心目标、阻力、结果和新增信息与前章拉开差异。",
                chapter_number=current["chapter_number"],
                evidence=(
                    f"chapters={previous['chapter_number']},{current['chapter_number']}; "
                    f"event_overlap={overlap:.2f}; new_event_ratio={new_ratio:.2f}"
                ),
                related_chapters=[previous["chapter_number"], current["chapter_number"]],
            )
        )
        if len(issues) >= thresholds.max_issues_per_type:
            break
    return issues


def _ngram_jaccard(left: str, right: str, size: int) -> float:
    left_ngrams = _ngrams(left, size)
    right_ngrams = _ngrams(right, size)
    if not left_ngrams or not right_ngrams:
        return 0.0
    return len(left_ngrams & right_ngrams) / len(left_ngrams | right_ngrams)


def _ngrams(text: str, size: int) -> set[str]:
    if not text:
        return set()
    if len(text) <= size:
        return {text}
    return {text[index:index + size] for index in range(0, len(text) - size + 1)}


def _progress_signal_count(content: str) -> int:
    return sum(1 for pattern in _PROGRESS_SIGNAL_PATTERNS if pattern in content)


def _dominant_repeated_phrase(
    content_key: str,
    thresholds: ManuscriptIntegrityThresholds,
) -> tuple[str, int] | None:
    counts: dict[str, int] = defaultdict(int)
    for size in (2, 3, 4):
        for index in range(0, max(len(content_key) - size + 1, 0)):
            phrase = content_key[index:index + size]
            if _ignore_phrase(phrase, _PHRASE_STOPLIST):
                continue
            counts[phrase] += 1
    if not counts:
        return None

    phrase, count = max(counts.items(), key=lambda item: item[1])
    density = count / max(len(content_key), 1) * 1000
    if count < thresholds.repeated_phrase_min_count:
        return None
    if density < thresholds.repeated_phrase_min_density_per_1k:
        return None
    return phrase, count


def _event_tokens(content: str) -> set[str]:
    content_key = _normalize_content_key(content)
    tokens: set[str] = set()
    for size in (2, 3):
        for index in range(0, max(len(content_key) - size + 1, 0)):
            phrase = content_key[index:index + size]
            if _ignore_phrase(phrase, _EVENT_TOKEN_STOPLIST):
                continue
            tokens.add(phrase)
    return tokens


def _ignore_phrase(phrase: str, stoplist: set[str]) -> bool:
    if not phrase or phrase in stoplist:
        return True
    if not re.search(r"[\u4e00-\u9fff]", phrase):
        return True
    if len(set(phrase)) <= 1:
        return True
    return False


def _issue(
    code: str,
    severity: str,
    message: str,
    suggestion: str,
    *,
    chapter_number: int | None = None,
    evidence: str = "",
    related_chapters: list[int] | None = None,
) -> dict[str, Any]:
    payload = {
        "code": code,
        "severity": severity,
        "message": message,
        "suggestion": suggestion,
        "chapter_number": chapter_number,
        "evidence": evidence,
    }
    if related_chapters:
        payload["related_chapters"] = related_chapters
    return payload


def _join_numbers(numbers: list[int]) -> str:
    shown = "、".join(str(number) for number in numbers[:8])
    return f"{shown}等{len(numbers)}" if len(numbers) > 8 else shown


def _issue_mentions_chapter(issue: dict[str, Any], chapter_number: int) -> bool:
    if chapter_number <= 0:
        return False
    if _safe_int(issue.get("chapter_number")) == chapter_number:
        return True
    related = issue.get("related_chapters") or []
    if chapter_number in {_safe_int(number) for number in related}:
        return True
    evidence = str(issue.get("evidence") or "")
    match = re.search(r"chapters=([0-9,]+)", evidence)
    if not match:
        return False
    return str(chapter_number) in match.group(1).split(",")
