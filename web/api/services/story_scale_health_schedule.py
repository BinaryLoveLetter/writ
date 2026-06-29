"""篇幅分型阶段性体检调度建议。

本模块只做本地确定性计算，不调用 LLM，不读取正文，不记录密钥。
目标是在生成过程中提示当前作品按短篇/中篇/长篇/千万字节奏何时应做阶段体检。
"""

from __future__ import annotations

from typing import Any

from web.api.services.chapter_context_pack import resolve_story_scale_profile


STAGE_CHECKLISTS = {
    "short_form": [
        "确认核心冲突是否仍在推进，避免继续扩设定。",
        "检查人物欲望、阻碍、代价是否已经形成闭环。",
        "后段优先回收核心意象、答案或情绪落点。",
    ],
    "medium_form": [
        "检查当前幕目标是否推进，避免连续只铺垫不兑现。",
        "统计新增伏笔数量，确认能在中篇周期内回收。",
        "确认人物关系或能力变化有阶段性因果。",
    ],
    "long_form": [
        "检查当前卷目标、活跃故事线和章节冲突是否一致。",
        "确认人物位置、关系、资源和战力状态未漂移。",
        "检查同类桥段是否复读，伏笔回收与新增是否轮换。",
    ],
    "mega_serial": [
        "检查硬事实、人物状态、资源变化和战力体系是否可追踪。",
        "核对伏笔台账：新增、推进、回收、过期债务是否明确。",
        "确认失败恢复后仍能从最近 checkpoint 继续生产。",
    ],
}


CADENCE = {
    "short_form": {"interval": 3, "label": "每 3 章轻体检，终局 25% 每章闭环体检"},
    "medium_form": {"interval": 10, "label": "每 10 章阶段体检，三幕边界强制体检"},
    "long_form": {"interval": 25, "label": "每 25 章卷级体检，卷尾强制体检"},
    "mega_serial": {"interval": 50, "label": "每 50 章连续性体检，每 100 章伏笔债务体检"},
}


def build_story_scale_health_schedule(
    *,
    current_chapter: int,
    total_chapters: int,
    long_serial_mode: bool = False,
    volumes: list[Any] | None = None,
) -> dict[str, Any]:
    """返回当前章节的阶段性体检建议。"""
    safe_current = max(1, int(current_chapter or 1))
    safe_total = max(safe_current, int(total_chapters or safe_current))
    profile = resolve_story_scale_profile(
        safe_total,
        long_serial_mode=long_serial_mode,
    )
    mode = profile["mode"]
    cadence = CADENCE[mode]
    interval = int(cadence["interval"])
    ratio = safe_current / safe_total
    boundary_due = _is_stage_boundary(safe_current, safe_total, mode)
    volume_due = _is_volume_boundary(safe_current, volumes or [])
    interval_due = safe_current == 1 or safe_current % interval == 0
    final_due = ratio >= _final_ratio_threshold(mode)
    due_now = bool(boundary_due or volume_due or interval_due or final_due)
    next_check_chapter = _next_check_chapter(
        safe_current,
        safe_total,
        mode,
        interval,
        volumes or [],
    )
    check_type = _check_type(
        mode,
        boundary_due=boundary_due,
        volume_due=volume_due,
        final_due=final_due,
        interval_due=interval_due,
    )

    return {
        "enabled": True,
        "mode": mode,
        "label": profile["label"],
        "current_chapter": safe_current,
        "total_chapters": safe_total,
        "cadence_label": cadence["label"],
        "due_now": due_now,
        "next_check_chapter": next_check_chapter,
        "risk_level": _risk_level(mode, ratio, due_now),
        "check_type": check_type,
        "checklist": STAGE_CHECKLISTS[mode],
    }


def _is_stage_boundary(current_chapter: int, total_chapters: int, mode: str) -> bool:
    if mode == "short_form":
        boundaries = [0.5, 0.75, 1.0]
    elif mode == "medium_form":
        boundaries = [0.35, 0.7, 0.92, 1.0]
    elif mode == "long_form":
        boundaries = [0.25, 0.5, 0.75, 1.0]
    else:
        boundaries = [0.1, 0.25, 0.5, 0.75, 0.9]
    chapters = {_chapter_at(total_chapters, ratio) for ratio in boundaries}
    return current_chapter in chapters


def _is_volume_boundary(current_chapter: int, volumes: list[Any]) -> bool:
    for volume in volumes:
        end_chapter = _volume_value(volume, "end_chapter")
        if end_chapter and int(end_chapter) == current_chapter:
            return True
    return False


def _next_volume_boundary(current_chapter: int, volumes: list[Any]) -> int | None:
    candidates = []
    for volume in volumes:
        end_chapter = _volume_value(volume, "end_chapter")
        if end_chapter and int(end_chapter) > current_chapter:
            candidates.append(int(end_chapter))
    return min(candidates) if candidates else None


def _volume_value(volume: Any, key: str) -> Any:
    if isinstance(volume, dict):
        return volume.get(key)
    return getattr(volume, key, None)


def _chapter_at(total_chapters: int, ratio: float) -> int:
    return max(1, min(total_chapters, round(total_chapters * ratio)))


def _final_ratio_threshold(mode: str) -> float:
    if mode == "short_form":
        return 0.75
    if mode == "medium_form":
        return 0.9
    if mode == "long_form":
        return 0.95
    return 0.98


def _next_check_chapter(
    current_chapter: int,
    total_chapters: int,
    mode: str,
    interval: int,
    volumes: list[Any],
) -> int:
    candidates = []
    next_interval = current_chapter + (interval - current_chapter % interval)
    if next_interval <= current_chapter:
        next_interval += interval
    if next_interval <= total_chapters:
        candidates.append(next_interval)

    for ratio in _boundary_ratios(mode):
        chapter = _chapter_at(total_chapters, ratio)
        if chapter > current_chapter:
            candidates.append(chapter)

    next_volume = _next_volume_boundary(current_chapter, volumes)
    if next_volume:
        candidates.append(next_volume)

    return min(candidates) if candidates else total_chapters


def _boundary_ratios(mode: str) -> list[float]:
    if mode == "short_form":
        return [0.5, 0.75, 1.0]
    if mode == "medium_form":
        return [0.35, 0.7, 0.92, 1.0]
    if mode == "long_form":
        return [0.25, 0.5, 0.75, 1.0]
    return [0.1, 0.25, 0.5, 0.75, 0.9]


def _check_type(
    mode: str,
    *,
    boundary_due: bool,
    volume_due: bool,
    final_due: bool,
    interval_due: bool,
) -> str:
    if final_due:
        return "终局/收束体检"
    if volume_due:
        return "卷尾体检"
    if boundary_due:
        return "阶段边界体检"
    if interval_due:
        return "周期体检"
    if mode == "mega_serial":
        return "千万字连续性观察"
    return "观察中"


def _risk_level(mode: str, ratio: float, due_now: bool) -> str:
    if mode == "mega_serial" and due_now:
        return "high"
    if due_now:
        return "medium"
    if mode in {"long_form", "mega_serial"}:
        return "watch"
    if ratio >= 0.75:
        return "watch"
    return "low"
