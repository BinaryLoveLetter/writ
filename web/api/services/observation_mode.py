"""观察录模式判定工具。

本模块只负责识别“纪实/观察录”生产场景，避免 prompt、审计、
篇幅上下文各自发明一套开关。
"""

from __future__ import annotations

from typing import Any


OBSERVATION_GENRES = {"纪实"}
OBSERVATION_WRITING_STYLES = {"纪实白描"}
OBSERVATION_ENDING_HINTS = ("观察录", "纪实", "白描")
OBSERVATION_VOLUME_FIELDS = ("core_positioning", "story_types", "volume_theme")


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _to_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def is_observation_mode(
    *,
    genre: str = "",
    writing_style: str = "",
    ending_style: str = "",
    total_chapters: int | str = 0,
    context: dict[str, Any] | None = None,
) -> bool:
    """返回当前配置是否应启用观察录生产逻辑。"""
    if context:
        novel = context.get("novel") or {}
        if isinstance(novel, dict):
            genre = genre or _clean(novel.get("genre"))
            writing_style = writing_style or _clean(novel.get("writing_style"))
            ending_style = ending_style or _clean(novel.get("ending_style"))
            total_chapters = total_chapters or novel.get("target_chapters") or 0

        volume = context.get("volume_info") or {}
        if isinstance(volume, dict) and any(_clean(volume.get(field)) for field in OBSERVATION_VOLUME_FIELDS):
            return True

    genre_text = _clean(genre)
    style_text = _clean(writing_style)
    ending_text = _clean(ending_style)

    if genre_text in OBSERVATION_GENRES:
        return True
    if style_text in OBSERVATION_WRITING_STYLES:
        return True
    if any(hint in ending_text for hint in OBSERVATION_ENDING_HINTS):
        return True
    if _to_int(total_chapters) == 210 and genre_text == "纪实":
        return True
    return False
