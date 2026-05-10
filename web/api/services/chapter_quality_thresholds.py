"""Quality threshold loading for chapter generation."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from web.api.services.quality_prompts import QUALITY_THRESHOLD_PRESETS

logger = logging.getLogger(__name__)

DEFAULT_QUALITY_THRESHOLDS = (60, 80)
FetchOne = Callable[[str, tuple[Any, ...]], dict[str, Any] | None]


def thresholds_from_novel(
    novel: dict[str, Any] | None,
    *,
    fallback: tuple[int, int] = DEFAULT_QUALITY_THRESHOLDS,
) -> tuple[int, int]:
    if not novel or not novel.get("quality_threshold"):
        return fallback

    preset = QUALITY_THRESHOLD_PRESETS.get(novel["quality_threshold"])
    if not preset:
        return fallback

    return (
        int(preset["min_overall_score"]),
        int(preset.get("auto_retry_threshold", fallback[1])),
    )


def resolve_quality_thresholds(
    novel_id: str,
    *,
    fetch_one_fn: FetchOne | None = None,
    fallback: tuple[int, int] = DEFAULT_QUALITY_THRESHOLDS,
) -> tuple[int, int]:
    if fetch_one_fn is None:
        from web.database import fetch_one as fetch_one_fn

    try:
        novel = fetch_one_fn("SELECT quality_threshold FROM novels WHERE id = ?", (novel_id,))
        return thresholds_from_novel(novel, fallback=fallback)
    except Exception as exc:
        logger.warning("Failed to load quality threshold: %s", exc)
        return fallback
