"""Deterministic scene segmentation for Narrative OS Phase A."""

from __future__ import annotations

import hashlib
import re

from .contracts import SceneSlice


SCENE_BREAK_RE = re.compile(r"\n\s*\n+|(?<=。)\s*(?=(?:次日|翌日|夜色|清晨|黄昏|与此同时|片刻后|半个时辰后))")


def content_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _summary(text: str, limit: int = 120) -> str:
    cleaned = " ".join((text or "").split())
    return cleaned[:limit]


def segment_chapter(novel_id: str, chapter_number: int, content: str) -> list[SceneSlice]:
    content = content or ""
    if not content.strip():
        return []

    spans: list[tuple[int, int, str]] = []
    last = 0
    for match in SCENE_BREAK_RE.finditer(content):
        end = match.start()
        chunk = content[last:end].strip()
        if chunk:
            spans.append((last, end, chunk))
        last = match.end()
    tail = content[last:].strip()
    if tail:
        spans.append((last, len(content), tail))

    if not spans:
        spans = [(0, len(content), content.strip())]

    scenes: list[SceneSlice] = []
    for index, (start, end, scene_text) in enumerate(spans, start=1):
        scene_id = f"ns_{content_hash(f'{novel_id}:{chapter_number}:{index}:{scene_text}')[:24]}"
        scenes.append(
            SceneSlice(
                id=scene_id,
                novel_id=novel_id,
                chapter_number=chapter_number,
                scene_index=index,
                summary=_summary(scene_text),
                start_offset=start,
                end_offset=end,
                content_hash=content_hash(scene_text),
                content=scene_text,
            )
        )
    return scenes
